"""Tests for recordings.py. Run: isl_avatar/.venv/bin/python -m unittest discover glove_capture/live_demo"""

import json
import tempfile
import unittest
from pathlib import Path

import recordings as rec


def frame(left=True, right=True, glove=True, left_wrist=(380, 300), face=True):
    """A recorded frame: 640x480, shoulders at y=200, hips at y=400; the left wrist where given (pixels)."""
    pose2d = {str(i): [320, 300, 1.0] for i in range(11, 25)}
    pose2d["11"], pose2d["12"] = [380, 200, 1.0], [260, 200, 1.0]
    pose2d["23"], pose2d["24"] = [360, 400, 1.0], [280, 400, 1.0]
    pose2d["15"], pose2d["16"] = [left_wrist[0], left_wrist[1], 1.0], [260, 300, 1.0]
    arm = {"upper": [0, -1, 0], "fore": [0, 0, 1]}
    hand = {"along": [0, 1, 0], "across": [1, 0, 0]}
    return {"t": 0.0, "esp32": {"connected": glove, "left_flex": [0] * 5, "right_flex": [0] * 5},
            "avatar": {"size": [640, 480], "pose2d": pose2d, "torso": {"shoulders": [1, 0, 0]},
                       "face": {"eyeBlinkLeft": 0.1} if face else None,
                       "arms": {"Left": arm if left else None, "Right": arm if right else None},
                       "hands": {"Left": hand if left else None, "Right": hand if right else None}}}


def timed(frames, fps=25.0):
    for i, f in enumerate(frames):
        f["t"] = i / fps
    return frames, (len(frames) - 1) / fps


class QualityTest(unittest.TestCase):
    def test_clean_recording_passes(self):
        q = rec.quality(*timed([frame() for _ in range(100)]))
        self.assertTrue(q["pass"], q["problems"])
        self.assertEqual(q["longest_lost_run"], {"Left": 0, "Right": 0})

    def test_hand_lost_more_than_three_frames_fails(self):
        frames = [frame() for _ in range(100)]
        for i in range(40, 44):                   # 4 frames lost in the middle, hand in front of the body
            frames[i] = frame(left=False)
        q = rec.quality(*timed(frames))
        self.assertFalse(q["pass"])
        self.assertEqual(q["longest_lost_run"]["Left"], 4)

    def test_three_lost_frames_still_pass(self):
        frames = [frame() for _ in range(100)]
        for i in range(40, 43):
            frames[i] = frame(left=False)
        self.assertTrue(rec.quality(*timed(frames))["pass"])

    def test_resting_hand_is_not_lost(self):
        frames = [frame() for _ in range(100)]
        for i in range(40, 60):                   # left wrist low and out to the side: resting
            frames[i] = frame(left=False, left_wrist=(470, 390))
        q = rec.quality(*timed(frames))
        self.assertTrue(q["pass"], q["problems"])

    def test_low_frame_rate_fails(self):
        q = rec.quality(*timed([frame() for _ in range(60)], fps=15))
        self.assertFalse(q["pass"])
        self.assertIn("frames/s", q["problems"][0])

    def test_face_coverage(self):
        frames = [frame(face=i % 5 != 0) for i in range(100)]   # face in 80%
        q = rec.quality(*timed(frames))
        self.assertFalse(q["pass"])
        self.assertTrue(any("face tracked" in p for p in q["problems"]))

    def test_no_gloves_fails(self):
        q = rec.quality(*timed([frame(glove=False) for _ in range(50)]))
        self.assertFalse(q["pass"])
        self.assertTrue(any("no gloves" in p for p in q["problems"]))
        self.assertEqual(q["glove_fraction"], 0.0)

    def test_glove_dropout_more_than_three_frames_fails(self):
        frames = [frame() for _ in range(100)]
        for i in range(40, 44):
            frames[i] = frame(glove=False)
        self.assertFalse(rec.quality(*timed(frames))["pass"])
        for i in range(40, 44):
            frames[i] = frame(glove=i != 43)      # 3 frames missing: passes
        self.assertTrue(rec.quality(*timed(frames))["pass"])

    def test_glove_missing_at_the_start_counts(self):
        frames = [frame(glove=i >= 10) for i in range(100)]   # plugged in 10 frames late
        q = rec.quality(*timed(frames))
        self.assertFalse(q["pass"])
        self.assertTrue(any("glove finger data missing for 10" in p for p in q["problems"]))

    def test_glove_does_not_replace_a_lost_camera_hand(self):
        frames = [frame() for _ in range(100)]
        for i in range(40, 44):
            frames[i] = frame(left=False, glove=True)
        self.assertFalse(rec.quality(*timed(frames))["pass"])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, interpreter=True, n=60):
        r = rec.Recorder(self.root)
        r.start("leaf", "  Test   Signer ", interpreter)
        for _ in range(n):
            r.add(frame()["avatar"], frame()["esp32"])
        r.active["frames"] = timed(r.active["frames"])[0]
        return r.stop()

    def test_topics_are_the_lesson_chapters(self):
        ids = [t["id"] for t in rec.topics()]
        self.assertIn("leaf", ids)
        self.assertIn("introduction", ids)

    def test_unknown_topic_and_missing_name_refused(self):
        r = rec.Recorder(self.root)
        with self.assertRaises(ValueError):
            r.start("../../etc", "x", True)
        with self.assertRaises(ValueError):
            r.start("leaf", "   ", True)

    def test_take_written_once_and_listed(self):
        meta = self.record()
        self.assertEqual(meta["signer"], "Test Signer")
        folder = self.root / "leaf" / meta["take"]
        self.assertEqual(len((folder / "motion.jsonl").read_text().splitlines()), 60)
        takes = rec.takes("leaf", self.root)
        self.assertEqual(takes[0]["review"]["status"], "draft")
        self.assertTrue(takes[0]["playable"])
        self.assertEqual(len(rec.load_take("leaf", meta["take"], self.root)), 60)

    def test_not_a_qualified_signer_is_not_playable(self):
        self.record(interpreter=False)
        self.assertFalse(rec.takes("leaf", self.root)[0]["playable"])

    def test_review_is_stored_apart_and_rejection_blocks_playback(self):
        meta = self.record()
        before = (self.root / "leaf" / meta["take"] / "meta.json").read_text()
        rec.set_review("leaf", meta["take"], "rejected", "Interpreter", self.root)
        self.assertEqual((self.root / "leaf" / meta["take"] / "meta.json").read_text(), before)
        t = rec.takes("leaf", self.root)[0]
        self.assertEqual(t["review"]["status"], "rejected")
        self.assertFalse(t["playable"])
        self.assertIn("leaf/" + meta["take"], json.loads((self.root / "reviews.json").read_text()))

    def test_bad_names_refused(self):
        with self.assertRaises(ValueError):
            rec.load_take("leaf", "../../x", self.root)
        with self.assertRaises(ValueError):
            rec.takes("../x", self.root)


if __name__ == "__main__":
    unittest.main()
