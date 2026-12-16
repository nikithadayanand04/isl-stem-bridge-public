"""Tests for avatar_mask.py. Run: isl_avatar/.venv/bin/python -m unittest discover glove_capture/live_demo"""

import unittest
from pathlib import Path

import numpy as np

import avatar_mask as am

GLB = Path(__file__).resolve().parents[2] / "isl_avatar" / "avatar" / "avatar.glb"


class RayTest(unittest.TestCase):
    def test_ray_hits_triangle_within_reach_only(self):
        tri = np.array([[[-1, -1, 0.03], [1, -1, 0.03], [0, 1, 0.03]]], float)    # 3 cm in front
        o = np.zeros((2, 3)); d = np.array([[0, 0, 1], [0, 0, -1]], float)
        self.assertEqual(am.ray_hits(o, d, tri, -0.01, 0.05).tolist(), [True, False])
        self.assertEqual(am.ray_hits(o, d, tri, -0.01, 0.02).tolist(), [False, False])


@unittest.skipUnless(GLB.exists(), "avatar.glb not present (git lfs pull)")
class AvatarTest(unittest.TestCase):
    def test_only_skin_under_the_shirt_is_hidden(self):
        hidden = am.hidden_body_triangles(GLB)
        body = am._read_glb(GLB)[am.BODY]
        self.assertTrue(0 < len(hidden) < 0.2 * len(body["tri"]))
        tops = body["pos"][body["tri"][hidden]].max(axis=1)[:, 1]
        shirt_top = am._read_glb(GLB)[am.SHIRT]["pos"][:, 1].max()
        self.assertTrue((tops <= shirt_top + am.REACH).all())      # nothing above the shirt (face, neck top)


if __name__ == "__main__":
    unittest.main()
