"""One sign from video to the website avatar, with the motion-pipeline fixes. Runs the existing tools in order.

    .venv/bin/python pipeline/process_sign.py --video references/leaf.mp4 --sign-id leaf \\
        [--extractor mediapipe] [--fingers raw] [--out avatar/avatar_v3.blend] [--motion motion/v2/leaf.json]

1. extract    tools/extract_landmarks.py (MediaPipe 0.10.14 holistic + hand model + face) -> pipeline/work/motion/
              (skipped with --motion: use an existing motion file; raw motion files are never changed)
2. QC         tools/motion_qc.py: a hand lost for more than 3 frames fails the recording (no exception here
              unless --qc-exception gives the documented reason)
3. bake       tools/retarget_blender.py onto a COPY (--out, never avatar_source.blend), with
              ISL_RELATIVE_BEND, ISL_FINGER_FIT, ISL_SIGNED_LIMITS, ISL_ELBOW_LIMIT (unless --no-elbow-limit), ISL_ISOLATE_BAKE
              (ISL_FINGER_LIMIT_FIT with --finger-limit-fit)
              (and ISL_ARM_HYSTERESIS if --arm-hysteresis)
4. limits     blender/limit_signs.py (signed swing-twist clamp) for this sign
5. smooth     blender/smooth_signs.py (zero-phase quaternion One Euro, then clamp again) for this sign
6. rig        blender/apply_joint_limits.py (re-roll + LIMIT_ROTATION constraints; idempotent)
7. export     blender/export_glb.py -> <out>.glb (constraints muted, keys already within limits)
8. report     blender/motion_metrics.py -> reports/motion/<sign_id>_metrics.json

--extractor wilor: after step 1, pipeline/extract_wilor.py (run with isl_avatar/.venv-wilor) replaces the hands
with WiLoR 3D hands, and the bake takes the fingers from the 3D hand (ISL_HAND_IMAGE_ANCHOR=0, so the picture
does not override WiLoR's hand-shape prior). Needs a --video (WiLoR reads the frames).
--fingers snapped stops with a message: snapping is only for signs an interpreter has labelled (none yet).
Every sign stays Draft until an ISL interpreter approves it.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
PROTECTED = {'avatar_source.blend', 'avatar.blend'}


def run(cmd, env=None, show=None):
    print('$', ' '.join(str(c) for c in cmd))
    res = subprocess.run([str(c) for c in cmd], cwd=ROOT, env={**os.environ, **(env or {})},
                         capture_output=True, text=True)
    lines = (res.stdout + res.stderr).splitlines()
    for line in lines:
        if show is None or any(s in line for s in show):
            print('   ', line)
    if res.returncode != 0:
        print('\n'.join(lines[-20:]))
        raise SystemExit(f'step failed (exit {res.returncode})')
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--video', help='source video (an authorised ISLRTC recording or an interpreter recording)')
    ap.add_argument('--sign-id', help='sign_id from registry/signs.csv (default: the video file name)')
    ap.add_argument('--motion', help='existing motion JSON: skip extraction')
    ap.add_argument('--extractor', choices=('mediapipe', 'wilor'), default='mediapipe')
    ap.add_argument('--fingers', choices=('raw', 'snapped'), default='raw')
    ap.add_argument('--out', default='avatar/avatar_v3.blend', help='the copy of the avatar to bake onto')
    ap.add_argument('--qc-exception', metavar='REASON')
    ap.add_argument('--arm-hysteresis', action='store_true', help='ISL_ARM_HYSTERESIS=1 (see tools/retarget_math.py)')
    ap.add_argument('--no-elbow-limit', action='store_true', help='ISL_ELBOW_LIMIT=0: let the elbow fold past 145 deg')
    ap.add_argument('--finger-limit-fit', action='store_true',
                    help='ISL_FINGER_LIMIT_FIT=1: fit fingers inside the limits instead of clamping (see pipeline/finger_fit.py)')
    ap.add_argument('--min-cutoff', type=float, default=1.5)
    ap.add_argument('--beta', type=float, default=0.5)
    ap.add_argument('--no-rig', action='store_true', help='skip re-roll/constraints/export (batch: run them once at the end)')
    args = ap.parse_args()

    if args.extractor == 'wilor' and not args.video:
        raise SystemExit('--extractor wilor needs --video (WiLoR reads the frames)')
    if args.fingers == 'snapped':
        raise SystemExit('--fingers snapped is only for signs whose handshapes an interpreter has labelled in '
                         'handshapes/labels.json (none yet); see blender/snap_handshapes.py')
    if not args.motion and not args.video:
        raise SystemExit('give --video or --motion')
    sign = args.sign_id or Path(args.motion or args.video).stem
    out = (ROOT / args.out).resolve() if not Path(args.out).is_absolute() else Path(args.out)
    if out.name in PROTECTED:
        raise SystemExit(f'refusing to bake onto {out.name}: use a copy')
    py = ROOT / '.venv' / 'bin' / 'python'

    # 1. extract
    if args.motion:
        motion = (ROOT / args.motion).resolve()
    else:
        work = ROOT / 'pipeline' / 'work' / 'motion'
        work.mkdir(parents=True, exist_ok=True)
        cmd = [py, 'tools/extract_landmarks.py', Path(args.video).resolve(), '--sign-id', sign, '--out-dir', work]
        face = ROOT / 'models' / 'face_landmarker.task'
        if face.exists():
            cmd += ['--face-model', face]
        run(cmd, show=('frames', 'wrote', 'Wrote', 'saved', 'Error'))
        motion = work / f'{sign}.json'

    if args.extractor == 'wilor':
        wpy = ROOT / '.venv-wilor' / 'bin' / 'python'
        if not wpy.exists():
            raise SystemExit('isl_avatar/.venv-wilor not found: see docs/SETUP_EXTRACTION.md')
        wout = ROOT / 'pipeline' / 'work' / 'motion' / f'{sign}_wilor.json'
        wout.parent.mkdir(parents=True, exist_ok=True)
        run([wpy, 'pipeline/extract_wilor.py', '--video', Path(args.video).resolve(), '--motion', motion, '--out', wout],
            show=('hand-frames', 'Error'))
        motion = wout

    # 2. QC (the baker checks again and refuses a failing clip)
    sys.path.insert(0, str(ROOT / 'tools'))
    import motion_qc
    report = motion_qc.qc_report(json.loads(motion.read_text()))
    print(f'QC: {report["result"]}', '; '.join(report.get('problems', [])))
    if report['result'] != 'pass' and not args.qc_exception:
        raise SystemExit('QC failed: re-record or find a better reference (the motion is not patched up)')

    # 3. bake onto the copy
    if not out.exists():
        shutil.copy(ROOT / 'avatar' / 'avatar_source.blend', out)
        print('copied avatar_source.blend ->', out.name)
    env = {'ISL_RELATIVE_BEND': '1', 'ISL_FINGER_FIT': '1', 'ISL_SIGNED_LIMITS': '1',
           'ISL_ARM_HYSTERESIS': '1' if args.arm_hysteresis else '0',
           'ISL_ELBOW_LIMIT': '0' if args.no_elbow_limit else '1', 'ISL_ISOLATE_BAKE': '1',
           'ISL_FINGER_LIMIT_FIT': '1' if args.finger_limit_fit else '0'}
    if args.extractor == 'wilor':
        env['ISL_HAND_IMAGE_ANCHOR'] = '0'
    cmd = [BLENDER, '-b', out, '--python', 'tools/retarget_blender.py', '--', '--motion', motion,
           '--bone-map', 'tools/bone_maps/mixamo.json', '--save']
    if args.qc_exception:
        cmd += ['--qc-exception', args.qc_exception]
    run(cmd, env, show=('Signed joint', 'Finger limit fit', 'Baked', 'hysteresis', 'Error', 'refus'))
    # 4-8
    run([BLENDER, '-b', out, '-P', 'blender/limit_signs.py', '--', out, sign], show=(sign, 'saved', 'Error'))
    run([BLENDER, '-b', out, '-P', 'blender/smooth_signs.py', '--', '--min-cutoff', args.min_cutoff,
         '--beta', args.beta, '--signs', sign], show=('largest', 'saved', 'Error'))
    glb = out.with_suffix('.glb')
    if not args.no_rig:
        run([BLENDER, '-b', out, '-P', 'blender/apply_joint_limits.py'], show=('re-roll', 'constraint', 'saved', 'Error'))
        run([BLENDER, '-b', out, '-P', 'blender/export_glb.py', '--', glb], show=('exported', 'Error'))
    metrics = ROOT / 'reports' / 'motion' / f'{sign}_metrics.json'
    run([BLENDER, '-b', out, '-P', 'blender/motion_metrics.py', '--', metrics], show=('wrote', 'Error'))
    m = json.loads(metrics.read_text())['signs'].get(sign, {})
    print(f'{sign}: backward bends {m.get("backward_bends")}, limit violations {sum(m.get("violations", {}).values())}, '
          f'spikes >10 deg/frame {m.get("spikes")}, jitter {m.get("jitter")}')
    print(f'Done: {glb.name}. Review with ?avatar=v3 and ?review=1; the sign stays Draft until an interpreter approves it.')


if __name__ == '__main__':
    main()
