import sys, importlib.util, bpy, bmesh
from mathutils import Vector
spec = importlib.util.spec_from_file_location("hf", "scripts/hairfit.py"); hf = importlib.util.module_from_spec(spec); spec.loader.exec_module(hf)
a = sys.argv[sys.argv.index("--") + 1:]; out, pz, bz, tag = a[0], float(a[1]), float(a[2]), a[3]
def keep(o, test):
    bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world
    gone = [f for f in bm.faces if not test(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.to_mesh(o.data); bm.free(); return len(gone)
pony = bpy.data.objects["Interpreter.ponytail01"]
import numpy as np
body = bpy.data.objects["Interpreter"]
V = np.array([body.matrix_world @ v.co for v in body.data.shape_keys.key_blocks[0].data])
gap = float(a[4]) if len(a) > 4 else 0.02
def back_of_head(z, x):
    m = (np.abs(V[:, 2] - z) < 0.01) & (np.abs(V[:, 0] - x) < 0.015)
    return V[m, 1].max() if m.any() else -1
braid = hf.fit_on_fresh_human(f"{hf.DATA}/hair/elvs_french_braid_variation/elvs_french_braid_variation.mhclo", "Hair", "b")
y0 = pz   # join line (y, metres): slicked-back hair in front of it, French braid behind it
print("CUT pony", keep(pony, lambda c: c.y < y0 + gap), "braid", keep(braid, lambda c: c.y > y0))
if len(a) > 5:
    for o, col in ((pony, (1, 0.1, 0.1, 1)), (braid, (0.1, 0.4, 1, 1))):
        m = bpy.data.materials.new("dbg"); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
        o.data.materials.clear(); o.data.materials.append(m)
scene = bpy.context.scene; scene.render.engine = "BLENDER_EEVEE_NEXT"
rig = bpy.data.objects["InterpreterRig"]; head = rig.matrix_world @ rig.pose.bones["mixamorig:Head"].head + Vector((0,0,0.06))
for n, loc in (("k", (0.8, -2, 2.2)), ("r", (-0.5, 2, 2.0))):
    ld = bpy.data.lights.new(n, "AREA"); ld.energy = 300; ld.size = 2
    lo = bpy.data.objects.new(n, ld); scene.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (head - lo.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); scene.collection.objects.link(cam); scene.camera = cam
cd.lens = 60; scene.render.resolution_x = scene.render.resolution_y = 500
for view, off in (("front", Vector((0, -1.2, 0))), ("side", Vector((1.2, 0.1, 0))), ("back", Vector((0.35, 1.15, -0.05))), ("nape", Vector((0.15, 0.7, 0.0)))):
    cam.location = head + off + Vector((0, 0, -0.08 if view == "back" else 0))
    cam.rotation_euler = ((head + Vector((0, 0, -0.12))) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{out}/kit_{tag}_{view}.png"; bpy.ops.render.render(write_still=True)
