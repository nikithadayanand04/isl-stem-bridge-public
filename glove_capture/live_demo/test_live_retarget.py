"""Tests for live_retarget.py. Run: isl_avatar/.venv/bin/python -m unittest discover glove_capture/live_demo"""

import math
import unittest

import numpy as np

import live_retarget as lr


def flat_hand(curl_deg=0.0):
    """21 landmarks of a hand in avatar frame: palm facing +Z, fingers up (+Y), index on +X; fingers bent by curl_deg per joint toward the palm (-Z... here +Z)."""
    pts = [None] * 21
    pts[0] = np.zeros(3)
    xs = {"Index": 3.0, "Middle": 1.0, "Ring": -1.0, "Pinky": -3.0}
    for name, x in xs.items():
        chain = lr.FINGERS[name]
        p = np.array([x, 8.0, 0.0])
        pts[chain[0]] = p.copy()
        d = np.array([0.0, 1.0, 0.0])
        for i in chain[1:]:
            a = math.radians(curl_deg)
            d = np.array([0.0, d[1] * math.cos(a) - d[2] * math.sin(a), d[1] * math.sin(a) + d[2] * math.cos(a)])
            p = p + 3.0 * d
            pts[i] = p.copy()
    for k, i in enumerate(lr.FINGERS["Thumb"]):
        pts[i] = np.array([4.0 + 2.0 * k, 2.0 + 2.0 * k, 0.0])
    return pts


class MappingTest(unittest.TestCase):
    def test_to_avatar_axes_and_aspect(self):
        np.testing.assert_allclose(lr.to_avatar((0.5, 0.25, 0.1), 640, 480), [320.0, -120.0, -64.0])

    def test_hybrid_direction_uses_pixels_for_screen_and_world_for_depth(self):
        # image: elbow straight below the shoulder in pixels; world: arm points 30 deg toward the camera
        d = lr.hybrid_direction((0.5, 0.2, 0), (0.5, 0.5, 0), (0, 0, 0), (0, math.cos(math.radians(30)), -0.5), 640, 480)
        self.assertAlmostEqual(d[0], 0.0, places=6)
        self.assertAlmostEqual(math.degrees(math.asin(d[2])), 30.0, places=4)
        self.assertLess(d[1], 0)

    def test_aspect_ratio_is_corrected(self):
        # 45 deg in normalized coords on a 4:3 image is atan(0.75) in pixels
        d = lr.hybrid_direction((0, 0, 0), (0.1, 0.1, 0), (0, 0, 0), (1, 1, 0), 640, 480)
        self.assertAlmostEqual(math.degrees(math.atan2(-d[1], d[0])), math.degrees(math.atan(0.75)), places=4)


class GatingTest(unittest.TestCase):
    def setUp(self):
        self.img = [(0.5, 0.5, 0.0)] * 33
        self.world = [(0.0, 0.0, 0.0)] * 33
        self.img[lr.R_EL], self.world[lr.R_EL] = (0.4, 0.7, 0.0), (-0.1, 0.3, 0.0)
        self.img[lr.R_WR], self.world[lr.R_WR] = (0.4, 0.9, 0.0), (-0.1, 0.6, 0.0)

    def test_hidden_arm_is_not_driven(self):
        vis = [1.0] * 33
        vis[lr.L_EL] = 0.2
        out = lr.arm_targets(self.img, self.world, vis, 640, 480)
        self.assertIsNone(out["Left"])
        self.assertIsNotNone(out["Right"])

    def test_hidden_wrist_keeps_upper_arm_only(self):
        vis = [1.0] * 33
        vis[lr.R_WR] = 0.1
        out = lr.arm_targets(self.img, self.world, vis, 640, 480)
        self.assertIsNotNone(out["Right"]["upper"])
        self.assertIsNone(out["Right"]["fore"])

    def test_torso_without_hips(self):
        vis = [1.0] * 33
        vis[lr.L_HIP] = vis[lr.R_HIP] = 0.1
        w = list(self.world)
        w[lr.L_SH], w[lr.R_SH] = (0.2, 0, 0), (-0.2, 0, 0)
        out = lr.torso_targets(w, vis)
        np.testing.assert_allclose(out["shoulders"], [1, 0, 0], atol=1e-9)
        self.assertIsNone(out["hips"])
        self.assertIsNone(out["up"])


class ReachTest(unittest.TestCase):
    def test_wrist_in_shoulder_widths(self):
        img = [(0.5, 0.5, 0.0)] * 33
        img[lr.L_SH], img[lr.R_SH] = (0.6, 0.4, 0), (0.4, 0.4, 0)     # 128 px apart on 640x480
        img[lr.L_WR] = (0.7, 0.4 - 64 / 480, 0)                         # 64 px right of the left shoulder, 64 px up
        vis = [1.0] * 33
        vis[lr.R_WR] = 0.1
        out = lr.reach_targets(img, vis, 640, 480)
        np.testing.assert_allclose(out["Left"], [(64 + 64) / 128, 64 / 128], atol=1e-9)
        self.assertIsNone(out["Right"])


class HandTest(unittest.TestCase):
    def test_straight_hand(self):
        h = lr.hand_targets(flat_hand(0))
        np.testing.assert_allclose(h["along"], np.array([1, 8, 0]) / math.hypot(1, 8), atol=1e-6)
        np.testing.assert_allclose(h["across"], [1, 0, 0], atol=0.3)
        for n in ("Index", "Middle", "Ring", "Pinky"):
            self.assertTrue(all(a < 1.0 for a in h["fingers"][n]), (n, h["fingers"][n]))

    def test_curled_hand_bends_each_joint(self):
        h = lr.hand_targets(flat_hand(40))
        for n in ("Index", "Middle", "Ring", "Pinky"):
            np.testing.assert_allclose(h["fingers"][n], [40, 40, 40], atol=1.0)

    def test_flexion_is_clamped(self):
        h = lr.hand_targets(flat_hand(120))
        self.assertTrue(all(a <= lr.FINGER_MAX_DEG for n in ("Index", "Middle") for a in h["fingers"][n]))


class HeadTest(unittest.TestCase):
    def test_frontal_face(self):
        pts = [np.zeros(3)] * 478
        pts[33], pts[263] = np.array([-30.0, 0, 0]), np.array([30.0, 0, 0])
        pts[152], pts[10] = np.array([0, -60.0, 5]), np.array([0, 50.0, 0])
        hb = lr.head_basis(pts)
        np.testing.assert_allclose(hb["x"], [1, 0, 0], atol=1e-9)
        self.assertAlmostEqual(hb["y"][1], 1.0, places=2)
        self.assertAlmostEqual(float(np.dot(hb["x"], hb["y"])), 0.0, places=9)


class OneEuroTest(unittest.TestCase):
    def test_constant_stays_and_step_converges(self):
        f = lr.OneEuro(min_cutoff=1.0, beta=0.3)
        for k in range(10):
            self.assertAlmostEqual(float(f(2.0, k / 30)), 2.0)
        y = [float(f(5.0, (10 + k) / 30)) for k in range(60)]
        self.assertTrue(all(a <= b + 1e-12 for a, b in zip(y, y[1:])))
        self.assertGreater(y[-1], 4.9)

    def test_jitter_is_reduced(self):
        rng = np.random.default_rng(0)
        f = lr.OneEuro(min_cutoff=1.2, beta=0.4)
        x = rng.normal(0, 0.02, 300)      # about 1 deg of noise on a unit direction vector
        y = np.array([float(f(v, k / 30)) for k, v in enumerate(x)])
        self.assertLess(np.std(np.diff(y[30:])), 0.3 * np.std(np.diff(x[30:])))

    def test_filters_reset_unseen(self):
        fs = lr.Filters(min_cutoff=1.0, beta=0.0)
        fs("a", [0.0], 0.0)
        fs.end_frame()
        fs.end_frame()                    # "a" not seen: reset
        self.assertEqual(fs("a", [9.0], 1.0), [9.0])


if __name__ == "__main__":
    unittest.main()
