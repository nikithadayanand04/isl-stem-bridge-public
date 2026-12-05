"""Tests for pipeline/glove.py with synthetic data (no real glove recording is used or needed)."""

import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))
import glove  # noqa: E402


def hand_points(bend_fraction):
    """21 points of a planar hand; each finger's MCP and PIP bent so that camera_bends() = 90 * fraction."""
    pts = [[0.0, 0.0, 0.0]] + [[0.0, 0.0, 0.0]] * 20
    pts = [list(p) for p in pts]
    bases = {'thumb': (-0.03, 0.02), 'index': (-0.02, 0.08), 'middle': (0.0, 0.085),
             'ring': (0.02, 0.08), 'pinky': (0.04, 0.07)}
    for f, chain in glove.CHAINS.items():
        total = glove.FIST[f] * bend_fraction
        bx, by = bases[f]
        if f == 'thumb':
            ids, start = (1, 2, 3, 4), [bx * 0.5, by * 0.5, 0.0]
            pts[1] = start
            d = [bx - start[0], by - start[1], 0.0]
            n = math.hypot(d[0], d[1])
            d = [d[0] / n, d[1] / n, 0.0]
            p = [start[0] + d[0] * 0.04, start[1] + d[1] * 0.04, 0.0]
            pts[2] = p
            angles = (total / 2, total / 2)
            seg_ids = (3, 4)
            heading = 0.0
            for sid, ang in zip(seg_ids, angles):
                heading += math.radians(ang)
                dir_ = [d[0] * math.cos(heading), d[1] * math.cos(heading), math.sin(heading)]
                p = [p[0] + dir_[0] * 0.03, p[1] + dir_[1] * 0.03, p[2] + dir_[2] * 0.03]
                pts[sid] = p
            continue
        mcp_id = chain[1]
        pts[mcp_id] = [bx, by, 0.0]
        d = [bx, by, 0.0]
        n = math.hypot(bx, by)
        d = [d[0] / n, d[1] / n, 0.0]
        p, heading = pts[mcp_id], 0.0
        for sid, ang in ((chain[2], total / 2), (chain[3], total / 2), (chain[3] + 1, 0.0)):
            heading += math.radians(ang)
            dir_ = [d[0] * math.cos(heading), d[1] * math.cos(heading), math.sin(heading)]
            p = [p[0] + dir_[0] * 0.03, p[1] + dir_[1] * 0.03, p[2] + dir_[2] * 0.03]
            pts[sid] = p
    return pts


class CameraBendTest(unittest.TestCase):
    def test_straight_and_fist(self):
        for frac in (0.0, 0.5, 1.0):
            for f, v in glove.camera_bends(hand_points(frac)).items():
                self.assertAlmostEqual(v, 90 * frac, delta=0.5, msg=f)


class AlignAndCompareTest(unittest.TestCase):
    def make(self, tmp, offset, noise=0.0):
        signal = lambda t: 0.5 + 0.45 * math.sin(2 * math.pi * 0.4 * t) * math.sin(2 * math.pi * 0.13 * t + 1)
        frames = [{'t': i / 25, 'right_hand_world': hand_points(signal(i / 25))} for i in range(250)]
        motion = Path(tmp) / 'motion.json'
        motion.write_text(json.dumps({'fps': 25, 'frames': frames}))
        path = Path(tmp) / 'glove.csv'
        t0 = 1_700_000_000.0
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['laptop_time', 'hand', 'seq', 'esp_ms'] + [f'raw_{f}' for f in glove.FINGERS]
                       + [f'ang_{f}' for f in glove.FINGERS])
            for k in range(1300):                      # 50 Hz for 26 s, starting 3 s before the video
                t = k / 50 - 3.0
                ang = 90 * signal(t - offset) + noise * math.sin(k * 1.7)
                w.writerow([f'{t0 + t:.4f}', 'R', k, k * 20] + [2000] * 5 + [f'{ang:.1f}'] * 5)
        return motion, path, t0

    def test_offset_found_and_error_small(self):
        with tempfile.TemporaryDirectory() as tmp:
            motion, path, t0 = self.make(tmp, offset=1.3)
            rows = glove.load_glove(path, 'right')
            camera, _ = glove.load_camera(motion, 'right')
            start, r = glove.find_offset(camera, rows, max_lag=5)
            self.assertAlmostEqual(start, t0 + 1.3, delta=0.05)
            self.assertGreater(r, 0.99)
            report, _ = glove.compare(camera, rows, start)
            for f in glove.FINGERS:
                self.assertLess(report[f]['mae_deg'], 2.0, f)

    def test_uncalibrated_sensor_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            motion, path, t0 = self.make(tmp, offset=0.0)
            text = path.read_text().splitlines()
            head, rows = text[0], text[1:]
            rows = [','.join(r.split(',')[:-1] + ['-1']) for r in rows]      # pinky not calibrated
            path.write_text('\n'.join([head] + rows) + '\n')
            report, _ = glove.compare(glove.load_camera(motion, 'right')[0], glove.load_glove(path, 'right'), t0)
            self.assertEqual(report['pinky']['n'], 0)
            self.assertLess(report['index']['mae_deg'], 2.0)


if __name__ == '__main__':
    unittest.main()
