"""Tests for pipeline/finger_fit.py: fitting a finger inside the joint limits instead of clamping it."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import finger_fit as ff  # noqa: E402
import joint_limits as jl  # noqa: E402

IDENTITY = (1.0, 0.0, 0.0, 0.0)


def chain():
    """A straight finger along +Y, hinge about local X, phalanges 45/25/20 mm."""
    def joint(kind, head, length):
        return {'entry': {'type': kind, 'flex_axis': [1.0, 0.0, 0.0]}, 'offset_q': IDENTITY,
                'head': head, 'length': length}
    return [joint('finger1', (0.0, 0.09, 0.0), 0.045), joint('finger2', (0.0, 0.045, 0.0), 0.025),
            joint('finger3', (0.0, 0.025, 0.0), 0.020)]


def pose(c, parts):
    return [jl.compose(f, s, t, *jl.axes_for(j['entry'])) for j, (f, s, t) in zip(c, parts)]


def inside(c, values):
    for j, v in zip(c, values):
        lim = jl.LIMITS[j['entry']['type']]
        for part in ff.PARTS:
            lo, hi = lim[part]
            if not lo - 1e-6 <= v[part] <= hi + 1e-6:
                return False
    return True


class FingerFitTest(unittest.TestCase):
    def test_valid_pose_is_kept(self):
        c = chain()
        q = pose(c, [(40, 8, 0), (60, 0, 0), (30, 0, 0)])
        values, cost, ccost = ff.fit_chain(c, q)
        self.assertLess(math.sqrt(cost), 1e-4)
        self.assertAlmostEqual(values[0]['flex'], 40, delta=0.5)
        self.assertAlmostEqual(values[1]['flex'], 60, delta=0.5)

    def test_impossible_side_bend_fits_closer_than_the_clamp_and_stays_inside(self):
        # PIP bent 35 deg sideways (impossible), DIP twisted: the clamp straightens the finger sideways;
        # the fit moves the side bend to the MCP spread (allowed up to 15 deg)
        c = chain()
        q = pose(c, [(30, 0, 0), (50, 35, 0), (20, 0, 25)])
        values, cost, ccost = ff.fit_chain(c, q)
        self.assertTrue(inside(c, values))
        self.assertLess(cost, ccost * 0.6)
        self.assertGreater(values[0]['spread'], 5)

    def test_never_worse_than_the_clamp(self):
        c = chain()
        for parts in ([(-40, 30, 20), (100, 20, 10), (10, -30, 0)], [(0, 0, 0), (0, 0, 80), (0, 40, 0)]):
            values, cost, ccost = ff.fit_chain(c, pose(c, parts))
            self.assertLessEqual(cost, ccost + 1e-15)
            self.assertTrue(inside(c, values))

    def test_chain_points_straight_finger(self):
        c = chain()
        pts = ff.chain_points(c, [IDENTITY] * 3)
        self.assertAlmostEqual(pts[-1][1], 0.09 + 0.045 + 0.025 + 0.020, places=9)


if __name__ == '__main__':
    unittest.main()
