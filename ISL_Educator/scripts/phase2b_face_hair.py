"""Phase 2b: skin, hair, eyes and brows on a working copy. Bone names and shape keys are kept.

Run: Blender -b blender_project/ISL_Educator_phase1_start.blend --python phase2b_face_hair.py -- <out.blend> [tint] [join_y]
tint: strength of the warm skin tint (0 = MPFB's skin as is); join_y: hair join line (m). Prints measured numbers for the report.
"""
import importlib.util
import json
import os
import sys

import bmesh
import numpy as np

import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("hairfit", os.path.join(here, "hairfit.py"))
hf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf)

args = sys.argv[sys.argv.index("--") + 1:]
out = args[0]
tint = float(args[1]) if len(args) > 1 else 0.5   # chosen 11 Dec from face renders at 0 / 0.3 / 0.45 / 0.6
body = bpy.data.objects["Interpreter"]
keys_before = {o.name: [k.name for k in o.data.shape_keys.key_blocks]
               for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
bones_before = [b.name for b in bpy.data.objects["InterpreterRig"].data.bones]
report = {}

# 1. skin: MPFB's subsurface skin (same texture), then a warm tint towards the reference's fair-wheatish tone
HumanService.set_character_skin(f"{hf.DATA}/skins/young_caucasian_female/young_caucasian_female.mhmat", body,
                                skin_type="ENHANCED_SSS")
for slot in body.material_slots:                 # body, lips, ears, nails...: each has its own copy of the inputs
    skin = slot.material.node_tree.nodes["Interpreter.body"]
    skin.inputs["colorMixIn"].default_value = (0.75, 0.41, 0.26, 1.0)   # fair-wheatish, sRGB 224/172/140
    skin.inputs["colorMixInStrength"].default_value = tint * (0.3 if slot.material.name.endswith(".lips") else 1.0)
report["skin_tint"] = tint

# 2. hair: her own slicked-back hair in front of the join line, French braid behind it.
#    MPFB's braids all have a side fringe over the right eye; ISL needs the brows and eyes visible.
JOIN_Y = float(args[2]) if len(args) > 2 else 0.03  # metres; join line between her hair and the braid
OVERLAP = 0.01


def keep_faces(obj, test):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mw = obj.matrix_world
    gone = [f for f in bm.faces if not test(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return len(gone)


pony = bpy.data.objects["Interpreter.ponytail01"]
braid = hf.fit_on_fresh_human(f"{hf.DATA}/hair/elvs_french_braid_variation/elvs_french_braid_variation.mhclo",
                              "Hair", "Interpreter.french_braid")
report["hair_faces_removed"] = {"ponytail01": keep_faces(pony, lambda c: c.y < JOIN_Y + OVERLAP),
                                "french_braid": keep_faces(braid, lambda c: c.y > JOIN_Y)}


def _pixels(img):
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(-1, 4)


def tex_mean(mat):
    """Mean colour (linear RGB) of a material's base-colour texture, weighted by its alpha map (or own alpha)."""
    nodes = mat.node_tree.nodes
    col = nodes.get("DiffuseTexture") or next(n for n in nodes if n.bl_idname == "ShaderNodeTexImage")
    alpha = nodes.get("AlphaMapTexture") or col
    px, w = _pixels(col.image), _pixels(alpha.image)[:, 3]
    return (px[:, :3] * w[:, None]).sum(0) / w.sum()


def tint_to(mat, target):
    """Multiply the base-colour texture so its mean lands on target; keeps the texture's detail. Returns numbers."""
    mean = tex_mean(mat)
    gain = np.asarray(target) / np.maximum(mean, 1e-4)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs["B"].default_value = (*gain, 1.0)
    nt.links.new(src, mul.inputs["A"])
    nt.links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    return {"tex_mean": mean.round(4).tolist(), "gain": gain.round(3).tolist()}


bm_mat, pony_mat = braid.data.materials[0], pony.data.materials[0]
HAIR = np.array([0.030, 0.020, 0.015])            # target mean colour (linear): dark brown-black, as in the reference
report["hair_colour"] = {"target": HAIR.tolist()}
for name, m in (("french_braid", bm_mat), ("ponytail01", pony_mat)):
    report["hair_colour"][name] = tint_to(m, HAIR)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5    # same sheen on both pieces

# 3. eyes: left as they were. A clear coat for "wet" eyes was tried and removed: the eye mesh's see-through cornea
#    layer then reflected the light as white blotches across the iris (renders 11 Dec).

# 4. brows and lashes: a flat dark brown matching the hair (they read light grey-brown before). Their shape comes
#    from the alpha map, which is kept; the colour texture is replaced by a constant (reading its mean failed: the
#    brow texture's pixels came back red-only, 0.0305/0/0).
BROW_DENSITY = 2.0
report["brows_lashes"] = {}
for name, col in (("Interpreter.eyebrow010", (0.035, 0.022, 0.016)), ("Interpreter.eyelashes02", (0.012, 0.009, 0.008))):
    m = bpy.data.objects[name].data.materials[0]
    b = m.node_tree.nodes["Principled BSDF"]
    for link in list(b.inputs["Base Color"].links):
        m.node_tree.links.remove(link)
    b.inputs["Base Color"].default_value = (*col, 1.0)
    if name.endswith("eyebrow010"):          # denser brows: they are mostly see-through, so colour alone barely shows
        alpha_src = b.inputs["Alpha"].links[0].from_socket
        mul = m.node_tree.nodes.new("ShaderNodeMath")
        mul.operation, mul.use_clamp = "MULTIPLY", True
        mul.inputs[1].default_value = BROW_DENSITY
        m.node_tree.links.new(alpha_src, mul.inputs[0])
        m.node_tree.links.new(mul.outputs[0], b.inputs["Alpha"])
    report["brows_lashes"][name] = col
report["brow_density"] = BROW_DENSITY

# checks: names the signs, website and live demo depend on
keys_after = {o.name: [k.name for k in o.data.shape_keys.key_blocks]
              for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
report["shape_keys_unchanged"] = all(keys_after.get(n) == k for n, k in keys_before.items())
report["bones_unchanged"] = [b.name for b in bpy.data.objects["InterpreterRig"].data.bones] == bones_before
report["braid"] = {"verts": len(braid.data.vertices), "weighted": sum(1 for v in braid.data.vertices if v.groups),
                   "armature": [m.object.name for m in braid.modifiers if m.type == "ARMATURE"]}
print("REPORT", json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
