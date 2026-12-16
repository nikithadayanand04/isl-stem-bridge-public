"""Phase 3: outfit from the reference: fitted forest-green top with elbow sleeves and a small leaf emblem, cream cargo
trousers, white sneakers. Works on a copy; bone names and shape keys are kept.

Run: Blender -b blender_project/ISL_Educator_phase2b.blend --python phase3_outfit.py -- <out.blend>
Clothes are MPFB library assets (fitted via hairfit.fit_on_fresh_human), recoloured; the body under them is hidden
with MPFB's own hide lists (a MASK modifier), except the forearms, which stay visible below the sleeves.
"""
import importlib.util
import json
import math
import os
import sys

import bmesh
import numpy as np

import bpy
from mathutils import Vector

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("hairfit", os.path.join(here, "hairfit.py"))
hf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf)

out = sys.argv[sys.argv.index("--") + 1]
body = bpy.data.objects["Interpreter"]
rig = bpy.data.objects["InterpreterRig"]
N_BODY = len(body.data.vertices)
keys_before = {o.name: [k.name for k in o.data.shape_keys.key_blocks]
               for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
bones_before = [b.name for b in rig.data.bones]
CLOTHES = f"{hf.DATA}/clothes"
SLEEVE_PAST_ELBOW = 0.03      # m: sleeve ends 3 cm below the elbow ("elbow-length", wrists and forearms free)
report = {}


def bone_head(name):
    return rig.matrix_world @ rig.data.bones["mixamorig:" + name].head_local


ARMS = {side: (bone_head(f"{side}ForeArm"), (bone_head(f"{side}Hand") - bone_head(f"{side}ForeArm")).normalized())
        for side in ("Left", "Right")}


def dominant(obj, v):
    if not v.groups:
        return ""
    g = max(v.groups, key=lambda x: x.weight)
    return obj.vertex_groups[g.group].name


def past_elbow(obj, v, co):
    """How far (m) a vertex lies down the forearm from the elbow, or None if it isn't on a forearm/hand."""
    name = dominant(obj, v)
    for side, (elbow, d) in ARMS.items():
        if name in (f"mixamorig:{side}ForeArm", f"mixamorig:{side}Hand") or name.startswith(f"mixamorig:{side}Hand"):
            return (co - elbow).dot(d)
    return None


def tint_to(mat, target):
    """Multiply the base-colour texture so its mean colour lands on target (linear RGB); keeps the knit/fabric detail."""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex, stack = None, [bsdf.inputs["Base Color"]]           # the image that actually feeds Base Color (not normal maps)
    while stack and tex is None:
        sock = stack.pop()
        for link in sock.links:
            n = link.from_node
            if n.bl_idname == "ShaderNodeTexImage":
                tex = n
            else:
                stack.extend(i for i in n.inputs if i.is_linked)
    px = np.empty(tex.image.size[0] * tex.image.size[1] * 4, np.float32)
    tex.image.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    mean = (px[:, :3] * px[:, 3:]).sum(0) / max(px[:, 3].sum(), 1)
    gain = np.asarray(target) / np.maximum(mean, 1e-4)
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs["B"].default_value = (*gain, 1.0)
    nt.links.new(src, mul.inputs["A"])
    nt.links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    return {"tex_mean": mean.round(4).tolist(), "gain": gain.round(3).tolist()}


# 1. old clothes out (only in this copy)
for name in ("Interpreter.joepal_crude_t-shirt_female", "Interpreter.toigo_wool_pants"):
    bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)

# 2. new clothes. Bone weights come from a body copy without hands and lower forearms: in the rest pose the hands
#    hang beside the hips, and nearest-surface weights made patches of the trousers follow the hands (holes, 12 Dec).
def body_without_hands():
    src = body.copy()
    src.data = body.data.copy()
    src.shape_key_clear()
    src.modifiers.clear()
    bpy.context.scene.collection.objects.link(src)
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.verts.ensure_lookup_table()
    w = src.matrix_world
    drop = [bm.verts[v.index] for v in src.data.vertices
            if (t := past_elbow(src, v, w @ v.co)) is not None and t > SLEEVE_PAST_ELBOW + 0.02]
    bmesh.ops.delete(bm, geom=drop, context="VERTS")
    bm.to_mesh(src.data)
    bm.free()
    return src


WSRC = body_without_hands()
hide = set()
top, d = hf.fit_on_fresh_human(f"{CLOTHES}/toigo_fisherman_sweater/toigo_fisherman_sweater.mhclo", "Clothes",
                               "Interpreter.top", return_delete=True, weight_source=WSRC)
hide_top = {i for i in d if i < N_BODY}
pants, d = hf.fit_on_fresh_human(f"{CLOTHES}/cortu_cargo_pants/cortu_cargo_pants.mhclo", "Clothes",
                                 "Interpreter.cargo_pants", return_delete=True, weight_source=WSRC)
hide |= {i for i in d if i < N_BODY}
shoes, d = hf.fit_on_fresh_human(f"{CLOTHES}/shoes05/shoes05.mhclo", "Clothes", "Interpreter.sneakers",
                                 return_delete=True, weight_source=WSRC)
hide |= {i for i in d if i < N_BODY}

# the top's sleeve and body pieces meet at seams; with slightly different weights they tore apart with arms
# overhead (12 Dec). Merge the seam points, then smooth the weights a little.
bm = bmesh.new()
bm.from_mesh(top.data)
before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
report["top_seam_points_merged"] = before - len(bm.verts)
bm.to_mesh(top.data)
bm.free()
bpy.context.view_layer.objects.active = top
for o in bpy.context.selected_objects:
    o.select_set(False)
top.select_set(True)
bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.5, repeat=3)
bpy.ops.object.mode_set(mode="OBJECT")

# 3. sleeves cut to elbow length along a clean plane (whole-face deletion left ragged ends)
mw = top.matrix_world
mwi = mw.inverted()
report["sleeve_faces_cut"] = 0
for side, (elbow, d) in ARMS.items():
    bm = bmesh.new()
    bm.from_mesh(top.data)
    bm.verts.ensure_lookup_table()
    arm_groups = {i for i, g in enumerate(top.vertex_groups) if g.name.startswith(f"mixamorig:{side}")
                  and any(k in g.name for k in ("Arm", "Hand"))}
    on_arm = lambda v: top.data.vertices[v.index].groups and max(top.data.vertices[v.index].groups,
                                                                    key=lambda x: x.weight).group in arm_groups
    faces = [f for f in bm.faces if any(on_arm(v) for v in f.verts)]
    co = mwi @ (elbow + d * SLEEVE_PAST_ELBOW)
    no = (mwi.to_3x3() @ d).normalized()
    geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    beyond = [f for f in bm.faces if (f.calc_center_median() - co).dot(no) > 0
              and all(((mw @ v.co) - elbow).dot(d) > 0 for v in f.verts)
              and min(((mw @ v.co) - (elbow + d * ((mw @ v.co) - elbow).dot(d))).length for v in f.verts) < 0.09]
    bmesh.ops.delete(bm, geom=beyond, context="FACES")
    report["sleeve_faces_cut"] += len(beyond)
    bm.to_mesh(top.data)
    bm.free()
top.data.update()
bpy.data.objects.remove(WSRC, do_unlink=True)

# body under the top: hidden, except forearm skin from 1 cm above the elbow down (sleeve overlaps it by 4 cm)
bw = body.matrix_world
forearm = {v.index for v in body.data.vertices
           if (t := past_elbow(body, v, bw @ v.co)) is not None and t > -0.01}
hide |= hide_top
# also hide body points with a garment surface right over them (MPFB's lists missed skin at the chest, 12 Dec)
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
trees = [BVHTree.FromObject(o, dg) for o in (top, pants, shoes)]
inv = [o.matrix_world.inverted() for o in (top, pants, shoes)]
ray_hidden = 0
for v in body.data.vertices:
    p, n = bw @ v.co, (bw.to_3x3() @ v.normal).normalized()
    for tree, mi, o in zip(trees, inv, (top, pants, shoes)):
        start = mi @ (p - n * 0.01)
        hit = tree.ray_cast(start, (mi.to_3x3() @ n).normalized(), 0.06)
        if hit[0] is not None:
            if v.index not in hide:
                ray_hidden += 1
            hide.add(v.index)
            break
report["body_verts_hidden_by_ray"] = ray_hidden
hide -= forearm
grp = body.vertex_groups.new(name="Hide.under_outfit")
grp.add(sorted(hide), 1.0, "REPLACE")
mask = body.modifiers.new("Hide under outfit", "MASK")
mask.vertex_group, mask.invert_vertex_group = grp.name, True
body.modifiers.move(list(body.modifiers).index(mask), 0)     # mask before the armature
report["body_verts_hidden"] = len(hide)
report["forearm_verts_kept_visible"] = len(hide_top & forearm)

# 4. colours (targets in linear RGB)
GREEN = (0.027, 0.155, 0.061)     # forest green, sRGB about 46/110/70
CREAM = (0.80, 0.72, 0.56)        # cream/beige, sRGB about 231/220/197 (0.75/0.64/0.46 read olive-khaki)
def flat_colour_keep_detail(mat, colour):
    """Base colour = colour x (texture brightness / its mean): the fabric's light/dark detail without its hue
    (multiplying the cargo texture kept its green tint: it read olive-khaki, 12 Dec)."""
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    src = bsdf.inputs["Base Color"].links[0].from_socket
    tex = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image and "normal" not in n.image.name.lower()
               and n.image.colorspace_settings.name == "sRGB")
    px = np.empty(tex.image.size[0] * tex.image.size[1] * 4, np.float32)
    tex.image.pixels.foreach_get(px)
    lum = (px.reshape(-1, 4)[:, :3] @ np.array([0.2126, 0.7152, 0.0722])).mean()
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    scale = nt.nodes.new("ShaderNodeMath")
    scale.operation, scale.inputs[1].default_value = "MULTIPLY", 1.0 / max(lum, 1e-4)
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    mul.inputs["A"].default_value = (*colour, 1.0)
    nt.links.new(src, bw.inputs["Color"])
    nt.links.new(bw.outputs["Val"], scale.inputs[0])
    nt.links.new(scale.outputs[0], mul.inputs["B"])
    nt.links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    return {"tex_luminance_mean": round(float(lum), 4), "colour": list(colour)}


report["colour"] = {"top": tint_to(top.data.materials[0], GREEN),
                    "pants": flat_colour_keep_detail(pants.data.materials[0], CREAM)}
for o, rough in ((top, 0.85), (pants, 0.8)):
    o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
for o in (top, pants, shoes):
    o.data.materials[0].name = o.name
    sub = o.modifiers.new("Smooth", "SUBSURF")      # after the armature
    sub.levels, sub.render_levels = 1, 1

# 5. leaf emblem on the chest (her left side = +x), a thin leaf-shaped patch laid on the top's surface
def leaf_outline(length=0.045, width=0.022, n=24):
    pts = []
    for i in range(n + 1):                                   # one edge tip to base, other edge back
        t = i / n
        pts.append((width / 2 * math.sin(math.pi * t) * (1 - 0.25 * t), length * (t - 0.5)))
    for i in range(n - 1, 0, -1):
        t = i / n
        pts.append((-width / 2 * math.sin(math.pi * t) * (1 - 0.25 * t), length * (t - 0.5)))
    return pts


dg = bpy.context.evaluated_depsgraph_get()
spine = bone_head("Spine2")
origin = Vector((0.075, spine.y - 0.5, spine.z + 0.06))
hit, loc, normal, _ = top.evaluated_get(dg).ray_cast(top.matrix_world.inverted() @ origin,
                                                    top.matrix_world.inverted().to_3x3() @ Vector((0, 1, 0)))
assert hit, "leaf emblem: no shirt surface found on the chest"
loc, normal = top.matrix_world @ loc, (top.matrix_world.to_3x3() @ normal).normalized()
me = bpy.data.meshes.new("leaf_emblem")
outline = leaf_outline()
me.from_pydata([(x, 0, y) for x, y in outline], [], [list(range(len(outline)))])
leaf = bpy.data.objects.new("Interpreter.leaf_emblem", me)
bpy.context.scene.collection.objects.link(leaf)
leaf.location = loc + normal * 0.003
leaf.rotation_euler = normal.to_track_quat("-Y", "Z").to_euler()
leaf.rotation_euler.rotate_axis("Y", math.radians(-25))      # tilted like the reference's emblem
vein = bpy.data.materials.new("leaf_emblem")
vein.use_nodes = True
vein.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.72, 0.42, 1)   # light leaf green
vein.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
me.materials.append(vein)
bpy.context.view_layer.update()
mwl = leaf.matrix_world.copy()                                # follow the chest bone
leaf.parent = rig
leaf.matrix_parent_inverse = rig.matrix_world.inverted()
leaf.matrix_world = mwl
g = leaf.vertex_groups.new(name="mixamorig:Spine2")
g.add(list(range(len(me.vertices))), 1.0, "REPLACE")
leaf.modifiers.new("Armature", "ARMATURE").object = rig
report["leaf_emblem_at"] = [round(x, 3) for x in loc]

# checks
keys_after = {o.name: [k.name for k in o.data.shape_keys.key_blocks]
              for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys}
report["shape_keys_unchanged"] = all(keys_after.get(n) == k for n, k in keys_before.items() if n in keys_after)
report["removed_meshes"] = sorted(set(keys_before) - set(keys_after))
report["bones_unchanged"] = [b.name for b in rig.data.bones] == bones_before
report["clothes"] = {o.name: {"verts": len(o.data.vertices), "weighted": sum(1 for v in o.data.vertices if v.groups)}
                     for o in (top, pants, shoes)}
print("REPORT", json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
