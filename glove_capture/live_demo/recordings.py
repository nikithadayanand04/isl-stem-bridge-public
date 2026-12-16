"""Topic recordings for the live avatar: record a whole explanation (gloves + camera), check it, play it back.

Layout (git-ignored: recordings of people stay on this laptop):
    sessions/<topic>/<take>/motion.jsonl   one line per tracked frame: {"t", "avatar", "esp32"}   (never changed)
    sessions/<topic>/<take>/meta.json      who signed, when, frame rate, gloves, quality check     (never changed)
    sessions/reviews.json                  interpreter review status per take (the only file that changes)

Rules (CLAUDE.md): only a qualified ISL interpreter's (or Deaf ISL expert's) recording of a whole explanation goes
on the avatar for students, one take, never stitched together from separate signs; every take is Draft until an
interpreter approves it; a take that fails the quality check is re-recorded, never patched. The quality check is
the project's own (isl_avatar/tools/motion_qc.py): its limits are imported, not copied.
"""

import json
import os
import re
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SESSIONS = Path(os.environ.get("ISL_SESSIONS_DIR", HERE / "sessions"))   # env: tests keep their takes elsewhere
LESSON = REPO / "isl_avatar" / "player" / "lessons" / "photosynthesis.json"

sys.path.insert(0, str(REPO / "isl_avatar" / "tools"))
import motion_qc as qc  # noqa: E402  (MAX_GAP_FRAMES, MIN_FPS, coverage limits, longest_gap, hand_resting)

SAFE = re.compile(r"^[a-z0-9_]{1,40}$")


def topics():
    """The lesson's chapters: [{"id", "title", "kn_title"}]."""
    data = json.loads(LESSON.read_text(encoding="utf-8"))
    return [{"id": s["id"], "title": s.get("heading", s["id"]), "kn_title": s.get("kn_heading", "")}
            for s in data["sections"] if s.get("kind") == "chapter"]


def _qc_frame(frame):
    """A recorded frame in motion_qc's format: pose in normalized image coordinates (indices 11-24)."""
    av = frame["avatar"]
    if not av or not av.get("pose2d"):
        return {"pose": None}
    w, h = av["size"]
    pose = [[0.0, 0.0]] * 33
    for k, (x, y, _vis) in av["pose2d"].items():
        pose[int(k)] = [x / w, y / h]
    return {"pose": pose}


def hand_present(frame, side):
    """The camera tracks this hand: the arm reaches the wrist and the palm's turn is seen (fingers are the gloves')."""
    av = frame["avatar"]
    if not av:
        return False
    arm = av["arms"].get(side)
    if not arm or arm.get("fore") is None:
        return False
    return bool(av["hands"].get(side))


def quality(frames, duration):
    """The project's recording check applied to a live recording. Returns {"pass", "problems", "warnings", ...}."""
    n = len(frames)
    problems, warnings = [], []
    fps = (n - 1) / duration if duration > 0 and n > 1 else 0.0
    if n < 2:
        return {"pass": False, "problems": ["no frames recorded"], "warnings": [], "fps": fps, "frames": n}
    if fps < qc.MIN_FPS:
        problems.append(f"{fps:.1f} frames/s, below the minimum of {qc.MIN_FPS} (fast handshape changes are lost "
                        "between frames): more light on the signer, close other programs")
    pose_cov = sum(1 for f in frames if f["avatar"] and f["avatar"]["torso"]["shoulders"]) / n
    face_cov = sum(1 for f in frames if f["avatar"] and f["avatar"]["face"]) / n
    if pose_cov < qc.MIN_POSE_COVERAGE:
        problems.append(f"body tracked in {pose_cov:.0%} of frames (needs {qc.MIN_POSE_COVERAGE:.0%})")
    if face_cov < qc.MIN_FACE_COVERAGE:
        problems.append(f"face tracked in {face_cov:.0%} of frames (needs {qc.MIN_FACE_COVERAGE:.0%})")
    gaps = {}
    qframes = [_qc_frame(f) for f in frames]
    for side, key in (("Left", "left_hand"), ("Right", "right_hand")):
        present = [hand_present(f, side) for f in frames]
        if sum(present) < qc.MIN_HAND_PRESENCE * n:
            gaps[side] = None          # this hand isn't signing
            continue
        resting = [qc.hand_resting(q, key) for q in qframes]
        gaps[side] = qc.longest_gap(present, resting)
        if gaps[side] > qc.MAX_GAP_FRAMES:
            problems.append(f"{side.lower()} hand lost for {gaps[side]} frames in a row while signing "
                            f"(max {qc.MAX_GAP_FRAMES})")
    # the fingers come only from the gloves: finger data missing for more than MAX_GAP_FRAMES in a row fails,
    # the same limit as a lost hand
    has_glove = [bool(f.get("esp32", {}).get("connected")) for f in frames]
    glove = sum(has_glove) / n
    if glove == 0:
        problems.append("no gloves: the fingers had no data (plug in the gloves and wait for 'Gloves: connected')")
    else:
        glove_gap = run = 0                  # over the whole take, start and end included
        for g in has_glove:
            run = 0 if g else run + 1
            glove_gap = max(glove_gap, run)
        if glove_gap > qc.MAX_GAP_FRAMES:
            problems.append(f"glove finger data missing for {glove_gap} frames in a row (max {qc.MAX_GAP_FRAMES})")
    return {"pass": not problems, "problems": problems, "warnings": warnings, "fps": round(fps, 1), "frames": n,
            "longest_lost_run": gaps, "pose_coverage": round(pose_cov, 3), "face_coverage": round(face_cov, 3),
            "glove_fraction": round(glove, 3)}


class Recorder:
    """Collects frames while recording; writes the take once, at stop."""

    def __init__(self, root=SESSIONS):
        self.root = Path(root)
        self.active = None
        self.lock = threading.Lock()      # frames arrive on the camera thread, start/stop on the web thread

    def start(self, topic, signer, interpreter):
        with self.lock:
            if self.active:
                raise ValueError("already recording")
            self._start(topic, signer, interpreter)

    def _start(self, topic, signer, interpreter):
        if topic not in {t["id"] for t in topics()}:
            raise ValueError(f"unknown topic {topic!r}")
        signer = " ".join(str(signer).split())[:80]
        if not signer:
            raise ValueError("signer's name is required")
        self.active = {"topic": topic, "signer": signer, "interpreter": bool(interpreter),
                       "started": time.time(), "frames": []}

    def add(self, avatar, esp32):
        with self.lock:
            if self.active is None or avatar is None:
                return
            self.active["frames"].append({"t": time.time() - self.active["started"], "avatar": avatar,
                                          "esp32": {"connected": esp32["connected"],
                                                    "left_flex": list(esp32["left_flex"]),
                                                    "right_flex": list(esp32["right_flex"])}})

    def status(self):
        with self.lock:
            if not self.active:
                return None
            return {"topic": self.active["topic"], "seconds": round(time.time() - self.active["started"], 1),
                "frames": len(self.active["frames"])}

    def stop(self):
        with self.lock:
            if not self.active:
                raise ValueError("not recording")
            rec, self.active = self.active, None
        frames = rec["frames"]
        duration = frames[-1]["t"] - frames[0]["t"] if len(frames) > 1 else 0.0
        take = time.strftime("%Y%m%d-%H%M%S", time.localtime(rec["started"]))
        folder = self.root / rec["topic"] / take
        folder.mkdir(parents=True, exist_ok=False)
        with open(folder / "motion.jsonl", "w", encoding="utf-8") as f:
            for fr in frames:
                f.write(json.dumps(fr, separators=(",", ":")) + "\n")
        meta = {"topic": rec["topic"], "take": take, "signer": rec["signer"],
                "qualified_interpreter": rec["interpreter"],
                "recorded": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(rec["started"])),
                "duration_s": round(duration, 2), "quality": quality(frames, duration)}
        (folder / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta


def _reviews(root):
    p = Path(root) / "reviews.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def set_review(topic, take, status, reviewer, root=SESSIONS):
    """Interpreter review: status 'approved' or 'rejected' (anything else is Draft). Stored apart from the take."""
    if status not in ("approved", "rejected", "draft"):
        raise ValueError("status must be approved, rejected or draft")
    if not (Path(root) / topic / take / "meta.json").exists():
        raise ValueError("no such take")
    reviews = _reviews(root)
    reviews[f"{topic}/{take}"] = {"status": status, "reviewer": " ".join(str(reviewer).split())[:80],
                                  "date": time.strftime("%Y-%m-%d")}
    (Path(root) / "reviews.json").write_text(json.dumps(reviews, indent=2), encoding="utf-8")


def takes(topic, root=SESSIONS):
    """All takes of a topic, newest first, with review status and whether students may see it."""
    if not SAFE.match(topic):
        raise ValueError("bad topic")
    reviews = _reviews(root)
    out = []
    for meta_path in sorted((Path(root) / topic).glob("*/meta.json"), reverse=True):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        review = reviews.get(f"{topic}/{meta['take']}", {"status": "draft"})
        meta["review"] = review
        # for the avatar's explanation: a qualified signer's take that passed the check and isn't rejected
        meta["playable"] = (meta["qualified_interpreter"] and meta["quality"]["pass"]
                            and review["status"] != "rejected")
        out.append(meta)
    return out


def load_take(topic, take, root=SESSIONS):
    if not SAFE.match(topic) or not re.match(r"^\d{8}-\d{6}$", take):
        raise ValueError("bad take")
    path = Path(root) / topic / take / "motion.jsonl"
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
