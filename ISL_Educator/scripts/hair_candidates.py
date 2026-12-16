"""Fit each braid style on the avatar (via a matching fresh human) and render front + back. Nothing saved.
Run: Blender -b blender_project/ISL_Educator_phase2a.blend --python hair_candidates.py -- <out_dir>"""
import os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
import importlib.util
spec = importlib.util.spec_from_file_location("p2", os.path.join(os.path.dirname(__file__), "hairfit.py"))
hf = importlib.util.module_from_spec(spec); spec.loader.exec_module(hf)
DATA = hf.DATA
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
for o in list(bpy.data.objects):
    if o.name == "Interpreter.braid01":
        bpy.data.objects.remove(o, do_unlink=True)
rig = bpy.data.objects["InterpreterRig"]
head = rig.matrix_world @ rig.pose.bones["mixamorig:Head"].head
ld = bpy.data.lights.new("k", "AREA"); ld.energy = 300; ld.size = 2
lo = bpy.data.objects.new("k", ld); scene.collection.objects.link(lo); lo.location = (0.8, -2, 2.2)
lo.rotation_euler = (head - lo.location).to_track_quat("-Z", "Y").to_euler()
l2 = bpy.data.objects.new("k2", ld.copy()); scene.collection.objects.link(l2); l2.location = (0, 2.2, 2.0)
l2.rotation_euler = (head - l2.location).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); scene.collection.objects.link(cam); scene.camera = cam
cd.lens = 70
scene.render.resolution_x = scene.render.resolution_y = 600
for style in ["braid01", "elvs_french_braid_variation", "elvs_double_mh_braid", "elvs_unkempt_french_braid"]:
    hair = hf.fit_on_fresh_human(f"{DATA}/hair/{style}/{style}.mhclo", "Hair", "cand")
    for view, off in (("front", Vector((0, -1.1, 0.0))), ("back", Vector((0.25, 1.1, -0.1)))):
        cam.location = head + off + Vector((0, 0, 0.02))
        cam.rotation_euler = ((head + Vector((0, 0, -0.08 if view == "back" else 0.06))) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{out}/{style}_{view}.png"
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(hair, do_unlink=True)
    print("DONE", style)
