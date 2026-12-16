"""Render the outfit in arm poses to check for skin showing through or torn clothes. Nothing saved.

Run: Blender -b <file.blend> --python pose_check.py -- <out_dir>
Poses (both arms): side = arms out (55 deg from rest); overhead = 150 deg up; sign = forward 55 deg, elbows bent 80 deg
(hands in front of the chest, where most signs happen).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects["InterpreterRig"]
if rig.animation_data:                   # no baked sign may drive the pose at render time (NLA re-applied it, 12 Dec)
    rig.animation_data.action = None
    rig.animation_data.use_nla = False
    print("NLA tracks muted for this check:", len(rig.animation_data.nla_tracks))
to_arm = rig.matrix_world.inverted().to_3x3()


def rotate(bone, axis_world, deg):
    """Rotate a pose bone about a world axis through its head (in its parent's current pose)."""
    pb = rig.pose.bones["mixamorig:" + bone]
    bpy.context.view_layer.update()
    h = pb.head.copy()
    R = Matrix.Rotation(math.radians(deg), 4, (to_arm @ Vector(axis_world)).normalized())
    pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def reset():
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()


POSES = {
    "side": [("LeftArm", (0, 1, 0), -55), ("RightArm", (0, 1, 0), 55)],
    "overhead": [("LeftArm", (0, 1, 0), -150), ("RightArm", (0, 1, 0), 150)],
    "sign": [("LeftArm", (1, 0, 0), -55), ("RightArm", (1, 0, 0), -55),      # negative = forward (she faces -y)
             ("LeftForeArm", (1, 0, 0), -80), ("RightForeArm", (1, 0, 0), -80)],
}
for n, loc, e in (("key", (1.2, -2.0, 2.0), 160), ("fill", (-1.5, -1.5, 1.4), 60), ("rim", (0, 1.8, 2.0), 100)):
    ld = bpy.data.lights.new(n, "AREA"); ld.energy, ld.size = e, 1.5
    lo = bpy.data.objects.new(n, ld); scene.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); scene.collection.objects.link(cam); scene.camera = cam
cd.lens = 50
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", -1
scene.render.resolution_x, scene.render.resolution_y = 700, 800
for pose, moves in POSES.items():
    reset()
    for bone, axis, deg in moves:
        rotate(bone, axis, deg)
    hand = rig.matrix_world @ rig.pose.bones["mixamorig:LeftHand"].head
    print(f"POSE {pose}: left hand at z {hand.z:.2f} m, y {hand.y:.2f} m")
    for view, loc in (("front", (0, -2.6, 1.2)), ("q34", (1.7, -1.9, 1.3)), ("side", (2.6, 0, 1.2))):
        cam.location = loc
        cam.rotation_euler = (Vector((0, 0, 1.15)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{out}/{pose}_{view}.png"
        bpy.ops.render.render(write_still=True)
