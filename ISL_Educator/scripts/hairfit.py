"""Shared: fit an MPFB asset (hair, clothes) onto the avatar via a fresh MPFB human with identical body.

The avatar's mesh lost MakeHuman's helper vertices that MPFB fits hair/clothes to. A fresh MPFB human built from the
avatar's stored settings has an identical body (0.0000 m at every vertex: scripts/fresh_human_check.py) plus the
helpers, so assets are fitted on it, moved to the avatar, and weighted to the avatar's own rig from the body.
"""
import bpy
from bl_ext.user_default.mpfb.services.humanservice import HumanService

DATA = "/Users/nikitha/Library/Application Support/Blender/4.5/extensions/.user/user_default/mpfb/data"


def fit_on_fresh_human(mhclo, asset_type, name, return_delete=False, weight_source=None):
    """Fit an MPFB asset on a fresh human with the avatar's settings, then rig it to the avatar."""
    body, rig = bpy.data.objects["Interpreter"], bpy.data.objects["InterpreterRig"]
    p = {k[len("MPFB_HUM_"):]: body[k] for k in body.keys() if k.startswith("MPFB_HUM_")}
    macro = {k: float(p[k]) for k in ("gender", "age", "muscle", "weight", "proportions", "height", "cupsize", "firmness")}
    macro["race"] = {k: float(p[k]) for k in ("asian", "caucasian", "african")}
    fresh = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
    asset = HumanService.add_mhclo_asset(mhclo, fresh, asset_type=asset_type, subdiv_levels=0,
                                         material_type="MAKESKIN", set_up_rigging=False)
    bpy.context.view_layer.update()
    # body vertices MPFB hides under this asset (same indices on the avatar: the bodies are identical)
    dg = next((g for g in fresh.vertex_groups if g.name.startswith("Delete.")), None)
    delete = sorted(v.index for v in fresh.data.vertices if dg and any(x.group == dg.index for x in v.groups))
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
    dt.object = weight_source or body      # e.g. a body copy without hands, so hips don't follow the hands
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
    return (asset, delete) if return_delete else asset



def clear_face(hair, margin_y=0.03, above_eyes=0.065, below_eyes=0.10, half_width=0.085):
    """Delete hair faces that hang in front of the face (forehead to cheeks), so brows and eyes stay visible.

    ISL uses the brows and eyes grammatically; MPFB's braid styles all have a side fringe over one eye.
    Box is relative to the eyeballs: in front of their front surface + margin_y, between below_eyes under and
    above_eyes over their centre, within half_width of the face's middle. Returns the number of faces removed.
    """
    import bmesh
    import numpy as np
    eyes = bpy.data.objects["Interpreter.high-poly"]
    E = np.array([eyes.matrix_world @ v.co for v in eyes.data.vertices])
    ez, ey, ex = E[:, 2].mean(), E[:, 1].min(), E[:, 0].mean()
    mw = hair.matrix_world
    bm = bmesh.new()
    bm.from_mesh(hair.data)
    gone = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        if c.y < ey + margin_y and ez - below_eyes < c.z < ez + above_eyes and abs(c.x - ex) < half_width:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(hair.data)
    bm.free()
    hair.data.update()
    return len(gone)
