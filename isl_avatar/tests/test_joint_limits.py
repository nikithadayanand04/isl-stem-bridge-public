"""Tests for pipeline/joint_limits.py. Run: python -m unittest discover tests"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import joint_limits as jl  # noqa: E402

# A finger bone whose hinge is tilted between X and Z, like this rig's index PIP.
H = jl._unit((-0.449, 0.0, 0.894))
PIP = {'type': 'finger2', 'flex_axis': H}
MCP = {'type': 'finger1', 'flex_axis': H}
WRIST = {'type': 'wrist', 'flex_axis': (0.45, 0.0, 0.89), 'deviation_axis': (0.89, 0.0, -0.45)}


def about(axis, deg):
    return jl.q_from_rotvec(tuple(c * math.radians(deg) for c in jl._unit(axis)))


class DecomposeTest(unittest.TestCase):
    def test_round_trip(self):
        h, s = jl.axes_for(MCP)
        for flex, spread, twist in [(0, 0, 0), (40, 10, 0), (-20, -5, 15), (90, 14, -30)]:
            q = jl.compose(flex, spread, twist, h, s)
            got = jl.decompose(q, h, s)
            for a, b in zip(got, (flex, spread, twist)):
                self.assertAlmostEqual(a, b, places=6)

    def test_pure_flex_reads_as_flex(self):
        h, s = jl.axes_for(PIP)
        flex, spread, twist = jl.decompose(about(H, 60), h, s)
        self.assertAlmostEqual(flex, 60, places=6)
        self.assertAlmostEqual(spread, 0, places=6)
        self.assertAlmostEqual(twist, 0, places=6)

    def test_identity(self):
        self.assertEqual(jl.decompose((1, 0, 0, 0), *jl.axes_for(PIP)), (0.0, 0.0, 0.0))


class ClampTest(unittest.TestCase):
    def test_backward_bend_is_cut_to_minus_10(self):
        q, cut = jl.clamp(about(H, -60), PIP)
        flex, _, _ = jl.decompose(q, *jl.axes_for(PIP))
        self.assertAlmostEqual(flex, -10, places=6)
        self.assertEqual(cut[0][0], 'flex')

    def test_magnitude_only_limit_would_have_passed_it(self):
        # the old clamp allowed up to 115 deg of any direction at the PIP; -60 deg is within that
        self.assertLess(60, 115)
        self.assertTrue(jl.violations(about(H, -60), PIP))

    def test_normal_curl_untouched(self):
        q0 = about(H, 70)
        q, cut = jl.clamp(q0, PIP)
        self.assertEqual(cut, [])
        self.assertLess(jl.q_angle_deg(q, q0), 1e-6)

    def test_over_curl_cut_to_95(self):
        q, _ = jl.clamp(about(H, 130), PIP)
        self.assertAlmostEqual(jl.decompose(q, *jl.axes_for(PIP))[0], 95, places=6)

    def test_pip_side_bend_and_twist_removed(self):
        h, s = jl.axes_for(PIP)
        q, cut = jl.clamp(jl.compose(50, 20, 25, h, s), PIP)
        flex, spread, twist = jl.decompose(q, h, s)
        self.assertAlmostEqual(flex, 50, places=6)
        self.assertAlmostEqual(spread, 0, places=6)
        self.assertAlmostEqual(twist, 0, places=6)
        self.assertEqual({c[0] for c in cut}, {'spread', 'twist'})

    def test_mcp_spread_limited_to_15(self):
        h, s = jl.axes_for(MCP)
        q, _ = jl.clamp(jl.compose(30, 40, 0, h, s), MCP)
        self.assertAlmostEqual(jl.decompose(q, h, s)[1], 15, places=6)

    def test_wrist_deviation_is_asymmetric(self):
        h, s = jl.axes_for(WRIST)
        radial, _ = jl.clamp(jl.compose(0, 40, 0, h, s), WRIST)
        ulnar, _ = jl.clamp(jl.compose(0, -40, 0, h, s), WRIST)
        self.assertAlmostEqual(jl.decompose(radial, h, s)[1], 20, places=6)
        self.assertAlmostEqual(jl.decompose(ulnar, h, s)[1], -30, places=6)

    def test_quaternion_sign_does_not_matter(self):
        q = about(H, -40)
        neg = tuple(-c for c in q)
        self.assertLess(jl.q_angle_deg(jl.clamp(q, PIP)[0], jl.clamp(neg, PIP)[0]), 1e-6)

    def test_clamped_result_has_no_violations(self):
        h, s = jl.axes_for(MCP)
        for flex in range(-180, 181, 20):
            for spread in (-60, 0, 60):
                q, _ = jl.clamp(jl.compose(flex, spread, 40, h, s), MCP)
                self.assertEqual(jl.violations(q, MCP), [])


class TwistWrapTest(unittest.TestCase):
    def test_twist_crossing_180_does_not_flip(self):
        h, s = jl.axes_for(WRIST)
        frames = [jl.compose(0, 0, t, h, s) for t in (160, 170, 178, -178, -170, -160)]
        out, hint = [], None
        for q in frames:
            new, _, hint = jl.clamp_continuous(q, WRIST, hint)
            out.append(new)
        steps = [jl.q_angle_deg(a, b) for a, b in zip(out, out[1:])]
        self.assertLess(max(steps), 1e-6)                    # stays at the +95 end
        self.assertAlmostEqual(jl.decompose(out[-1], h, s)[2], 95, places=6)

    def test_tracked_turn_back_is_followed_not_trapped(self):
        # computer, left wrist: the tracker turns -79 -> +92 and later back to rest (-5); the clamp must
        # end at -5, not stay at -95
        h, s = jl.axes_for(WRIST)
        hint, out = None, None
        for t in (-79, -40, 10, 60, 92, 90, 50, 0, -5):
            out, _, hint = jl.clamp_continuous(jl.compose(0, 0, t, h, s), WRIST, hint)
        self.assertAlmostEqual(jl.decompose(out, h, s)[2], -5, places=6)

    def test_without_hint_it_would_flip(self):
        h, s = jl.axes_for(WRIST)
        a, _ = jl.clamp(jl.compose(0, 0, 178, h, s), WRIST)
        b, _ = jl.clamp(jl.compose(0, 0, -178, h, s), WRIST)
        self.assertGreater(jl.q_angle_deg(a, b), 160)   # +95 -> -95: 190 deg, 170 the short way


class ConfigTest(unittest.TestCase):
    def test_config_covers_every_hand_bone(self):
        axes = jl.load_axes()
        for side in ('Left', 'Right'):
            for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
                for j in (1, 2, 3):
                    self.assertIn(f'mixamorig:{side}Hand{f}{j}', axes)
            self.assertIn(f'mixamorig:{side}Hand', axes)
        for entry in axes.values():
            h, s = jl.axes_for(entry)
            self.assertAlmostEqual(jl._dot(h, jl.Y), 0, places=4)   # hinge is across the bone
            self.assertAlmostEqual(jl._dot(h, s), 0, places=4)


if __name__ == '__main__':
    unittest.main()
