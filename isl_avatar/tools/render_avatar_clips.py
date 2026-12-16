"""Render each baked ISLRTC sign as an avatar-only clip (no source video in the picture). Runs in Blender.

Every clip uses the same camera, lights and framing, so the concepts can be cut together or placed in
the film's ISL window. Frames are RGBA PNGs on a transparent background; tools/make_avatar_videos.py
turns them into MP4 (with background) and ProRes 4444 (with alpha).

    blender -b avatar/avatar_v3.blend --python tools/render_avatar_clips.py -- \
        --out ../film/output/avatar_signs/frames --fps 30 [--signs leaf sun] [--size 1080]

The motion is exactly what tools/retarget_blender.py baked from the ISLRTC recording (frame 1 = start of
the recording, scene at 60 fps). Nothing is retimed, smoothed or edited here.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--out', required=True)
p.add_argument('--fps', type=float, default=30)
p.add_argument('--size', type=int, default=1080)
p.add_argument('--signs', nargs='*')
p.add_argument('--samples', type=int, default=32)
args = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

# Common framing, measured over all 18 baked signs (hand/finger/head bone tails, every 4th frame):
# x -0.42..0.49 m, hands up to z 1.62 m (sun), hands at rest z 0.66. Square from mid-thigh to above the head.
X0, X1, Z0, Z1 = -0.52, 0.56, 0.72, 1.80
DIST = 3.5

rig = bpy.data.objects['InterpreterRig']
tracks = [t.name for t in rig.animation_data.nla_tracks if t.name != 'idle']
signs = args.signs or tracks


def solo(name):
    for obj in bpy.data.objects:
        keys = obj.data.shape_keys if obj.type == 'MESH' and obj.data.shape_keys else None
        for owner in (obj, keys):
            if owner is not None and owner.animation_data:
                owner.animation_data.action = None
                for t in owner.animation_data.nla_tracks:
                    t.mute = t.name != name


scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples = args.samples
scene.render.resolution_x = scene.render.resolution_y = args.size
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in \
    [i.identifier for i in scene.view_settings.bl_rna.properties['look'].enum_items] else 'None'
scene.world = scene.world or bpy.data.worlds.new('clips')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.42, 0.45, 0.47, 1)     # only lights the avatar softly; not visible (transparent film)
bg.inputs[1].default_value = 0.45

for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
    bpy.data.objects.remove(o)
target = Vector(((X0 + X1) / 2, 0, 1.3))
for name, loc, energy, size in (('key', (1.6, -2.8, 2.5), 330, 2.2), ('fill', (-2.0, -2.6, 1.7), 140, 2.5),
                                 ('rim', (0.4, 2.2, 2.4), 220, 1.5)):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.size = energy, size
    obj = bpy.data.objects.new(name, light)
    obj.location = loc
    obj.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(obj)

cam_data = bpy.data.cameras.new('clip_cam')
cam_data.sensor_fit = 'HORIZONTAL'
cam_data.lens = cam_data.sensor_width * DIST / (X1 - X0)
cam = bpy.data.objects.new('clip_cam', cam_data)
cam.location = ((X0 + X1) / 2, -DIST, (Z0 + Z1) / 2)
cam.rotation_euler = (1.5707963, 0, 0)
scene.collection.objects.link(cam)
scene.camera = cam

out = Path(args.out)
fps = scene.render.fps / scene.render.fps_base
meta = {}
for name in signs:
    track = next((t for t in rig.animation_data.nla_tracks if t.name == name), None)
    if track is None:
        print(f'SKIP {name}: no baked clip')
        continue
    solo(name)
    strip = track.strips[0]
    f0, f1 = strip.frame_start, strip.frame_end
    n = int((f1 - f0) * args.fps / fps) + 1
    d = out / name
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        t = f0 + i * fps / args.fps
        scene.frame_set(int(t), subframe=t - int(t))
        scene.render.filepath = str(d / f'frame_{i:04d}.png')
        bpy.ops.render.render(write_still=True)
    meta[name] = {'frames': n, 'fps': args.fps, 'seconds': round(n / args.fps, 2)}
    print(f'RENDERED {name}: {n} frames ({n / args.fps:.1f} s)', flush=True)
(out / 'clips.json').write_text(json.dumps(meta, indent=1))
