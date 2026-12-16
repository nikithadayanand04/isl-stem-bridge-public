"""Phase 1: read-only inspection of the avatar .blend. Writes a JSON report; changes nothing.

Run: Blender -b <file.blend> --python inspect_avatar.py -- <out.json>
"""
import json
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
r = {"file": bpy.data.filepath, "blender": bpy.app.version_string,
     "render_engine": bpy.context.scene.render.engine, "scenes": [s.name for s in bpy.data.scenes]}

r["objects"] = []
for o in bpy.data.objects:
    e = {"name": o.name, "type": o.type, "parent": o.parent.name if o.parent else None,
         "modifiers": [(m.type, m.name) for m in o.modifiers], "hidden": o.hide_render}
    if o.type == "MESH":
        me = o.data
        e.update(verts=len(me.vertices), faces=len(me.polygons),
                 quads=sum(len(p.vertices) == 4 for p in me.polygons),
                 materials=[m.name for m in me.materials if m],
                 shape_keys=[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
                 vertex_groups=len(o.vertex_groups), uv_layers=[u.name for u in me.uv_layers],
                 dims=[round(d, 3) for d in o.dimensions])
    if o.type == "ARMATURE":
        bones = o.data.bones
        e.update(bones=len(bones), bone_names=[b.name for b in bones],
                 constraints=sum(len(pb.constraints) for pb in o.pose.bones),
                 ik=[pb.name for pb in o.pose.bones if any(c.type == "IK" for c in pb.constraints)])
    r["objects"].append(e)

r["materials"] = {}
for m in bpy.data.materials:
    nodes = [n.bl_idname for n in m.node_tree.nodes] if m.use_nodes and m.node_tree else []
    info = {"nodes": nodes}
    for n in (m.node_tree.nodes if m.use_nodes and m.node_tree else []):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            g = lambda k: n.inputs[k].default_value if k in n.inputs else None
            info["principled"] = {"roughness": g("Roughness"), "subsurface_weight": g("Subsurface Weight"),
                                  "base_color_linked": n.inputs["Base Color"].is_linked}
    r["materials"][m.name] = info

r["actions"] = [{"name": a.name, "frames": list(a.frame_range), "fcurves": len(a.fcurves)} for a in bpy.data.actions]
r["images"] = [{"name": i.name, "size": list(i.size)} for i in bpy.data.images]
r["cameras"] = [o.name for o in bpy.data.objects if o.type == "CAMERA"]
r["lights"] = [(o.name, o.data.type) for o in bpy.data.objects if o.type == "LIGHT"]
r["hair_curves"] = [o.name for o in bpy.data.objects if o.type in ("CURVES", "CURVE")]
r["particle_systems"] = [(o.name, ps.name) for o in bpy.data.objects for ps in getattr(o, "particle_systems", [])]
r["addons"] = sorted(bpy.context.preferences.addons.keys())
json.dump(r, open(out, "w"), indent=1, default=str)
print("WROTE", out)
