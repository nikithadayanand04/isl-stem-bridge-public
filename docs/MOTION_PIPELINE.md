# Motion pipeline (avatar v3)

How ISLRTC sign videos become avatar motion with anatomically possible, smooth fingers and wrists.
The plan, the measurements behind each decision, and the rejected variants are in `MOTION_PIPELINE_PLAN.md`.
Setting up WiLoR is described in `SETUP_EXTRACTION.md`.

Every sign is still **Draft** until an ISL interpreter approves it. The website still loads the old avatar by
default. The new avatar loads only with `?avatar=v3`.

## How to run

All commands run from `isl_avatar/`.

```bash
sh pipeline/bake_v3.sh                    # all 18 registry signs -> avatar/avatar_v3.blend + avatar_v3.glb
sh pipeline/bake_v3.sh leaf computer      # only these signs
ISL_EXTRACTOR=mediapipe sh pipeline/bake_v3.sh   # MediaPipe hands instead of WiLoR (no torch needed)
```

One new video, from extraction to GLB:

```bash
.venv/bin/python pipeline/process_sign.py --video references/leaf.mp4 --sign-id leaf --extractor wilor
.venv/bin/python pipeline/process_sign.py --motion motion/v2/leaf.json --sign-id leaf   # reuse a motion file
```

Options:
- `--extractor mediapipe|wilor`
- `--fingers raw` (`snapped` refuses; see below)
- `--out <copy>.blend`: it refuses `avatar_source.blend` and `avatar.blend`
- `--qc-exception "<reason>"`
- `--min-cutoff` / `--beta` (One Euro filter)
- `--arm-hysteresis`
- `--no-rig`

To review a sign, open `http://localhost:8811/player/?avatar=v3&review=1`. Check it:

```bash
.venv/bin/python tools/visual_loop_check.py <sign> ...                       # 2D handshape/wrist vs the video
/Applications/Blender.app/Contents/MacOS/Blender -b avatar/avatar_v3.blend -P blender/motion_metrics.py -- out.json
/Applications/Blender.app/Contents/MacOS/Blender -b avatar/avatar_v3.blend -P blender/render_frames.py -- <sign> <prefix> 1:200:10
```

The old pipeline still works unchanged: `sh tools/bake_all.sh` writes `avatar.glb`, the website's default.
The new pipeline never writes `avatar_source.blend`, `avatar.blend`, `avatar.glb` or raw motion files.

## What changed

| Step | File | What it does |
| --- | --- | --- |
| Hands | `pipeline/extract_wilor.py` | WiLoR 3D hands (MANO) in place of the MediaPipe hands. Body and face stay MediaPipe. Runs on the CPU in `.venv-wilor`, about 0.5 s per frame. |
| Finger depth | `tools/retarget_math.py` (`ISL_RELATIVE_BEND`) | Each finger joint is judged against the segment before it. Before this, a single absolute "palm-facing" choice bent fingers backwards (the root cause). |
| Finger fit | `ISL_FINGER_FIT=1` | Fits the fingers to the 2D picture as well as the 3D hand. |
| Limits | `pipeline/joint_limits.py`, `blender/limit_signs.py` | Swing-twist clamp about measured hinge axes, with signed limits per joint (see below). The twist is clamped continuously, so a wrist cannot wrap around. |
| Elbow | `tools/retarget_math.py` (`ISL_ELBOW_LIMIT`) | The elbow never folds past 145°. A wrist goal closer to its shoulder than that allows is moved forward, so the hand stays in front of the body. Before, a folded arm seen flat in the picture put the wrist on the shoulder and the elbow spun round (computer). |
| Bake order | `tools/retarget_blender.py` (`ISL_ISOLATE_BAKE`) | Other signs' NLA tracks are muted while a sign is solved. Before, the result depended on which sign was baked first. |
| Smoothing | `pipeline/filters.py`, `blender/smooth_signs.py` | Zero-phase quaternion One Euro filter (1.5 Hz, beta 0.5), then the clamp runs again. |
| Rig | `blender/apply_joint_limits.py` | Re-rolls finger bones so that local Z is the hinge (bone tips move 0.000 mm) and adds LIMIT_ROTATION constraints. These are muted in the GLB, because the keys are already inside the limits. |
| Export | `blender/export_glb.py` | Writes `avatar/avatar_v3.glb`. |
| Website | `player/player.js` | `?avatar=v3` loads `avatar_v3.glb`. The default is unchanged. |
| Handshapes | `pipeline/handshapes.py`, `handshapes/*.json`, `blender/snap_handshapes.py` | 8 Draft templates, a classifier with hysteresis, and snapping weights. **Off by default.** Snapping applies only to signs an interpreter lists in `handshapes/labels.json`, which is empty. |
| Glove | `pipeline/glove.py` | Glove finger bends compared with camera bends: time offset, MAE and correlation. |

Limits in degrees:

| Joint | Flex | Spread | Twist |
| --- | --- | --- | --- |
| Finger MCP | −10 to 95 | ±15 | 0 |
| Finger PIP/DIP | −10 to 95 | 0 | 0 |
| Thumb 1 | −30 to 50 | ±40 | ±25 |
| Thumb 2 | −10 to 60 | ±10 | ±10 |
| Thumb 3 | −15 to 80 | 0 | 0 |
| Wrist | ±70 | −30 to +20 | ±95 |

Switches in `tools/retarget_blender.py` (all off unless set; `bake_v3.sh` sets them):
- `ISL_RELATIVE_BEND`
- `ISL_FINGER_FIT`
- `ISL_SIGNED_LIMITS`
- `ISL_ARM_HYSTERESIS` (measured no benefit, so left off)
- `ISL_HAND_IMAGE_ANCHOR=0` (fingers from the 3D hand only; used with WiLoR)
- `ISL_ELBOW_LIMIT` (elbow flexion at most 145°)
- `ISL_ISOLATE_BAKE` (other signs muted during a bake)
- `ISL_FINGER_LIMIT_FIT` (off: fingers fitted inside the limits instead of clamped; `ISL_FINGER_FIT_PRIOR` sets its continuity weight)

`ISL_WILOR_REUSE=1 sh pipeline/bake_v3.sh` reuses the WiLoR hands already extracted to `pipeline/work/motion/`.

## Before / after (measured)

All 18 baked signs: `isl_avatar/reports/motion/before.json` compared with `after_mediapipe.json` and `after.json`.

| Measure | Original | v3, MediaPipe hands | **v3, WiLoR hands** |
| --- | --- | --- | --- |
| Backward finger bends (frames × joints) | 11,488 | 0 | **0** |
| Joint-limit violations | 178,186 | 0 | **0** |
| One-frame turns over 10° | 10,429 | 1,750 | **567** |
| Jitter p99, fingers (°/frame) | 23.5 | 8.3 | **5.5** |
| Jitter p99, wrists (°/frame) | 19.1 | 12.5 | **8.6** |
| Jitter p99, arms (°/frame) | 13.7 | 11.4 | **11.0** |

The WiLoR column includes the elbow limit and the isolated bake (5 Dec 2026). Before those two fixes the
same build gave 615 turns, wrists 9.2, arms 11.6. computer alone: arm 20.5 → 16.7, wrist 20.5 → 13.5.

Handshape error from the 2D visual check against the ISLRTC video, left / right hand. The limit is 0.30;
lower is better. Reports are in `isl_avatar/reports/motion/visual_*`.

| Sign | Original | v3, MediaPipe | **v3, WiLoR** |
| --- | --- | --- | --- |
| computer | 0.31 / 0.34 | 0.52 / 0.72 | **0.82 / 0.67** |
| leaf | 0.29 (pass) | 0.32 | **0.28 (pass)** |
| magnet_sign_2 | 0.29 / 0.30 (pass) | 0.28 / 0.33 | **0.30 / 0.26 (pass)** |
| photosynthesis | 0.52 / 0.21 | 0.60 / 0.28 | **0.58 / 0.23** |

Renders are in `isl_avatar/reports/motion/renders/`:
- `phase1_three_way.png`: original, the rejected clamp-only variant, and v3, for photosynthesis f529, computer f148 and magnet_sign_2 f118.
- `computer_elbow_before_after.png`: computer frames 44–60. Top row: v3 before the elbow limit, with the left arm flipping out sideways. Bottom row: the final v3.
- `magnet_sign_2_before_after.gif`, `computer_before_after.gif` and `leaf_before_after.gif`: the original next to v3, every second frame.

## What still looks wrong

- **computer:** the 2D handshape error got worse: 0.31/0.34 originally, 0.82/0.67 now. The cause is the
  finger clamp (unclamped 0.42/0.42). Two options are measured in `MOTION_PIPELINE_PLAN.md` section 9 and
  waiting for a decision:
  - the finger fit (`ISL_FINGER_LIMIT_FIT=1`): computer 0.63/0.60, less jitter, but leaf 0.284 -> 0.307 (fail)
  - the brief's MCP extension limit of -10 deg, which cuts open hands that bend the knuckles back This is mostly the
  left hand. The original's backward-bent claw happened to match the blurred video from the front. The source
  video is motion-blurred, so a better recording (or the glove) is the real fix.
- **computer's wrist flip** (−79° to +92° in about 8 frames) is in the tracker data. Smoothing spreads it out
  but does not remove it.
- **photosynthesis** left hand: 0.52 originally, 0.58 now. It still fails, as it did before. Its source clip
  also needs a QC exception, because a hand is lost for more than 3 frames.
- Arm jitter barely changed (13.7 → 11.6 °/frame p99).
- **Handshape snapping** cannot be used until an ISL interpreter labels the handshapes of each sign.
- **The glove comparison** has been tested only on synthetic data, not yet on a real paired recording.
- **Every sign is Draft.** An interpreter must approve the v3 motion before it becomes the website default.
