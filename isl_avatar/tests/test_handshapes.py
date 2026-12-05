"""Tests for pipeline/handshapes.py."""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import handshapes as hs  # noqa: E402


class LibraryTest(unittest.TestCase):
    def test_library_loads_and_stays_inside_limits(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
        import joint_limits as jl
        lib = hs.load_library()
        self.assertGreaterEqual(len(lib), 6)
        for name, t in lib.items():
            self.assertEqual(len(t), 15, name)
            types = ['thumb1', 'thumb2', 'thumb3'] + ['finger1', 'finger2', 'finger3'] * 4
            for v, typ in zip(t, types):
                lo, hi = jl.LIMITS[typ]['flex']
                self.assertTrue(lo <= v <= hi, f'{name} {typ} {v}')

    def test_no_sign_is_labelled_yet(self):
        # snapping needs an interpreter's labels; none exist, so nothing may be snapped
        self.assertEqual(hs.load_labels(), {})


class ClassifierTest(unittest.TestCase):
    def setUp(self):
        self.lib = hs.load_library()

    def noisy(self, name, amp, rnd):
        return [v + rnd.uniform(-amp, amp) for v in self.lib[name]]

    def test_templates_classify_as_themselves(self):
        for name in self.lib:
            self.assertEqual(hs.classify_sequence([self.lib[name]], self.lib)[0][0], name)

    def test_hysteresis_ignores_brief_flicker(self):
        rnd = random.Random(0)
        seq = [self.noisy('fist', 3, rnd) for _ in range(10)] + [self.lib['point']] * 2 + \
              [self.noisy('fist', 3, rnd) for _ in range(10)]
        labels = [l[0] for l in hs.classify_sequence(seq, self.lib, hold=4)]
        self.assertEqual(set(labels), {'fist'})

    def test_real_change_followed_after_hold(self):
        seq = [self.lib['fist']] * 10 + [self.lib['point']] * 10
        labels = [l[0] for l in hs.classify_sequence(seq, self.lib, hold=4)]
        self.assertEqual(labels[9], 'fist')
        self.assertEqual(labels[13], 'point')

    def test_allowed_restricts_choices(self):
        out = hs.classify_sequence([self.lib['v']], self.lib, allowed={'fist', 'flat'})
        self.assertIn(out[0][0], {'fist', 'flat'})

    def test_snap_weights_ease_in(self):
        labels = hs.classify_sequence([self.lib['fist']] * 10, self.lib)
        w = hs.snap_weights(labels, strength=0.7, ease=6)
        self.assertEqual(w[0], 0.0)
        self.assertTrue(all(a <= b for a, b in zip(w, w[1:])))
        self.assertLessEqual(max(w), 0.7)


if __name__ == '__main__':
    unittest.main()
