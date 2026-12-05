"""Render close-ups of one sign at chosen frames (avatar only, never video frames), headless.

    blender -b avatar/avatar_v3.blend -P blender/render_frames.py -- <sign> <out_prefix> <frame|a:b:step> ... [--side=Right]
    blender -b avatar/avatar_source.blend -P blender/render_frames.py -- <sign> --worst 3

--worst N prints the N frames with the most backward-bent finger joints (in this file) and renders nothing.
Each frame gives <out_prefix>_f<frame>_<side>.png: a close-up of each hand from the front, Workbench engine.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import joint_limits as jl  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
sign = args[0]
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
ad = arm.animation_data
action = next(t.strips[0].action for t in ad.nla_tracks if t.name == sign)
ad.use_nla, ad.action = False, action
for pb in arm.pose.bones:
    for con in pb.constraints:
        if con.name.startswith('ISL '):
            con.mute = True      # show the keys, as exported

if args[1] == '--worst':
    axes_file = arm.data.get('isl_hinge_axes')
    axes = jl.load_axes(ROOT / axes_file if axes_file else jl.CONFIG)
    count = {}
    a, b = (int(x) for x in action.frame_range)
    for f in range(a, b + 1):
        bpy.context.scene.frame_set(f)
        n = 0
        for bone, e in axes.items():
            if e['type'][-1] in '23':
                q = arm.pose.bones[bone].rotation_quaternion
                n += any(p == 'flex' and v < -10 for p, v in jl.violations(tuple(q), e))
        count[f] = n
    worst = sorted(count, key=count.get, reverse=True)[:int(args[2])]
    print('WORST', ' '.join(f'{f}:{count[f]}' for f in sorted(worst)))
    raise SystemExit

prefix, sides = args[1], ('Right', 'Left')
frames = []
for a in args[2:]:
    if a.startswith('--side='):
        sides = (a.split('=', 1)[1],)
    elif ':' in a:                                  # a:b:step
        lo, hi, st = (int(x) for x in a.split(':'))
        frames += list(range(lo, hi + 1, st))
    else:
        frames.append(int(a))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = sc.render.resolution_y = 420
sc.display.shading.light = 'STUDIO'
cam = bpy.data.objects.new('isl_check_cam', bpy.data.cameras.new('isl_check_cam'))
sc.collection.objects.link(cam)
cam.data.lens = 60
sc.camera = cam
for f in frames:
    sc.frame_set(f)
    for side in sides:
        hb = arm.pose.bones[f'mixamorig:{side}Hand']
        c = arm.matrix_world @ (hb.tail + (hb.tail - hb.head) * 0.6)
        cam.location = c + Vector((0, -0.38, 0.03))
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{prefix}_f{f}_{side}.png'
        bpy.ops.render.render(write_still=True)
print('rendered', len(frames) * len(sides), 'images')
