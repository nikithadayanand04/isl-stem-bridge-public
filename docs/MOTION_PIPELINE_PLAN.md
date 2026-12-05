# Motion pipeline plan (Step 0)

Branch `motion-pipeline`, 5 Dec 2026. Everything below was measured on this machine (Apple M4, 16 GB,
Blender 4.5.4) from `isl_avatar/avatar/avatar_source.blend` (18 baked signs, 4,872 frames per bone) and the
project's own reports. Nothing in the repo was changed during Step 0 except this file.

## 1. What exists now

The brief assumes a raw "copy 2D points every frame" pipeline. The current pipeline is further along than that:

| Brief asks for | Already in the repo | Where |
| --- | --- | --- |
| 3D input, not 2D | MediaPipe world (metric 3D) hand and body points; depth-flipped frames detected and interpolated | `tools/extract_landmarks.py`, `retarget_math.depth_flip_frames` |
| Rotations, quaternions, slerp | Every bone is a full 3D rotation, stored as quaternions; neck uses SLERP | `retarget_math.py` |
| Temporal smoothing | Zero-phase Butterworth (6 Hz) per stream on a working copy; replaced a One Euro filter after measurement (10 Nov) | `retarget_config.json: smoothing` |
| Gap filling | Untracked frames left unkeyed; depth flips and image-only frames interpolated | `retarget_blender.py` |
| Joint limits in the data | Each finger bone limited relative to its parent (105/115/90 deg, thumb 70/70/90) | `retarget_math.clamp_hand` |
| IK arms | Two-bone IK to body-relative wrist targets, elbow hint, collarbone shrug | `retarget_math.two_bone_ik`, `arm_ik_targets` |
| Easing | Rest-pose blends with smoothstep; output resampled to 60 fps on a Catmull-Rom curve | config `rest_pose`, `output_fps` |
| DIP = 0.67 x PIP | Exists as `finger_fit`, switched off: measured no better on the visual check (10 better, 12 worse of 22 hands) | config `hands.finger_fit` |
| Export to the website | One NLA track per sign, exported as one GLB; the player plays clips by sign id | `retarget_blender.py --export`, `player/player.js` |
| Glove | ESP32, 5 sensors per hand, Wi-Fi UDP to CSV | `glove_capture/` |

Rig (inspected headless): armature object `InterpreterRig`, 52 bones, Mixamo names `mixamorig:{Left,Right}Hand{Thumb,Index,Middle,Ring,Pinky}{1,2,3}`,
`mixamorig:{Left,Right}{Arm,ForeArm,Hand}`. No bone constraints exist. Full map: `isl_avatar/tools/bone_maps/mixamo.json`.

## 2. What is actually wrong (measured)

**a. Fingers bend backwards: the limits have no direction.** `clamp_hand` limits only the *size* of each joint's
rotation, so a finger bent 60 deg backwards passes a 115 deg limit. The rig check has the same blind spot (its
joint measure is unsigned). Counting frames where a finger's middle or end joint bends more than 10 deg the wrong way:

| Sign | Backward-bend joint-frames | Sign | Backward-bend joint-frames |
| --- | --- | --- | --- |
| photosynthesis | 3,046 | soil | 429 |
| photosynthesis_process | 3,023 | make | 424 |
| computer | 484 | magnet | 331 |
| magnet_sign_2 | 326 | grow_plants | 237 |
| breathe | 210 | energy | 205 |
| water | 203 | electricity | 182 |
| carbon_dioxide_sign_2 | 82 | sun | 82 |
| food | 54 | oxygen_sign_2 | 39 |
| leaf | 22 | sugar | 13 |

Worst cases reach -50 to -88 deg at the PIP.

**b. The finger hinge is not a clean local axis.** The principal rotation axis of each finger bone over all
frames is tilted from the bone's local Z toward X: right index PIP (-0.70, 0.00, 0.71), left index PIP
(-0.66, -0.06, -0.75), pinky PIPs (-0.18..-0.30, 0, 0.96..0.98). A Blender LIMIT_ROTATION on local Z alone
would block real bending and let wrong bending through. **Flex direction was verified by render**: +60 deg
about the measured hinge closes both hands into fists; -40 deg folds the fingers backwards (the reported bug).
Left and right hands are mirrored (opposite sign on the shared axis). The thumb's hinge is not resolved by this
method (+60 deg does not close it); it needs its own definition from the rig geometry.

**c. The retargeting adds jitter.** The project's smoothness report (`reports/smoothness/SUMMARY.md`) shows
the avatar has more speed spikes than the tracked source in 18 of 20 hands (e.g. photosynthesis right 507 -> 704).
Mean frame-to-frame rotation at 60 fps, current bake:

| Sign | Arm mean / p99 (deg/frame) | Wrist | Fingers |
| --- | --- | --- | --- |
| computer | 3.25 / 27.9 | 4.66 / 37.4 | 5.10 / 43.2 |
| magnet_sign_2 | 1.36 / 5.7 | 1.82 / 9.2 | 4.78 / 44.7 |
| photosynthesis | 1.33 / 9.2 | 2.99 / 18.6 | 3.66 / 32.9 |
| leaf | 1.00 / 12.2 | 2.12 / 15.1 | 1.45 / 14.7 |
| food | 1.21 / 18.3 | 0.72 / 8.1 | 0.51 / 7.5 |

A p99 of 30-45 deg in one 1/60 s frame is a flip, not motion. Likely causes, to confirm in Phase 2: the
magnitude clamp jumping between two solutions, quaternion hemisphere flips before resampling, Catmull-Rom
overshoot after a clamped frame, and per-frame corrections (thumb collision, contact) that are not smoothed.

**d. Handshapes are often wrong because the source is blurred.** Already measured (AUDIT_REPORT.md): ISLRTC hands
are motion-blurred in 59-98% of frames; 11 of 17 signs fail the 2D visual check on handshape. No filter fixes
missing information; a hand model with priors (Phase 3), the glove (Phase 6) or interpreter recordings can.

## 3. What will change

Order is by measured impact. Each phase is run on real signs (magnet_sign_2, computer, photosynthesis, plus
leaf as a control) and reported with: backward-bend frames, frame-to-frame jitter (mean, p99), spike count,
and the existing visual loop check (avatar vs video, 2D). The last one is the honest quality measure; the
limit count reaches 0 by construction once limits are signed.

| Phase | Change | Files (new unless marked) |
| --- | --- | --- |
| 1 | **Signed** anatomical limits in the data pipeline, swing-twist about each bone's hinge axis: curl -10..95 deg, MCP spread +-15, no twist or side bend at PIP/DIP, thumb own ranges, wrist flexion +-70, deviation -20/+30. Hinge axes stored per bone in a config (measured + geometric, thumb from geometry). Blender script adds LIMIT_ROTATION + DIP coupling on a **copy** of the avatar, with finger bones re-rolled so local Z is the hinge (otherwise local limits are wrong, see 2b). Idempotent. | `blender/apply_joint_limits.py`, `pipeline/joint_limits.py`, `pipeline/config/hinge_axes.json`; rig check made signed (`isl_avatar/tools/rig_validator.py`, modified) |
| 2 | Find and remove the jitter the retargeting adds (2c): hemisphere-continuous quaternions, smoothing **after** limits and corrections (One Euro on quaternions, renormalised, fps-aware; kept switchable against the current Butterworth so they can be compared), confidence-gated gap filling, keyframe reduction. | `pipeline/filters.py`, `pipeline/gaps.py` |
| 3 | `--extractor mediapipe|wilor`. **WiLoR** (via WiLoR-mini, PyTorch on Apple MPS): HaMeR and SMPLer-X need CUDA + detectron2/mmcv, which this Mac does not have; WiLoR-mini installs with pip and runs on MPS, and an MLX port exists. Body stays on MediaPipe (SMPLer-X will not run well in 16 GB without CUDA). MANO -> rig retarget with an explicit bone map and rest-pose offsets. | `pipeline/extract_wilor.py`, `pipeline/config/mano_to_mixamo.json`, `docs/SETUP_EXTRACTION.md` |
| 4 | Handshape library and classifier, **off by default** (`--fingers raw` default; see open question 1). | `handshapes/*.json`, `pipeline/handshapes.py` |
| 5 | Arms: IK already exists. Only add an elbow pole from the tracked elbow and bake check; no rewrite. | small change in `pipeline/` |
| 6 | Glove loader; time-align by `laptop_time`; per-finger MAE camera vs glove + plot. | `pipeline/glove.py` |
| End | `pipeline/process_sign.py` end to end; new GLB **alongside** (`isl_avatar/avatar/avatar_v3.glb`); player loads it only with `?avatar=v3`, default unchanged until reviewed. | `pipeline/process_sign.py`, `isl_avatar/player/player.js` (small, modified), `docs/MOTION_PIPELINE.md` |

Never changed: `avatar_source.blend`, `avatar.glb`, existing motion files, the existing `tools/` pipeline
(stays runnable). No model weights, MANO files, Wi-Fi passwords or glove CSVs are committed. Before/after
renders show the avatar only; anything showing ISLRTC frames stays local (project rule 6).

## 4. Assumptions and limits

- Compute: no NVIDIA GPU here (Apple M4). WiLoR speed on MPS for 60 fps clips is unmeasured until installed.
- MANO model files require registration at mano.is.tue.mpg.de and acceptance of its licence: the user must
  download them. WiLoR weights are CC BY-NC-ND (academic use fine; check before any commercial use).
- New Python packages (torch, WiLoR-mini) go in a separate venv (`isl_avatar/.venv-wilor`): the current venv
  pins numpy<2 for MediaPipe 0.10.14.
- Signed limits will turn some tracked frames into a straight finger where the tracker said "bent backwards".
  That is an anatomical correction, not new signing, but each limited frame is logged and counted as today.

## 5. Decisions (answered 5 Dec 2026)

1. **Handshape snapping:** built, **off by default** (`--fingers raw`); used only on signs whose handshapes an
   interpreter has labelled, and always reported with the visual check.
2. **Layout:** `isl_avatar/pipeline/`, `isl_avatar/blender/`, `isl_avatar/handshapes/`; docs in `docs/`.
3. **Installing:** yes, when needed: torch + WiLoR-mini in `isl_avatar/.venv-wilor`; MANO is downloaded by the user.

## 6. Found during Phase 1

- **Root cause of the backward bends** is in `tools/retarget_math.image_anchored_hand`: the picture cannot tell
  whether a finger segment goes towards or away from the camera, and the code chose the side pointing most
  towards the palm *in absolute terms*. Once the knuckle is bent ~80 deg, that choice bends the next joint
  backwards (magnet_sign_2 frame 118, left ring finger: knuckle +77, middle -84, end -50 deg: a claw from the
  front, impossible in 3D). Fixed as an opt-in switch (`RELATIVE_BEND`): each joint is judged against the
  segment before it. Synthetic tilted claws: backward fingers 16 of 75 -> 0.
- **Clamping alone is not enough.** Cutting those joints to -10 deg makes the fingers anatomically possible
  but straight: the claw is lost (render `isl_avatar/reports/motion/renders/phase1_three_way.png`). Measured on
  the visual loop check, handshape error (limit 0.30): computer 0.31/0.34 -> 0.80/0.73, leaf 0.29 -> 0.36.
  Rejected. The signs are re-baked from their motion files instead.
- **Variants measured** (magnet_sign_2, computer, leaf; handshape error left/right):

  | Variant | computer | leaf | magnet_sign_2 | backward bends |
  | --- | --- | --- | --- | --- |
  | original | 0.31 / 0.34 | 0.29 | 0.29 / 0.30 | 247-550 per sign |
  | A: relative bend only | 0.28 / 0.35 | 0.29 | 0.30 / 0.28 | cut ~60%, not 0 |
  | relative bend + clamp | 0.75 / 0.72 | 0.35 | 0.34 / 0.35 | 0 |
  | B: + finger fit + clamp | 0.44 / 0.61 | 0.29 | 0.28 / 0.32 | 0 |
  | **v3: B + One Euro (1.5 Hz) + continuous twist** | 0.52 / 0.72 | 0.32 | 0.28 / 0.33 | 0 |

  v3 is chosen: the only variants with no impossible joints are the clamped ones, and of those B/v3 keep the
  picture closest. The smoothing costs some picture accuracy on computer (0.61 -> 0.72) for 3-8x less jitter.
- **Twist wrap.** A first continuous-twist clamp carried the raw unwrapped twist forward and trapped computer's
  left wrist at -95 deg for the rest of the clip (handshape 0.44 -> 2.45). Fixed (the clamped twist is carried);
  covered by a test.
- **Arm swing (Phase 5).** computer's left elbow swings across the chest in 4 frames. Not the elbow depth sign
  (stable there) but the in-front-of-torso rule switching as the wrist rises past the shoulders. A fade and a
  depth hysteresis (`ISL_ARM_HYSTERESIS`) cut the worst arm turn 111 -> 85 deg before smoothing, but after
  smoothing the effect is within noise (computer arm p99 21 -> 18 deg/frame) and the picture is unchanged, so it
  stays off. Still wrong: the swing itself (IK hint geometry / face shift), not yet found.
- **Phase 1-2 result, all 18 signs** (`isl_avatar/reports/motion/before.json` vs `after_mediapipe.json`): backward bends
  11,488 -> 0; limit violations 178,186 -> 0; one-frame turns over 10 deg 10,429 -> 1,750; mean jitter p99
  (deg/frame) fingers 23.5 -> 8.3, wrists 19.1 -> 12.5, arms 13.7 -> 11.4.
- Blender's LIMIT_ROTATION uses Euler angles and differs from the swing-twist clamp by up to ~10 deg near
  the edges; the GLB is exported from the clamped keys with the constraints muted (they guard hand edits).

## 7. Phase 3: WiLoR hands (final v3)

- WiLoR-mini (MANO) replaces the MediaPipe hands (`pipeline/extract_wilor.py`). It runs on the CPU, because
  Apple MPS fails inside the ViT. With `ISL_HAND_IMAGE_ANCHOR=0`, the fingers come from the 3D hand only.
  `pipeline/bake_v3.sh` now uses WiLoR by default.
- All 18 signs (`after_mediapipe.json` -> `after.json`):
  - one-frame turns over 10 deg: 1,750 -> 615
  - jitter p99, fingers: 8.3 -> 5.5 deg/frame
  - jitter p99, wrists: 12.5 -> 9.2 deg/frame
  - jitter p99, arms: 11.4 -> 11.6 deg/frame
  - backward bends and violations: still 0
- Handshape error, MediaPipe -> WiLoR:

  | Sign | MediaPipe | WiLoR |
  | --- | --- | --- |
  | leaf | 0.32 | 0.29 (pass) |
  | magnet_sign_2 | 0.28 / 0.33 | 0.31 / 0.27 |
  | photosynthesis | 0.60 / 0.28 | 0.58 / 0.23 |
  | computer | 0.52 / 0.72 | 0.83 / 0.65 (worse) |

- A 3 Hz filter was tried on the MediaPipe v3. Results were mixed, and jitter was about 25% higher, so 1.5 Hz stays.
- Summary for users: `MOTION_PIPELINE.md`.

## 8. Elbow limit and isolated bake (5 Dec 2026)

- **Cause of computer's elbow swing.** In source frames 20-23 the signer folds the left arm, with the wrist
  rising just past the shoulder. The picture shows both segments at full length, so no depth is left for them,
  and the wrist goal landed about 5 cm from the shoulder joint. The direction to it spun as the wrist passed
  the shoulder, and the elbow went from x = 0.08 to -0.04 (chest midline) to 0.33 m in 3 frames.
- **Fix.** `two_bone_ik` had no elbow limit and folded the elbow to 168 deg. With `ISL_ELBOW_LIMIT`, the elbow
  flexes at most 145 deg: a closer wrist goal is moved forward until it is reachable. On computer's left arm,
  before smoothing:
  - largest upper-arm turn in one frame: 162 -> 27 deg
  - largest elbow step: 44 -> 10 cm
  - the right arm is unchanged

  A test covers this: without the limit the elbow jumps 45.7 cm in one step.
- **Bake order.** magnet_sign_2 baked alone, and baked after magnet, differed in 92 keys (up to 0.09). The other
  signs' NLA tracks were live while a sign was solved. With `ISL_ISOLATE_BAKE` they are muted, and the result
  is the same in both orders. The visual check itself is deterministic: re-running it gave identical numbers.
- **All 18 signs** (committed v3 -> elbow limit + isolated bake):
  - one-frame turns over 10 deg: 615 -> 567
  - jitter p99, arms: 11.6 -> 11.0 deg/frame
  - jitter p99, wrists: 9.2 -> 8.6 deg/frame
  - computer: arm 20.5 -> 16.7, wrist 20.5 -> 13.5
  - soil: arm 13.6 -> 9.4
- **Visual check, handshape error:**

  | Sign | Before | After |
  | --- | --- | --- |
  | computer | 0.83 / 0.65 | 0.82 / 0.67 |
  | leaf | 0.29 | 0.28 |
  | magnet_sign_2 | 0.31 / 0.27 | 0.30 / 0.26 (now passes) |
  | photosynthesis | 0.58 / 0.23 | 0.58 / 0.23 |

  Render: `isl_avatar/reports/motion/renders/computer_elbow_before_after.png`.

## 9. computer's handshape (5 Dec 2026)

- **Where the error is.** Frames 13-26 (hands raised, index up) match the video well (0.15-0.3). Frames 32-62 are
  bad: the signer holds open hands with the fingers up and the palms out, while the avatar's palms face down.
  A best 2D rotation explains only a small part (0.82 -> 0.73), so this is 3D, not in-plane.
- **Ruled out:**
  - the wrist twist limit: measured against the elbow hinge, the forearm sits at about +65-73 deg pronation
    in the original, in raw WiLoR and in v3 alike; WiLoR's raw twist reaches only 101 deg
  - WiLoR handedness: its 3D x/y matches its own 2D at 0.02; mirrored would be 1.49
  - WiLoR depth sign: WiLoR and MediaPipe agree on which way the palm faces in 56 of 58 confident frames
  - retargeting of the palm: the avatar's palm is within 2-6 deg of WiLoR's
- **The cause is the joint-limit clamp on the fingers.** On the same WiLoR bake of computer, handshape error
  (left / right):

  | Clamp | Left | Right |
  | --- | --- | --- |
  | none | 0.42 | 0.42 |
  | brief limits | 0.80 | 0.61 |
  | MCP extension allowed to -45 deg (experiment only, not adopted) | 0.61 | 0.49 |
  | flex limits only, twist and side bend free (experiment only) | 0.67 | 0.56 |

  So two parts of the clamp cost picture accuracy:
  - **MCP extension.** The limit is -10 deg (from the brief). The open hands bend the knuckles back by
    12-28 deg. Normal active MCP extension is about 20-30 deg, and passive up to about 45 deg. This limit is
    the user's decision and was not changed.
  - **PIP/DIP twist and side bend.** These are zeroed. That is anatomically right: the unlimited pose is
    impossible.
- **Finger fit (`pipeline/finger_fit.py`, `ISL_FINGER_LIMIT_FIT`).** Instead of clamping joint by joint, each
  finger is fitted inside the limits: a bounded least-squares fit to the joint positions of the unlimited pose,
  started from the clamp, never worse than the clamp. A continuity term (`ISL_FINGER_FIT_PRIOR`, 3e-7) keeps it
  from switching between equal solutions frame to frame.
  - computer, before smoothing: clamp 0.80/0.61 -> fit 0.59/0.53.
  - Without the continuity term, finger jitter over 18 signs rose (p99 5.47 -> 6.53, turns 567 -> 794). With
    it (all 18 signs, `isl_avatar/reports/motion/after_fingerfit.json`):
    - finger jitter p99: 5.47 -> 5.24 deg/frame
    - one-frame turns over 10 deg: 567 -> 505
    - violations and backward bends: still 0
  - Visual check (`isl_avatar/reports/motion/visual_v3_fingerfit`):

    | Sign | v3 | With fit |
    | --- | --- | --- |
    | computer | 0.82 / 0.67 | 0.63 / 0.60 |
    | photosynthesis | 0.58 / 0.23 | 0.57 / 0.22 |
    | magnet_sign_2 | 0.30 / 0.26 | 0.28 / 0.28 (pass) |
    | **leaf** | **0.284 (pass)** | **0.307 (fail, limit 0.30)** |

  - Because leaf would go from pass to fail, the fit is **off by default** and avatar_v3 is unchanged until the
    user decides.
