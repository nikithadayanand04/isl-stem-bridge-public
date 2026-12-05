"""Motion quality numbers for every sign in a .blend (read-only), for before/after comparisons.

    blender -b avatar/avatar_source.blend -P blender/motion_metrics.py -- reports/motion/before.json
    blender -b avatar/avatar_v3.blend     -P blender/motion_metrics.py -- reports/motion/after.json

Per sign:
- jitter: mean and 99th-percentile rotation between consecutive frames (deg/frame at the clip's
  frame rate), for arms (upper arm + forearm), wrists and the 30 finger bones;
- spikes: bone-frames turning more than 10 deg in one frame (600 deg/s at 60 fps: a flip, not signing);
- limit violations: joint-frames outside pipeline/joint_limits.LIMITS by more than 0.5 deg, split
  into flex / spread / twist, plus backward bends (finger or thumb joint 2-3 flexed below -10 deg).
Axes come from pipeline/config/hinge_axes.json (or the file named in the .blend's custom property
'isl_hinge_axes', set by apply_joint_limits.py after it re-rolls the bones).
"""
import json
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import joint_limits as jl  # noqa: E402

out_path = Path(sys.argv[sys.argv.index('--') + 1])
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
axes_file = arm.data.get('isl_hinge_axes')
axes = jl.load_axes(ROOT / axes_file if axes_file else jl.CONFIG)
P = 'mixamorig:'
GROUPS = {
    'arm': [f'{P}{s}{b}' for s in ('Left', 'Right') for b in ('Arm', 'ForeArm')],
    'wrist': [f'{P}{s}Hand' for s in ('Left', 'Right')],
    'fingers': [f'{P}{s}Hand{f}{j}' for s in ('Left', 'Right')
                for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)],
}


def quats(action, bone):
    fcs = [action.fcurves.find(f'pose.bones["{bone}"].rotation_quaternion', index=i) for i in range(4)]
    if not all(fcs) or not fcs[0].keyframe_points:
        return []
    a = int(round(min(k.co.x for k in fcs[0].keyframe_points)))
    b = int(round(max(k.co.x for k in fcs[0].keyframe_points)))
    return [tuple(fc.evaluate(f) for fc in fcs) for f in range(a, b + 1)]


def pct(vals, p):
    return vals[min(len(vals) - 1, int(p * (len(vals) - 1)))] if vals else 0.0


report = {'file': Path(bpy.data.filepath).name, 'signs': {}}
for tr in arm.animation_data.nla_tracks:
    if not tr.strips or tr.name == 'idle':
        continue
    act = tr.strips[0].action
    sign = {'jitter': {}, 'spikes': 0, 'violations': {'flex': 0, 'spread': 0, 'twist': 0},
            'backward_bends': 0, 'frames': 0}
    for g, bones in GROUPS.items():
        steps_all = []
        for bone in bones:
            qs = quats(act, bone)
            if len(qs) < 2:
                continue
            sign['frames'] = max(sign['frames'], len(qs))
            steps = [jl.q_angle_deg(a, b) for a, b in zip(qs, qs[1:])]
            sign['spikes'] += sum(1 for s in steps if s > 10)
            steps_all += steps
            if bone in axes:
                for q in qs:
                    for part, value in jl.violations(q, axes[bone]):
                        sign['violations'][part] += 1
                        if part == 'flex' and value < -10 and axes[bone]['type'][-1] in '23':
                            sign['backward_bends'] += 1
        steps_all.sort()
        if steps_all:
            sign['jitter'][g] = {'mean': round(sum(steps_all) / len(steps_all), 3),
                                 'p99': round(pct(steps_all, 0.99), 2)}
    report['signs'][tr.name] = sign

out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(report, indent=1))
print('wrote', out_path)
