"""Handshape classifier on the baked signs (report), and snapping for interpreter-labelled signs only.

    blender -b avatar/avatar_v3.blend -P blender/snap_handshapes.py -- --report reports/motion/handshapes.json
    blender -b avatar/avatar_v3.blend -P blender/snap_handshapes.py -- --apply [--library <folder>] [--strength 0.7]

--report (read-only): per sign and hand, which template (handshapes/*.json) the classifier picks over time,
with confidence and distance. Nothing is changed.
--apply: for each sign listed in <library>/labels.json (filled by an ISL interpreter; empty today), the finger
keys are blended towards the classified template (only among the shapes the interpreter listed for that sign)
with pipeline/handshapes.snap_weights, keeping each MCP's side spread; then clamped to the joint limits.
Signs not in labels.json are never snapped. Refuses avatar_source.blend / avatar.blend; saves in place.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import handshapes as hs  # noqa: E402
import joint_limits as jl  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--report')
ap.add_argument('--apply', action='store_true')
ap.add_argument('--library', default=str(hs.LIBRARY))
ap.add_argument('--strength', type=float, default=0.7)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
axes_file = arm.data.get('isl_hinge_axes')
axes = jl.load_axes(ROOT / axes_file if axes_file else jl.CONFIG)
library = hs.load_library(args.library)
labels = hs.load_labels(args.library)
P = 'mixamorig:'


def bones(side):
    return [f'{P}{side}Hand{f}{j}' for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)]


def curves(act, bone):
    fcs = [act.fcurves.find(f'pose.bones["{bone}"].rotation_quaternion', index=i) for i in range(4)]
    return fcs if all(fcs) else None


def features(act, side):
    cs = [curves(act, b) for b in bones(side)]
    if not all(cs):
        return None, cs
    n = min(len(c[0].keyframe_points) for c in cs)
    seq = []
    for k in range(n):
        f = []
        for b, c in zip(bones(side), cs):
            q = tuple(fc.keyframe_points[k].co[1] for fc in c)
            f.append(jl.decompose(q, *jl.axes_for(axes[b]))[0])
        seq.append(f)
    return seq, cs


if args.apply and Path(bpy.data.filepath).name in ('avatar_source.blend', 'avatar.blend'):
    raise SystemExit('refusing to change the source avatar')
report = {'library': sorted(library), 'labelled_signs': sorted(labels), 'signs': {}}
changed = 0
for tr in arm.animation_data.nla_tracks:
    if not tr.strips or tr.name == 'idle':
        continue
    act = tr.strips[0].action
    report['signs'][tr.name] = {}
    for side in ('Left', 'Right'):
        seq, cs = features(act, side)
        if seq is None:
            continue
        allowed = set(labels.get(tr.name, {}).get(side.lower(), [])) if tr.name in labels else None
        lab = hs.classify_sequence(seq, library, allowed=allowed)
        runs = []
        for shape, conf, d in lab:
            if runs and runs[-1]['shape'] == shape:
                runs[-1]['frames'] += 1
                runs[-1]['conf'].append(conf)
                runs[-1]['dist'].append(d)
            else:
                runs.append({'shape': shape, 'frames': 1, 'conf': [conf], 'dist': [d]})
        report['signs'][tr.name][side.lower()] = [
            {'shape': r['shape'], 'frames': r['frames'], 'confidence': round(sum(r['conf']) / len(r['conf']), 2),
             'distance_deg': round(sum(r['dist']) / len(r['dist']), 1)} for r in runs]
        if not (args.apply and tr.name in labels):
            continue
        weights = hs.snap_weights(lab, args.strength)
        for j, (b, c) in enumerate(zip(bones(side), cs)):
            h, s = jl.axes_for(axes[b])
            for k, (w, (shape, _, _)) in enumerate(zip(weights, lab)):
                if shape is None or w <= 0:
                    continue
                q = Quaternion([fc.keyframe_points[k].co[1] for fc in c])
                _, spread, _ = jl.decompose(tuple(q), h, s)
                target = Quaternion(jl.compose(library[shape][j], spread if j % 3 == 0 else 0.0, 0.0, h, s))
                if q.dot(target) < 0:
                    target.negate()
                new = q.slerp(target, w)
                for fc, v in zip(c, new):
                    fc.keyframe_points[k].co[1] = v
                changed += 1
            for fc in c:
                fc.update()
        jl.clamp_action(act, {b: axes[b] for b in bones(side)})

if args.report:
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=1))
    print('wrote', args.report)
if args.apply:
    print(f'snapped {changed} finger keys in {len([s for s in labels if s in report["signs"]])} labelled sign(s); '
          f'{len(report["signs"]) - len(labels)} unlabelled sign(s) left as tracked')
    bpy.ops.wm.save_mainfile()
