#!/bin/sh
# Build avatar/avatar_v3.blend and avatar/avatar_v3.glb: every sign baked again from its motion file
# with the motion-pipeline fixes switched on, on a fresh COPY of avatar_source.blend.
# avatar_source.blend, avatar.glb and tools/bake_all.sh are not touched (the old pipeline still runs).
#
#   sh pipeline/bake_v3.sh              # all signs with motion_qc = pass and a motion/v2 file
#   sh pipeline/bake_v3.sh leaf sun     # only these (others keep the copied bake)
#
# Switches (tools/retarget_blender.py reads them; defaults in retarget_config.json stay off):
#   ISL_RELATIVE_BEND=1  each finger joint's depth chosen so it does not bend backwards
#   ISL_SIGNED_LIMITS=1  finished clip clamped to pipeline/joint_limits.py (signed, swing-twist)
#   ISL_EXTRACTOR=wilor  hands from WiLoR 3D (pipeline/extract_wilor.py, .venv-wilor; video from registry
#                        reference_video), fingers taken from the 3D hand (ISL_HAND_IMAGE_ANCHOR=0). Measured
#                        6 Dec 2026 on 4 signs: handshape in the picture better than MediaPipe on 7 of 8 hands
#   ISL_FINGER_FIT=1     each finger fitted to the picture with possible bends (tools/retarget_math.py);
#                        measured 5 Dec 2026: without it the clamp alone worsened the handshape in the
#                        picture (computer 0.31 -> 0.75); with it 0.44, leaf 0.29, magnet_sign_2 0.28/0.32
#   ISL_ELBOW_LIMIT=1    the elbow never folds past 145 deg; a wrist goal closer to its shoulder moves forward
#                        (tools/retarget_math.py). Measured 5 Dec 2026: computer's left elbow swing gone
#   ISL_ISOLATE_BAKE=1   other signs' NLA tracks muted while a sign is solved, so a bake no longer depends on
#                        which sign was baked before it (measured 5 Dec 2026: magnet_sign_2 92 keys differed)
#   ISL_FINGER_LIMIT_FIT=1  each finger fitted inside the limits (closest joint positions, pipeline/finger_fit.py)
#                        instead of clamped joint by joint. OFF until decided: all 18 signs finger jitter p99
#                        5.47 -> 5.24, computer handshape 0.82/0.67 -> 0.63/0.60, but leaf 0.284 (pass) -> 0.307 (fail)
#   ISL_WILOR_REUSE=1    keep pipeline/work/motion/<sign>_wilor.json if it exists (WiLoR takes ~0.5 s a frame)
set -e
cd "$(dirname "$0")/.."
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="${ISL_V3_OUT:-avatar/avatar_v3.blend}"           # another path: for experiments
METRICS="${ISL_METRICS_OUT:-reports/motion/after.json}"
export ISL_RELATIVE_BEND="${ISL_RELATIVE_BEND:-1}" ISL_SIGNED_LIMITS="${ISL_SIGNED_LIMITS:-1}" ISL_FINGER_FIT="${ISL_FINGER_FIT:-1}"
export ISL_ARM_HYSTERESIS="${ISL_ARM_HYSTERESIS:-0}" ISL_ELBOW_LIMIT="${ISL_ELBOW_LIMIT:-1}" ISL_ISOLATE_BAKE="${ISL_ISOLATE_BAKE:-1}" \
       ISL_FINGER_LIMIT_FIT="${ISL_FINGER_LIMIT_FIT:-0}"
EXTRACTOR="${ISL_EXTRACTOR:-wilor}"

if [ "$#" -gt 0 ]; then
  SIGNS="$*"
  [ -f "$OUT" ] || cp avatar/avatar_source.blend "$OUT"
  if "$BLENDER" -b "$OUT" --python-expr "import bpy,sys; a=bpy.data.objects['InterpreterRig']; sys.exit(3 if a.data.get('isl_rolled') else 0)" >/dev/null 2>&1; then :; else
    echo "$OUT has re-rolled bones; run without sign names to rebuild it from the source"; exit 1
  fi
else
  SIGNS=$(python3 -c "
import csv
for r in csv.DictReader(open('registry/signs.csv')):
    if r['motion_qc'] in ('pass', 'pass_exception') and r['motion_file'].startswith('motion/v2/'):
        print(r['sign_id'])")
  cp avatar/avatar_source.blend "$OUT"
fi

for s in $SIGNS; do
  echo "=== $s"
  EXC=$(python3 -c "
import csv, sys
r = next(r for r in csv.DictReader(open('registry/signs.csv')) if r['sign_id'] == sys.argv[1])
print('see registry/signs.csv notes: QC EXCEPTION' if r['motion_qc'] == 'pass_exception' else '')" "$s")
  MOTION="motion/v2/$s.json"
  ANCHOR=""
  if [ "$EXTRACTOR" = wilor ]; then
    VIDEO=$(python3 -c "
import csv, sys
print(next(r for r in csv.DictReader(open('registry/signs.csv')) if r['sign_id'] == sys.argv[1])['reference_video'])" "$s")
    mkdir -p pipeline/work/motion
    if [ "${ISL_WILOR_REUSE:-0}" = 1 ] && [ -f "pipeline/work/motion/${s}_wilor.json" ]; then
      echo "reusing pipeline/work/motion/${s}_wilor.json"
    else
      .venv-wilor/bin/python pipeline/extract_wilor.py --video "$VIDEO" --motion "$MOTION" \
          --out "pipeline/work/motion/${s}_wilor.json" 2>&1 | grep -E "hand-frames|Error|not the same" || true
    fi
    MOTION="pipeline/work/motion/${s}_wilor.json"
    ANCHOR=0
  fi
  set -- --motion "$MOTION" --bone-map tools/bone_maps/mixamo.json --save
  [ -n "$EXC" ] && set -- "$@" --qc-exception "$EXC"
  ISL_HAND_IMAGE_ANCHOR="${ANCHOR:-1}" "$BLENDER" -b "$OUT" --python tools/retarget_blender.py -- "$@" 2>&1 \
      | grep -E "Signed joint|Finger limit fit|Finger joint|Thumb overlap|Baked|Error|refus" || true
done

# idle and anything not re-baked: clamp in place; smooth (One Euro, then clamp again); constraints, GLB, metrics
"$BLENDER" -b "$OUT" -P blender/limit_signs.py -- "$OUT" 2>&1 | grep -E "^idle|saved|Error" || true
"$BLENDER" -b "$OUT" -P blender/smooth_signs.py -- --min-cutoff "${ISL_MIN_CUTOFF:-1.5}" --beta "${ISL_BETA:-0.5}" 2>&1 \
    | grep -E "largest|saved|Error" || true
"$BLENDER" -b "$OUT" -P blender/apply_joint_limits.py 2>&1 | grep -E "re-roll|constraint|saved|Error|warning" || true
"$BLENDER" -b "$OUT" -P blender/export_glb.py -- "${OUT%.blend}.glb" 2>&1 | grep -E "exported|Error"
"$BLENDER" -b "$OUT" -P blender/motion_metrics.py -- "$METRICS" 2>&1 | grep -E "wrote|Error"
