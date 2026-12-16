"""Live demo: ESP32 flex gloves (USB serial) + webcam MediaPipe tracking -> the avatar in the browser.

    python fusion_server4.py                               # glove on /dev/cu.usbserial-0001, camera 0
    python fusion_server4.py --serial /dev/cu.usbserial-XXXX --camera 1
    python fusion_server4.py --no-camera                   # glove only
    then open http://127.0.0.1:8000

Glove firmware: ../firmware/isl_gloves/isl_gloves.ino (115200 baud, {"left":[..5],"right":[..5]} at 50 Hz).
Without the glove the fingers follow the camera. Nothing is recorded: frames stay in memory only.
"""

import argparse
import asyncio
import json
from pathlib import Path
import math
import threading
import time

import cv2
import mediapipe as mp
import numpy as np
import serial
import uvicorn

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse


# ================= CONFIGURATION =================

SERIAL_PORT = "/dev/cu.usbserial-0001"      # --serial
BAUD_RATE = 115200
CAMERA_INDEX = 0                            # --camera

HERE = Path(__file__).resolve().parent
AVATARS = {                                 # --avatar (served from the repo, not copied)
    "original": HERE.parent.parent / "isl_avatar" / "avatar" / "avatar.glb",
    "v3": HERE.parent.parent / "isl_avatar" / "avatar" / "avatar_v3.glb",
}
AVATAR_FILE = AVATARS["original"]

# MediaPipe confidence thresholds
MIN_DETECTION_CONFIDENCE = 0.2
MIN_TRACKING_CONFIDENCE = 0.2

# ==================================================

app = FastAPI()

latest_state = {
    "timestamp": 0,
    "esp32": {
        "left_flex": [0, 0, 0, 0, 0],
        "right_flex": [0, 0, 0, 0, 0],
        "imu": {
            "roll": 0.0,
            "pitch": 0.0,
            "yaw": 0.0
        },
        "connected": False,
    },
    "vision": {
        "pose": {},
        "head": {
            "yaw": 0.0,
            "pitch": 0.0,
            "roll": 0.0
        },
        "left_hand": None,
        "right_hand": None,
        "blendshapes": {},
    },
}

latest_jpeg = None
frame_lock = threading.Lock()


# ==================================================
# ESP32 SERIAL RECEIVER
# ==================================================

def serial_reader_thread():
    """Reads ESP32 glove data over USB serial."""

    while True:
        try:
            with serial.Serial(
                SERIAL_PORT,
                BAUD_RATE,
                timeout=1
            ) as ser:

                latest_state["esp32"]["connected"] = True
                print(f"[ESP32] Connected on {SERIAL_PORT}")

                while True:
                    try:
                        line = ser.readline().decode(
                            "utf-8",
                            errors="ignore"
                        ).strip()

                    except serial.SerialException:
                        latest_state["esp32"]["connected"] = False
                        break

                    if not line:
                        continue

                    try:
                        data = json.loads(line)

                        if "left" in data:
                            latest_state["esp32"]["left_flex"] = data["left"]

                        if "right" in data:
                            latest_state["esp32"]["right_flex"] = data["right"]

                        elif "flex" in data:
                            latest_state["esp32"]["right_flex"] = data["flex"]

                        if "roll" in data:
                            latest_state["esp32"]["imu"] = {
                                "roll": float(data.get("roll", 0)),
                                "pitch": float(data.get("pitch", 0)),
                                "yaw": float(data.get("yaw", 0)),
                            }

                    except json.JSONDecodeError:

                        try:
                            parts = [
                                float(x)
                                for x in line.split(",")
                                if x.strip()
                            ]

                            if len(parts) >= 10:
                                latest_state["esp32"]["left_flex"] = parts[:5]
                                latest_state["esp32"]["right_flex"] = parts[5:10]

                            elif len(parts) >= 5:
                                latest_state["esp32"]["right_flex"] = parts[:5]

                        except ValueError:
                            pass

        except Exception as e:
            latest_state["esp32"]["connected"] = False
            print(f"[ESP32] Connection error: {e}")
            time.sleep(2)


# ==================================================
# MEDIAPIPE VISION TRACKER
# ==================================================

def vision_tracker_thread():
    """Tracks upper body, hands, face and expressions."""

    global latest_jpeg

    mp_holistic = mp.solutions.holistic
    mp_drawing = mp.solutions.drawing_utils
    mp_styles = mp.solutions.drawing_styles

    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print(
            f"[Vision] Camera {CAMERA_INDEX} could not be opened. Allow camera access for the app "
            "this runs in (System Settings > Privacy & Security > Camera), then restart. "
            "The avatar and glove still work."
        )
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    with mp_holistic.Holistic(
        model_complexity=1,

        # Reduced from 0.35 to 0.2
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,

        refine_face_landmarks=True,

    ) as holistic:

        print(
            "[Vision] Direct 1:1 full upper-body + "
            "neck/head + expressions tracker started (v2)"
        )

        while cap.isOpened():

            ok, frame = cap.read()

            if not ok:
                if isinstance(CAMERA_INDEX, str):           # --video: loop the file
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                time.sleep(0.01)
                continue

            if isinstance(CAMERA_INDEX, str):
                time.sleep(1 / 25)                          # play a file at about real speed

            rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            results = holistic.process(rgb)

            # ------------------------------------------
            # DRAW POSE
            # ------------------------------------------

            if results.pose_landmarks:
                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_holistic.POSE_CONNECTIONS,
                    landmark_drawing_spec=(
                        mp_styles.get_default_pose_landmarks_style()
                    ),
                )

            # ------------------------------------------
            # DRAW HANDS
            # ------------------------------------------

            if results.left_hand_landmarks:
                mp_drawing.draw_landmarks(
                    frame,
                    results.left_hand_landmarks,
                    mp_holistic.HAND_CONNECTIONS
                )

            if results.right_hand_landmarks:
                mp_drawing.draw_landmarks(
                    frame,
                    results.right_hand_landmarks,
                    mp_holistic.HAND_CONNECTIONS
                )

            # ------------------------------------------
            # CAMERA FRAME
            # ------------------------------------------

            ret, buffer = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 80]
            )

            if ret:
                with frame_lock:
                    latest_jpeg = buffer.tobytes()

            # ------------------------------------------
            # UPPER BODY POSE
            # ------------------------------------------

            pose_data = {}

            if results.pose_landmarks:

                lm = results.pose_landmarks.landmark

                for idx in [
                    11, 12,
                    13, 14,
                    15, 16,
                    23, 24
                ]:
                    pose_data[str(idx)] = [
                        lm[idx].x,
                        lm[idx].y,
                        lm[idx].z
                    ]

            # ------------------------------------------
            # HAND LANDMARK SERIALIZATION
            # ------------------------------------------

            def serialize_hand(hand_landmarks):

                if not hand_landmarks:
                    return None

                return [
                    [p.x, p.y, p.z]
                    for p in hand_landmarks.landmark
                ]

            # ------------------------------------------
            # HEAD TRACKING
            # ------------------------------------------

            head_pose = {
                "yaw": 0.0,
                "pitch": 0.0,
                "roll": 0.0
            }

            blendshapes = {}

            if results.face_landmarks:

                fl = results.face_landmarks.landmark

                nose = fl[1]

                left_cheek = fl[234]
                right_cheek = fl[454]

                forehead = fl[10]
                chin = fl[152]

                face_width = (
                    math.hypot(
                        right_cheek.x - left_cheek.x,
                        right_cheek.y - left_cheek.y
                    ) or 0.15
                )

                face_height = (
                    math.hypot(
                        chin.x - forehead.x,
                        chin.y - forehead.y
                    ) or 0.20
                )

                mid_x = 0.5 * (
                    left_cheek.x + right_cheek.x
                )

                mid_y = 0.5 * (
                    left_cheek.y + right_cheek.y
                )

                yaw = float(
                    np.clip(
                        ((nose.x - mid_x) / (face_width * 0.45)) * 0.85,
                        -1.0,
                        1.0
                    )
                )

                pitch = float(
                    np.clip(
                        ((nose.y - mid_y) / (face_height * 0.35)) * 0.65,
                        -0.75,
                        0.75
                    )
                )

                roll = float(
                    np.clip(
                        math.atan2(
                            fl[263].y - fl[33].y,
                            fl[263].x - fl[33].x
                        ),
                        -0.7,
                        0.7
                    )
                )

                head_pose = {
                    "yaw": yaw,
                    "pitch": pitch,
                    "roll": roll
                }

                # --------------------------------------
                # EYE BLINKS
                # --------------------------------------

                left_eye_open = (
                    abs(fl[159].y - fl[145].y) / face_height
                )

                right_eye_open = (
                    abs(fl[386].y - fl[374].y) / face_height
                )

                blendshapes["eyeBlinkLeft"] = float(
                    np.clip(
                        1.0 - (left_eye_open * 22),
                        0,
                        1
                    )
                )

                blendshapes["eyeBlinkRight"] = float(
                    np.clip(
                        1.0 - (right_eye_open * 22),
                        0,
                        1
                    )
                )

                # --------------------------------------
                # MOUTH
                # --------------------------------------

                mouth_open = (
                    abs(fl[13].y - fl[14].y) / face_height
                )

                blendshapes["jawOpen"] = float(
                    np.clip(
                        (mouth_open - 0.02) * 5.0,
                        0,
                        1
                    )
                )

                mouth_width = (
                    math.hypot(
                        fl[291].x - fl[61].x,
                        fl[291].y - fl[61].y
                    ) / face_width
                )

                smile_val = float(
                    np.clip(
                        (mouth_width - 0.36) * 6.0,
                        0,
                        1
                    )
                )

                blendshapes["mouthSmileLeft"] = smile_val
                blendshapes["mouthSmileRight"] = smile_val

                # --------------------------------------
                # EYEBROW RAISE
                # --------------------------------------

                left_brow = (
                    abs(fl[105].y - fl[159].y) / face_height
                )

                right_brow = (
                    abs(fl[334].y - fl[386].y) / face_height
                )

                brow_raise = float(
                    np.clip(
                        (
                            (left_brow + right_brow) * 0.5 - 0.065
                        ) * 18.0,
                        0,
                        1
                    )
                )

                blendshapes["browInnerUp"] = brow_raise
                blendshapes["browOuterUpLeft"] = brow_raise
                blendshapes["browOuterUpRight"] = brow_raise

            # ------------------------------------------
            # UPDATE SHARED STATE
            # ------------------------------------------

            latest_state["timestamp"] = time.time()

            latest_state["vision"] = {
                "pose": pose_data,
                "head": head_pose,

                "right_hand": serialize_hand(
                    results.left_hand_landmarks
                ),

                "left_hand": serialize_hand(
                    results.right_hand_landmarks
                ),

                "blendshapes": blendshapes,
            }


# ==================================================
# MJPEG VIDEO STREAM
# ==================================================

def generate_mjpeg():

    while True:

        with frame_lock:
            frame_bytes = latest_jpeg

        if frame_bytes is not None:

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame_bytes
                + b"\r\n"
            )

        time.sleep(1 / 30)


# ==================================================
# FASTAPI ROUTES
# ==================================================

@app.get("/")
async def get_index():
    return FileResponse(HERE / "index3.html")


@app.get("/avatar.glb")
async def get_avatar():
    return FileResponse(AVATAR_FILE, media_type="model/gltf-binary")


@app.get("/video_feed")
async def video_feed():

    return StreamingResponse(
        generate_mjpeg(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    await websocket.accept()

    try:

        while True:

            await websocket.send_text(
                json.dumps(latest_state)
            )

            await asyncio.sleep(1 / 30)

    except WebSocketDisconnect:
        pass


# ==================================================
# START SERVER
# ==================================================

if __name__ == "__main__":

    ap = argparse.ArgumentParser(description="ESP32 glove + webcam -> avatar (open http://127.0.0.1:<port>)")
    ap.add_argument("--serial", default=SERIAL_PORT, help="glove USB serial port (ls /dev/cu.*)")
    ap.add_argument("--camera", type=int, default=CAMERA_INDEX, help="webcam index")
    ap.add_argument("--no-camera", action="store_true", help="glove only, no webcam tracking")
    ap.add_argument("--no-glove", action="store_true", help="camera only")
    ap.add_argument("--video", help="test: play this video file instead of the webcam (loops)")
    ap.add_argument("--avatar", choices=sorted(AVATARS), default="original")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    SERIAL_PORT, CAMERA_INDEX, AVATAR_FILE = args.serial, args.camera, AVATARS[args.avatar]
    if args.video:
        CAMERA_INDEX = args.video
    if not AVATAR_FILE.exists():
        raise SystemExit(f"{AVATAR_FILE} not found (run git lfs pull in the repo)")

    if not args.no_glove:
        threading.Thread(
            target=serial_reader_thread,
            daemon=True
        ).start()

    if not args.no_camera:
        if not args.video:
            # macOS asks for camera permission only from the main thread: open it here once first.
            probe = cv2.VideoCapture(CAMERA_INDEX)
            probe.release()
        threading.Thread(
            target=vision_tracker_thread,
            daemon=True
        ).start()

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=args.port
    )

