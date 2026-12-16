"""Render standard views of the character (front, 3/4, face, hands) to PNG. Never saves the .blend.

Run: Blender -b <file.blend> --python render_views.py -- <out_dir> [cycles]
A temporary camera and three-point light are added for the render only. Lights lowered 11 Dec (cheeks were
clipping at 235/255, hiding skin tone); compare only renders made with the same lights.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, engine = args[0], (args[1] if len(args) > 1 else "eevee")
os.makedirs(out_dir, exist_ok=True)
scene = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = bpy.data.objects["Interpreter"]
only = set(args[3].split(",")) if len(args) > 3 else None   # render only these views

# rest pose, arms as in the file; one frame with no action so the pose is the rest pose
if rig.animation_data:
    rig.animation_data.action = None
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.shape_keys and o.data.shape_keys.animation_data:
        o.data.shape_keys.animation_data.action = None
bpy.context.view_layer.update()


def bone_pos(name):
    return rig.matrix_world @ rig.pose.bones["mixamorig:" + name].head


def light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size = energy, size
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


light("key", (1.2, -2.0, 2.0), 160, 1.5)
light("fill", (-1.5, -1.5, 1.4), 60, 2.0)
light("rim", (0.0, 1.8, 2.0), 100, 1.0)
scene.world = scene.world or bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.33, 0.35, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.5

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = "CYCLES" if engine == "cycles" else "BLENDER_EEVEE_NEXT"
if engine == "cycles":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(args[2]) if len(args) > 2 else 64
    scene.cycles.use_denoising = True
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = float(os.environ.get("EXPOSURE", "0"))   # stops; same value for compared renders

head, hips = bone_pos("Head"), bone_pos("Hips")
hand_l, hand_r = bone_pos("LeftHand"), bone_pos("RightHand")
views = {
    "front_full": (Vector((0, -4.2, 0.95)), Vector((0, 0, 0.8)), 85, (900, 1350)),
    "three_quarter": (Vector((2.6, -3.3, 1.05)), Vector((0, 0, 0.8)), 85, (900, 1350)),
    "face": (head + Vector((0, -0.85, 0.08)), head + Vector((0, 0, 0.07)), 85, (1000, 1000)),
    "back": (head + Vector((0.45, 1.25, -0.2)), head + Vector((0, 0, -0.18)), 60, (900, 1000)),
    "hand_right": (hand_r + Vector((0.05, -0.45, 0.05)), hand_r + Vector((0, 0, -0.06)), 85, (1000, 1000)),
}
for name, (loc, target, lens, res) in views.items():
    if only and name not in only:
        continue
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(out_dir, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
