"""Live demo v5: webcam (+ optional ESP32 gloves) -> the avatar copies you from the hips to the head, face included.

    python fusion_server5.py --no-glove                      # webcam only
    python fusion_server5.py --serial /dev/cu.usbserial-0001 # webcam + gloves for the fingers
    python fusion_server5.py --no-glove --video some.mp4     # test with a video file instead of the webcam
    then open http://127.0.0.1:8000

What changed from fusion_server4.py (measured reasons in README.md):
- arms, hips and spine come from MediaPipe pose only where the camera sees them (visibility >= 0.5);
- arm directions: image direction (aspect-corrected) + 3D depth; One Euro smoothing instead of fixed lerps;
- hands stay on their own side (fusion_server4 swapped them); full palm turn and per-joint finger bends;
- the face uses Google's face model on a crop around the head: 52 face shapes (blinks, brows, smile, jaw ...)
  and the head turn;
- mirror mode (button on the page) flips the camera image, so the avatar moves like a mirror.
Nothing is recorded: frames stay in memory.
"""

import argparse
import asyncio
import glob
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import serial
from serial.tools import list_ports
import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from mediapipe.tasks.python import BaseOptions, vision

import avatar_mask
import live_retarget as lr
import recordings

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
AVATARS = {
    "original": REPO / "isl_avatar" / "avatar" / "avatar.glb",
    "v3": REPO / "isl_avatar" / "avatar" / "avatar_v3.glb",
}
FACE_MODEL = REPO / "isl_avatar" / "models" / "face_landmarker.task"

CFG = {"serial": None, "baud": 115200, "camera": 0, "avatar": AVATARS["original"]}
# USB-serial chips on ESP32 boards: the gloves are found on any of these (Mac, Windows COM ports, Linux)
GLOVE_PORTS = ["/dev/cu.usbserial*", "/dev/cu.SLAB_USBtoUART*", "/dev/cu.wchusbserial*", "/dev/cu.usbmodem*"]
GLOVE_USB_IDS = {0x10C4, 0x1A86, 0x0403, 0x303A}   # USB vendors: Silicon Labs CP210x, WCH CH340, FTDI, Espressif


def glove_ports():
    """Serial ports that may be the gloves: an ESP32 USB-serial chip on any OS, plus the Mac names above."""
    found = {p.device for p in list_ports.comports() if p.vid in GLOVE_USB_IDS}
    found |= {p for pat in GLOVE_PORTS for p in glob.glob(pat)}
    return sorted(found)
MIRROR = {"on": False}
PROFILE = bool(__import__("os").environ.get("ISL_PROFILE"))

app = FastAPI()
state = {
    "esp32": {"left_flex": [0] * 5, "right_flex": [0] * 5, "connected": False, "port": None, "last_data": 0.0},
    "avatar": None,
    "camera_ok": None,
    "fps": {"camera": 0.0, "tracked": 0.0},
    "recording": None,
}
recorder = recordings.Recorder()
latest_jpeg = None
frame_lock = threading.Lock()


# ---------------- ESP32 gloves (unchanged from fusion_server4: JSON {"left":[5],"right":[5]} or CSV) ----------------

GLOVE_SILENT_S = 12     # the firmware's range learning ('c' / BOOT) sends no finger data for 8 s
GLOVE_LIVE_S = 0.5      # fingers count as "from the gloves" only while their data keeps arriving


def glove_live():
    return state["esp32"]["port"] is not None and time.time() - state["esp32"]["last_data"] < GLOVE_LIVE_S


def parse_glove_line(line):
    """Firmware v3 JSON {"left":[5],"right":[5]} (or {"flex":[5]}, or 10/5 comma-separated values)."""
    try:
        data = json.loads(line)
        left, right = data.get("left"), data.get("right", data.get("flex"))
    except json.JSONDecodeError:
        try:
            parts = [float(x) for x in line.split(",") if x.strip()]
        except ValueError:
            return False
        left, right = (parts[:5], parts[5:10]) if len(parts) >= 10 else (None, parts[:5] if len(parts) >= 5 else None)
    ok = False
    for key, vals in (("left_flex", left), ("right_flex", right)):
        if isinstance(vals, list) and len(vals) == 5:
            state["esp32"][key] = [float(v) for v in vals]
            ok = True
    if ok:
        state["esp32"]["last_data"] = time.time()
    return ok


def serial_reader_thread():
    """Connects to the gloves whenever they're plugged in (any ESP32 USB-serial port, or --serial)."""
    waiting_said = False
    while True:
        ports = [CFG["serial"]] if CFG["serial"] else glove_ports()
        if not ports and not waiting_said:
            print("[ESP32] Gloves not plugged in: waiting (the avatar's fingers stay relaxed until they are)")
            waiting_said = True
        for port in ports:
            try:
                with serial.Serial(port, CFG["baud"], timeout=1) as ser:
                    heard = time.time()
                    while True:
                        line = ser.readline().decode("utf-8", errors="ignore").strip()
                        if line and (parse_glove_line(line) or line.startswith("#")):
                            heard = time.time()
                            if state["esp32"]["port"] != port:
                                state["esp32"]["port"] = port
                                waiting_said = False
                                print(f"[ESP32] Gloves connected on {port}")
                            if line.startswith("#"):
                                print(f"[ESP32] {line}")
                        elif time.time() - heard > GLOVE_SILENT_S:
                            raise serial.SerialException(f"no glove data for {GLOVE_SILENT_S} s")
            except Exception as e:  # unplugged, busy (Serial Monitor open) or not a glove
                if state["esp32"]["port"] == port:
                    print(f"[ESP32] Gloves disconnected from {port}: {e}")
                    state["esp32"]["port"] = None
        time.sleep(2)


# ---------------- camera tracking ----------------

def face_crop_box(pose_lm, width, height):
    """Square crop around the head from the pose (nose and ears); the face model misses small faces."""
    if pose_lm is None:
        return 0, 0, width, height
    nose, le, re = pose_lm[0], pose_lm[7], pose_lm[8]
    cx, cy = nose.x * width, nose.y * height
    half = 2.2 * max(abs(le.x - re.x) * width, 40.0)
    x0, y0 = int(max(cx - half, 0)), int(max(cy - half, 0))
    x1, y1 = int(min(cx + half, width)), int(min(cy + half, height))
    if x1 - x0 < 32 or y1 - y0 < 32:
        return 0, 0, width, height
    return x0, y0, x1, y1


class CameraReader:
    """Reads the webcam on its own thread so tracking always gets the newest frame (and the camera's own rate is known)."""

    def __init__(self, cap):
        self.cap, self.frame, self.n, self.lock = cap, None, 0, threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        t0, n0 = time.time(), 0
        while True:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            with self.lock:
                self.frame, self.n = f, self.n + 1
            if time.time() - t0 >= 2:
                state["fps"]["camera"] = round((self.n - n0) / (time.time() - t0), 1)
                t0, n0 = time.time(), self.n

    def read(self, last_n):
        """Newest frame not yet tracked: (number, frame) or (last_n, None)."""
        with self.lock:
            return (self.n, self.frame) if self.n != last_n else (last_n, None)


def vision_tracker_thread():
    global latest_jpeg
    src = CFG["camera"]
    is_file = isinstance(src, str)
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        state["camera_ok"] = False
        print(f"[Vision] Camera {src} could not be opened. Allow camera access for the app this runs in "
              "(System Settings > Privacy & Security > Camera), then restart.")
        return
    state["camera_ok"] = True
    if not is_file:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)      # ask for 30; in dim light the camera still slows down
        reader = CameraReader(cap)
    else:
        file_dt = 1.0 / (cap.get(cv2.CAP_PROP_FPS) or 25.0)
    cam_n, t_rate, n_rate = 0, time.time(), 0

    holistic = mp.solutions.holistic.Holistic(
        model_complexity=1, smooth_landmarks=True, refine_face_landmarks=False,
        min_detection_confidence=0.5, min_tracking_confidence=0.5)
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(FACE_MODEL)),
        running_mode=vision.RunningMode.IMAGE, num_faces=1, output_face_blendshapes=True))
    draw, hol_ = mp.solutions.drawing_utils, mp.solutions.holistic
    style = mp.solutions.drawing_styles

    # arm, torso, head and palm directions. Measured on 34 sign videos: (1.2, 0.4) lagged 10.9 deg behind on fast
    # moves; (1.0, 5.0) lags 3.3 deg and is also steadier when still (7.7 vs 8.8 deg/s)
    body_f = lr.Filters(min_cutoff=1.0, beta=5.0)
    face_f = lr.Filters(min_cutoff=3.0, beta=4.0)        # face shapes: quick, so blinks come through
    frame_no = 0
    print("[Vision] tracking started (pose + hands + face shapes)")

    next_t = time.time()
    prof = []
    prev_pose = None
    face_pool = ThreadPoolExecutor(max_workers=1)
    while True:
        if is_file:     # play a test video at its own frame rate (or as fast as tracking allows)
            time.sleep(max(0.0, next_t - time.time()))
            next_t = max(next_t + file_dt, time.time())
            ok, frame = cap.read()
            if not ok:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            state["fps"]["camera"] = round(1 / file_dt, 1)
        else:
            cam_n, frame = reader.read(cam_n)
            if frame is None:
                time.sleep(0.003)
                continue
        n_rate += 1
        if time.time() - t_rate >= 2:
            state["fps"]["tracked"] = round(n_rate / (time.time() - t_rate), 1)
            t_rate, n_rate = time.time(), 0
        tp = [time.perf_counter()]                        # ISL_PROFILE=1 prints where the time goes
        if MIRROR["on"]:
            frame = cv2.flip(frame, 1)
        frame_no += 1
        t = time.monotonic()
        height, width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        # the face model runs alongside the body model; its head crop comes from the previous frame's pose
        x0, y0, x1, y1 = face_crop_box(prev_pose, width, height)
        crop = np.ascontiguousarray(rgb[y0:y1, x0:x1])
        face_job = face_pool.submit(face.detect, mp.Image(image_format=mp.ImageFormat.SRGB, data=crop))
        res = holistic.process(rgb)
        prev_pose = res.pose_landmarks.landmark if res.pose_landmarks else None
        tp.append(time.perf_counter())

        out = {"frame": frame_no, "mirror": MIRROR["on"], "size": [width, height],
               "arms": {"Left": None, "Right": None}, "reach": {"Left": None, "Right": None}, "torso": {"shoulders": None, "hips": None, "up": None},
               "hands": {"Left": None, "Right": None}, "head": None, "face": None, "pose2d": None}

        if res.pose_landmarks and res.pose_world_landmarks:
            pl, pw = res.pose_landmarks.landmark, res.pose_world_landmarks.landmark
            img = [(p.x, p.y, p.z) for p in pl]
            world = [(p.x, p.y, p.z) for p in pw]
            vis = [p.visibility for p in pl]
            out["pose2d"] = {str(i): [pl[i].x * width, pl[i].y * height, vis[i]] for i in range(11, 25)}
            for side, arm in lr.arm_targets(img, world, vis, width, height).items():
                if arm is None:
                    continue
                up = lr.unit(body_f(f"{side}.upper", arm["upper"], t)).tolist()
                fore = None if arm["fore"] is None else lr.unit(body_f(f"{side}.fore", arm["fore"], t)).tolist()
                out["arms"][side] = {"upper": up, "fore": fore}
            for side, r in lr.reach_targets(img, vis, width, height).items():
                out["reach"][side] = body_f(f"{side}.reach", r, t)
            for k, v in lr.torso_targets(world, vis).items():
                out["torso"][k] = None if v is None else lr.unit(body_f(f"torso.{k}", v, t)).tolist()

        for side, hl in (("Left", res.left_hand_landmarks), ("Right", res.right_hand_landmarks)):
            if hl is None:
                continue
            pts = [lr.to_avatar((p.x, p.y, p.z), width, height) for p in hl.landmark]
            h = lr.hand_targets(pts)     # the camera gives only the palm's turn; finger bends come from the gloves
            out["hands"][side] = {
                "along": lr.unit(body_f(f"{side}.along", h["along"], t)).tolist(),
                "across": lr.unit(body_f(f"{side}.across", h["across"], t)).tolist(),
            }

        tp.append(time.perf_counter())
        fr = face_job.result()
        tp.append(time.perf_counter())
        if fr.face_landmarks:
            cw = x1 - x0
            fl = fr.face_landmarks[0]
            pts = [lr.to_avatar((x0 + p.x * cw, y0 + p.y * (y1 - y0), p.z * cw)) for p in fl]
            hb = lr.head_basis(pts)
            out["head"] = {"x": lr.unit(body_f("head.x", hb["x"], t)).tolist(),
                           "y": lr.unit(body_f("head.y", hb["y"], t)).tolist()}
            shapes = {c.category_name: c.score for c in fr.face_blendshapes[0] if c.category_name != "_neutral"}
            names = sorted(shapes)
            vals = face_f("face", [shapes[n] for n in names], t)
            out["face"] = {n: round(float(np.clip(v, 0, 1)), 3) for n, v in zip(names, vals)}
            for i in (33, 133, 159, 145, 263, 362, 386, 374, 13, 14, 61, 291, 105, 334):   # eyes, mouth, brows
                p = fl[i]
                cv2.circle(frame, (int(x0 + p.x * cw), int(y0 + p.y * (y1 - y0))), 2, (80, 220, 255), -1)

        body_f.end_frame()
        face_f.end_frame()

        if res.pose_landmarks:
            draw.draw_landmarks(frame, res.pose_landmarks, hol_.POSE_CONNECTIONS,
                                landmark_drawing_spec=style.get_default_pose_landmarks_style())
        for hl in (res.left_hand_landmarks, res.right_hand_landmarks):
            if hl:                    # palm only (wrist and knuckles): the camera doesn't track the fingers
                for i in (0, 5, 9, 13, 17):
                    p = hl.landmark[i]
                    cv2.circle(frame, (int(p.x * width), int(p.y * height)), 4, (60, 200, 255), -1)
        tp.append(time.perf_counter())
        with frame_lock:              # encoded to JPEG only when a page is watching (generate_mjpeg)
            latest_jpeg = (frame_no, frame)
        tp.append(time.perf_counter())
        if PROFILE:
            prof.append(np.diff(tp) * 1000)
            if len(prof) == 100:
                m = np.median(prof, axis=0)
                print("[Profile] ms: " + ", ".join(f"{k} {v:.1f}" for k, v in zip(
                    ("holistic", "body+hands", "face wait", "face shapes+draw", "hand-off"), m)) + f" = {m.sum():.1f}")
                prof.clear()
        state["esp32"]["connected"] = glove_live()
        state["avatar"] = out
        recorder.add(out, state["esp32"])
        state["recording"] = recorder.status()


def generate_mjpeg():
    sent = -1
    while True:
        with frame_lock:
            item = latest_jpeg
        if item is not None and item[0] != sent:
            sent = item[0]
            ok, buf = cv2.imencode(".jpg", item[1], [cv2.IMWRITE_JPEG_QUALITY, 75])
            if ok:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
        time.sleep(1 / 30)


# ---------------- web ----------------

@app.get("/")
async def index():
    return FileResponse(HERE / "index4.html")


@app.get("/avatar.glb")
async def avatar():
    return FileResponse(CFG["avatar"], media_type="model/gltf-binary")


BODY_MASK = {"hidden": []}


@app.get("/api/body_mask")
async def body_mask():
    """Body triangles under the shirt (the page doesn't draw them, so skin can't show through)."""
    return {"mesh": avatar_mask.BODY, "hidden": BODY_MASK["hidden"]}


@app.get("/video_feed")
async def video_feed():
    return StreamingResponse(generate_mjpeg(), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/api/topics")
async def api_topics():
    out = []
    for t in recordings.topics():
        tk = recordings.takes(t["id"])
        out.append({**t, "takes": tk})
    return out


@app.post("/api/record/start")
async def api_record_start(body: dict):
    try:
        MIRROR["on"] = False            # a take keeps the signer's own right and left hands
        recorder.start(body.get("topic", ""), body.get("signer", ""), body.get("interpreter", False))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"recording": recorder.status()}


@app.post("/api/record/stop")
async def api_record_stop():
    try:
        meta = await asyncio.to_thread(recorder.stop)
    except ValueError as e:
        raise HTTPException(400, str(e))
    print(f"[Rec] saved {meta['topic']}/{meta['take']}: {meta['quality']['frames']} frames, "
          f"{meta['quality']['fps']} fps, quality {'PASS' if meta['quality']['pass'] else 'FAIL'} "
          f"{'; '.join(meta['quality']['problems'])}")
    return meta


@app.get("/api/take/{topic}/{take}")
async def api_take(topic: str, take: str):
    try:
        return recordings.load_take(topic, take)
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(404, str(e))


@app.post("/api/review/{topic}/{take}")
async def api_review(topic: str, take: str, body: dict):
    try:
        recordings.set_review(topic, take, body.get("status", ""), body.get("reviewer", ""))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    last = -1
    try:
        while True:
            try:   # the page sends {"mirror": true/false}
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=1 / 60)
                data = json.loads(msg)
                if "mirror" in data and not recorder.active:
                    MIRROR["on"] = bool(data["mirror"])
            except asyncio.TimeoutError:
                pass
            av = state["avatar"]
            frame_no = av["frame"] if av else 0
            if frame_no != last:       # send each tracked frame once
                last = frame_no
                await websocket.send_text(json.dumps(state))
            else:
                await asyncio.sleep(1 / 120)
    except (WebSocketDisconnect, RuntimeError):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Webcam (+ gloves) -> avatar; open http://127.0.0.1:<port>")
    ap.add_argument("--serial", help="glove USB serial port (default: found automatically when plugged in)")
    ap.add_argument("--camera", type=int, default=0, help="webcam index")
    ap.add_argument("--video", help="test: play this video file instead of the webcam (loops)")
    ap.add_argument("--no-glove", action="store_true", help="camera only")
    ap.add_argument("--mirror", action="store_true", help="start in mirror mode")
    ap.add_argument("--avatar", choices=sorted(AVATARS), default="original")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    CFG.update(serial=args.serial, camera=args.video or args.camera, avatar=AVATARS[args.avatar])
    MIRROR["on"] = args.mirror
    for f in (CFG["avatar"], FACE_MODEL):
        if not f.exists():
            raise SystemExit(f"{f} not found (run git lfs pull in the repo)")
    BODY_MASK["hidden"] = avatar_mask.hidden_body_triangles(CFG["avatar"])
    print(f"[Avatar] {len(BODY_MASK['hidden'])} body triangles under the shirt will not be drawn")
    if not args.video:   # macOS asks for camera access only from the main thread
        probe = cv2.VideoCapture(args.camera)
        probe.release()
    if not args.no_glove:   # waits for the gloves and connects whenever they're plugged in
        threading.Thread(target=serial_reader_thread, daemon=True).start()
    threading.Thread(target=vision_tracker_thread, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
