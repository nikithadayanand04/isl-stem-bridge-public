"""Tests for pipeline/filters.py. Run: python -m unittest discover tests"""

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import filters as fl  # noqa: E402
import joint_limits as jl  # noqa: E402


def about_z(deg):
    return jl.q_from_rotvec((0.0, 0.0, math.radians(deg)))


class OneEuroTest(unittest.TestCase):
    def test_still_pose_unchanged(self):
        qs = [about_z(30)] * 20
        for q in fl.one_euro_quat(qs, 60):
            self.assertLess(jl.q_angle_deg(q, qs[0]), 1e-9)

    def test_jitter_reduced(self):
        rnd = random.Random(1)
        qs = [about_z(40 + rnd.uniform(-4, 4)) for _ in range(120)]
        out = fl.one_euro_quat(qs, 60)
        self.assertLess(fl.max_step_deg(out), fl.max_step_deg(qs) / 3)

    def test_fast_real_motion_kept(self):
        # 0 -> 90 deg in 0.25 s, then a hold: after the hold settles, the filter is on target
        qs = [about_z(min(90, i * 6)) for i in range(15)] + [about_z(90)] * 45
        out = fl.one_euro_quat(qs, 60)
        self.assertLess(jl.q_angle_deg(out[-1], about_z(90)), 0.5)
        self.assertLess(jl.q_angle_deg(out[30], about_z(90)), 3.0)

    def test_zero_phase_has_no_lag(self):
        qs = [about_z(45 * math.sin(2 * math.pi * 1.0 * i / 60)) for i in range(180)]
        out = fl.one_euro_quat(qs, 60)
        peak_in = max(range(40, 100), key=lambda i: qs[i][3])
        peak_out = max(range(40, 100), key=lambda i: out[i][3])
        self.assertLessEqual(abs(peak_in - peak_out), 1)

    def test_sign_flips_in_input_ignored(self):
        qs = [about_z(20)] * 10
        qs = [q if i % 2 else tuple(-c for c in q) for i, q in enumerate(qs)]
        out = fl.one_euro_quat(qs, 60)
        self.assertLess(fl.max_step_deg(out), 1e-6)

    def test_fps_aware(self):
        # the same 1 s of jitter at 30 and 60 fps is smoothed to a similar degree
        rnd = random.Random(2)
        a = [about_z(rnd.uniform(-3, 3)) for _ in range(30)]
        b = [about_z(rnd.uniform(-3, 3)) for _ in range(60)]
        ra = fl.max_step_deg(fl.one_euro_quat(a, 30)) / fl.max_step_deg(a)
        rb = fl.max_step_deg(fl.one_euro_quat(b, 60)) / fl.max_step_deg(b)
        self.assertLess(ra, 0.5)
        self.assertLess(rb, 0.5)


if __name__ == '__main__':
    unittest.main()
