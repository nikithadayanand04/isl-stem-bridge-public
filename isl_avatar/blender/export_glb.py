"""Export the website GLB from a COPY of the avatar (default avatar/avatar_v3.blend -> avatar/avatar_v3.glb).

    blender -b avatar/avatar_v3.blend -P blender/export_glb.py -- [avatar/avatar_v3.glb]

Same glTF settings as tools/retarget_blender.py --export (one animation per NLA track). The 'ISL ...'
constraints from apply_joint_limits.py are muted for the export: the keys already satisfy the exact
swing-twist limits, and Blender's Euler limits differ from them by up to ~10 deg near the edges.
Refuses to write avatar/avatar.glb (the current website avatar). The .blend is not saved.
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[0]).resolve() if args else ROOT / 'avatar' / 'avatar_v3.glb'
if out.name == 'avatar.glb':
    raise SystemExit('refusing to overwrite avatar.glb (the current website avatar)')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
muted = 0
for pb in arm.pose.bones:
    for con in pb.constraints:
        if con.name.startswith('ISL ') and not con.mute:
            con.mute = True
            muted += 1
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_morph=True, export_skins=True)
print(f'exported {out} ({muted} constraints muted for export)')
