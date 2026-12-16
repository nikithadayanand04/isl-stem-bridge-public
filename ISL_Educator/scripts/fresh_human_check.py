"""Can a fresh MPFB human, made from the avatar's stored settings, stand in for it when fitting hair/clothes?

Run: Blender -b <avatar.blend> --python fresh_human_check.py
Builds the fresh human in memory (nothing saved) and compares its first 13,380 vertices (the body; helpers come
after) with the avatar's rest shape, in world space.
"""
import numpy as np

import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService

body = bpy.data.objects["Interpreter"]
p = {k[len("MPFB_HUM_"):]: body[k] for k in body.keys() if k.startswith("MPFB_HUM_")}
macro = {k: float(p[k]) for k in ("gender", "age", "muscle", "weight", "proportions", "height", "cupsize", "firmness")}
macro["race"] = {k: float(p[k]) for k in ("asian", "caucasian", "african")}
fresh = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
bpy.context.view_layer.update()

dg = bpy.context.evaluated_depsgraph_get()
fe = fresh.evaluated_get(dg).to_mesh()
F = np.array([fresh.matrix_world @ v.co for v in fe.vertices])
basis = body.data.shape_keys.key_blocks[0].data
A = np.array([body.matrix_world @ v.co for v in basis])
n = len(A)
d = np.linalg.norm(F[:n] - A, axis=1)
print("CHECK fresh verts", len(F), "| avatar verts", n)
print(f"CHECK distance body vs fresh (m): median {np.median(d):.4f}  p95 {np.percentile(d, 95):.4f}  max {d.max():.4f}")
off = (A - F[:n]).mean(0)
d2 = np.linalg.norm(F[:n] + off - A, axis=1)
print(f"CHECK after removing a constant offset {np.round(off, 4)}: median {np.median(d2):.4f} p95 {np.percentile(d2, 95):.4f} max {d2.max():.4f}")
head = A[:, 2] > A[:, 2].max() - 0.25
print(f"CHECK head region (top 25 cm): median {np.median(d2[head]):.4f} max {d2[head].max():.4f}")
