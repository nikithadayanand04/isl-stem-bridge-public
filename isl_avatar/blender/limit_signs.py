"""Clamp the hand and wrist keys of every baked sign to the signed anatomical limits and save the
result as a NEW file (default avatar/avatar_v3.blend). The source .blend is never written.

    blender -b avatar/avatar_source.blend -P blender/limit_signs.py -- [avatar/avatar_v3.blend]
    blender -b avatar/avatar_v3.blend -P blender/limit_signs.py -- avatar/avatar_v3.blend [sign ...]   # in place (copies only)

Uses pipeline/joint_limits.py (the same code the data pipeline and tests use) with the axes in
pipeline/config/hinge_axes.json. Prints and writes per-sign counts to reports/motion/limit_signs.json.
"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import joint_limits as jl  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[0]).resolve() if args else ROOT / 'avatar' / 'avatar_v3.blend'
src = Path(bpy.data.filepath).resolve()
if out.name in ('avatar_source.blend', 'avatar.blend'):
    raise SystemExit(f'refusing to overwrite {out.name}: write to a new file')

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
axes_file = arm.data.get('isl_hinge_axes')          # set by apply_joint_limits.py after re-rolling
axes = jl.load_axes(ROOT / axes_file if axes_file else jl.CONFIG)
only = set(filter(None, (a for a in args[1:] if not a.startswith('-'))))
report = {'source': src.name, 'output': out.name, 'signs': {}}
for tr in arm.animation_data.nla_tracks:
    if only and tr.name not in only:
        continue
    for strip in tr.strips:
        st = jl.clamp_action(strip.action, axes)
        report['signs'][tr.name] = st
        print(f'{tr.name:24s} keys {st["keys"]:6d} clamped {st["clamped"]:5d} >1deg {st["changed_over_1deg"]:5d} >10deg {st["changed_over_10deg"]:4d} '
              f'(flex {st["flex"]}, spread {st["spread"]}, twist {st["twist"]}) max change {st["max_change_deg"]} deg')
arm.data['isl_limits'] = 'signed v1 (pipeline/joint_limits.py)'
if out == src:
    bpy.ops.wm.save_mainfile()
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True)
rep = ROOT / 'reports' / 'motion' / 'limit_signs.json'
rep.parent.mkdir(parents=True, exist_ok=True)
rep.write_text(json.dumps(report, indent=1))
print('saved', out)
