"""Phase 2a: MPFB subsurface skin + braid hair on a working copy.

Run: Blender -b blender_project/ISL_Educator_phase1_start.blend --python phase2a_skin_hair.py -- <out.blend>
Keeps every bone name and shape key. Removes the ponytail (only in the copy).
"""
import json
import sys

import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService

DATA = "/Users/nikitha/Library/Application Support/Blender/4.5/extensions/.user/user_default/mpfb/data"
out = sys.argv[sys.argv.index("--") + 1]
body = bpy.data.objects["Interpreter"]
keys_before = [k.name for k in body.data.shape_keys.key_blocks]
rig = bpy.data.objects["InterpreterRig"]


def fit_on_fresh_human(mhclo, asset_type, name):
    """Fit an MPFB asset on a fresh human with the avatar's settings, then rig it to the avatar."""
    p = {k[len("MPFB_HUM_"):]: body[k] for k in body.keys() if k.startswith("MPFB_HUM_")}
    macro = {k: float(p[k]) for k in ("gender", "age", "muscle", "weight", "proportions", "height", "cupsize", "firmness")}
    macro["race"] = {k: float(p[k]) for k in ("asian", "caucasian", "african")}
    fresh = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
    asset = HumanService.add_mhclo_asset(mhclo, fresh, asset_type=asset_type, subdiv_levels=0,
                                         material_type="MAKESKIN", set_up_rigging=False)
    bpy.context.view_layer.update()
    mw = asset.matrix_world.copy()
    asset.parent = None
    asset.matrix_world = mw
    for m in list(asset.modifiers):
        asset.modifiers.remove(m)
    for o in [fresh] + [c for c in bpy.data.objects if c.parent == fresh]:
        bpy.data.objects.remove(o, do_unlink=True)
    asset.name = name
    # weights from the avatar's body (nearest surface), then the avatar's armature
    for vg in body.vertex_groups:
        if vg.name.startswith("mixamorig:"):
            asset.vertex_groups.new(name=vg.name)
    dt = asset.modifiers.new("weights", "DATA_TRANSFER")
    dt.object = body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = asset
    bpy.ops.object.modifier_apply(modifier=dt.name)
    asset.parent = rig
    asset.matrix_parent_inverse = rig.matrix_world.inverted()
    arm = asset.modifiers.new("Armature", "ARMATURE")
    arm.object = rig
    return asset

# skin: MPFB's subsurface skin model, same texture as before (tone is adjusted in phase 2b)
HumanService.set_character_skin(f"{DATA}/skins/young_caucasian_female/young_caucasian_female.mhmat", body,
                                skin_type="ENHANCED_SSS")

# hair: ponytail out, braid in. This avatar's mesh no longer has MakeHuman's helper vertices that hair is fitted
# to, so the braid is fitted on a fresh MPFB human built from the avatar's stored settings (checked: its body is
# identical to the avatar's, 0.0000 m at every vertex; scripts/fresh_human_check.py), then moved onto the avatar
# and weighted to the avatar's own rig from the body's weights.
old = bpy.data.objects["Interpreter.ponytail01"]
bpy.data.objects.remove(old, do_unlink=True)
hair = fit_on_fresh_human(f"{DATA}/hair/braid01/braid01.mhclo", "Hair", "Interpreter.braid01")
mhmat_black = f"{DATA}/hair/braid01/toigo_braid01_black/toigo_braid01_black.mhmat"

report = {"hair_object": hair.name, "hair_parent": hair.parent.name if hair.parent else None,
          "hair_modifiers": [(m.type, getattr(m, "object", None) and m.object.name) for m in hair.modifiers],
          "hair_vertex_groups": len(hair.vertex_groups), "hair_verts": len(hair.data.vertices),
          "hair_weighted": sum(1 for v in hair.data.vertices if v.groups), "black_mhmat": mhmat_black,
          "shape_keys_kept": [k.name for k in body.data.shape_keys.key_blocks] == keys_before}
for obj in (body, hair):
    for m in obj.data.materials:
        report[f"nodes:{obj.name}:{m.name}"] = [(n.bl_idname, n.name, n.label) for n in m.node_tree.nodes]
print("REPORT", json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=out, copy=False)
print("SAVED", out)
