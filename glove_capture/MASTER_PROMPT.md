# MASTER PROMPT: ISL STEM Bridge, Phase 3: sensor gloves + camera motion capture

Paste everything below the line into a new Claude Code session opened in `~/Desktop/ISL-STEM-Bridge`
(the project's `CLAUDE.md` gives the same rules automatically).

---

## Your task

Build, step by step, in **`~/Desktop/ISL-STEM-Bridge/glove_capture/`** a motion
capture system for **Indian Sign Language (ISL)** that combines:

1. **Flex-sensor gloves** (ESP32 + flex sensors) for accurate finger bending, and
2. **A camera with OpenCV + MediaPipe** for the arms, shoulders, body, head and face,

and turns each recording into motion that drives the existing 3D signing avatar. The system must
also store clean, labelled data for later ISL sign analysis and recognition.

Work in the new folder only. **Treat `~/Desktop/ISL-STEM-Bridge/isl_avatar/` as read-only reference**: read its code
and documents, reuse its file formats, but do not change it unless I ask. Start by reading this whole
prompt, then `../isl_avatar/README.md`, `isl_avatar/ARCHITECTURE.md`, `isl_avatar/MOTION_VALIDATION.md`
and `isl_avatar/AUDIT_REPORT.md`. Then propose a short plan and wait for my go-ahead before building.

## 1. Background: what already exists (Phase 2, `../isl_avatar`)

An ISL avatar lesson for Deaf students (RV College of Engineering, Experiential Learning).

- **Lesson website** (`isl_avatar/player/`, three.js 0.160): photosynthesis lesson, 12 chapters, 72 steps,
  animated SVG pictures (`scenes.js`), 41 word cards with pictures and meanings in English and Kannada
  (`icons.js`, glossary in `lessons/photosynthesis.json`), tabs Lesson / Signs / Quiz, "Watch the picture"
  then "Watch the signs" cues, word label under the avatar, a 7-question picture quiz. Served with
  `python3 tools/serve.py` (no browser caching), opened at http://localhost:8811/player/.
- **Avatar**: realistic woman, fair skin, MPFB human in Blender 4.5.4, Mixamo-style rig with 3 bones per
  finger and 52 ARKit face shape keys. `avatar/avatar_source.blend` (135 MB) and `avatar/avatar.glb`
  (22 MB, 19 clips: 17 ISLRTC signs + photosynthesis process + idle). Bone names: `tools/bone_maps/mixamo.json`
  (`mixamorig:LeftHandIndex1..3` etc.).
- **Pipeline**: ISLRTC dictionary video → `tools/extract_landmarks.py` (MediaPipe 0.10.14 Holistic,
  model_complexity 2, plus a second hand detector and FaceLandmarker) → `motion/v2/<sign>.json` →
  `tools/motion_qc.py` → `tools/retarget_blender.py` (bakes onto the avatar, 60 fps) →
  `tools/animation_validator.py` + `tools/motion_report.py` (3D check) → `tools/visual_loop_check.py`
  (renders the avatar framed like the source, re-tracks it, compares 2D landmarks) → export GLB.
- **Motion JSON format** (per frame): `t`, `pose` (33 image landmarks, x/y/z/visibility), `pose_world`
  (33, metres), `face` (478), `blendshapes`, `head_matrix`, `{left,right}_hand` (21 image landmarks),
  `{left,right}_hand_world` (21, metres), `{side}_hand_source`, `quality`. Top level: `sign_id`, `fps`,
  `width`, `height`, `source_video`, `extractor`, `qc`. **The new system should write this same format**
  (plus extra glove fields) so the existing retargeting and checks can be reused.
- **GitHub**: `github.com/nikithadayanand04/isl-stem-bridge-public` (private). Python venv:
  `isl_avatar/.venv` (mediapipe 0.10.14, opencv, numpy<2). Blender: `/Applications/Blender.app/Contents/MacOS/Blender`.

### Why Phase 3: the measured problem gloves solve

- In the ISLRTC videos the signers' hands are **motion-blurred in 59–98 % of frames**. The camera tracker
  guesses fingertips, especially in a fist (fingertips hidden). The avatar's handshapes are therefore not
  neat: the visual check fails on handshape for 11 of 17 signs (fingertip layout error 0.31–0.91 hand
  lengths, limit 0.30). Example: in "water" the signer makes a tight fist; the avatar's fingers bend only
  halfway. An anatomical finger-fitting model did not help (22 hands: 10 better, 12 worse), because the
  full fold is simply not in the video data.
- MediaPipe's 3D hand also flattens finger curl, and sometimes mirrors the hand front-to-back
  ("depth flip"); the hand faces the wrong way in 0–20 % of frames in some signs.
- **Conclusion**: finger bending must be measured directly (gloves); the camera stays responsible for
  arm, wrist position, body, head and face, where it is reliable.

## 2. Project rules (keep all of them)

1. **Never invent ISL signs** and never string single dictionary signs together into fake sentences. An ISL
   sentence or explanation must come from a real signer (qualified ISL interpreter or Deaf ISL expert).
2. **Raw recordings and raw sensor logs are never modified.** All smoothing and correction happens in
   processed copies; every processing step is recorded.
3. **Measure before fixing.** Every change gets before/after numbers. **Never loosen a limit to make
   something pass**; if it fails, say so plainly.
4. **Quality limit**: a hand lost for more than **3 frames** in a row while signing fails the recording.
5. Every sign stays **Draft** until an ISL interpreter approves it.
6. Students never see raw recordings (review mode only).
7. The avatar is a woman with fair skin. No voice-driven lip-sync (the lesson is for Deaf students); the
   face follows the signer's own face and mouth movements.
8. **Privacy and consent**: written consent from every person recorded (signer, student). No ISLRTC videos,
   school photos or recordings of people are published. My email (nikithadayanand04@gmail.com) is never
   sent to any outside service.
9. Kannada text is a draft until a fluent Kannada speaker checks it.
10. Don't claim a test or a measurement that wasn't run. Tests must stay green.

## 3. Hardware: what exists and where it stands

### Parts

- ESP32 DevKit V1 (one now; a second planned), 10 flex sensors, 10 × 47 kΩ resistors (voltage dividers),
  CD74HC4067 16-channel analog multiplexer, breadboard, jumpers. Arduino IDE, port `/dev/cu.usbserial-0001`.

### Breadboard wiring (current, one ESP32 + mux, 10 sensors)

| From | To |
| --- | --- |
| ESP32 3V3 | + rail |
| ESP32 GND | – rail |
| Mux pin 24 (VCC) | + rail |
| Mux pin 12 (GND) | – rail |
| Mux pin 15 (EN/INH, active low) | – rail |
| Mux pins 16–21 (unused channels C15–C10) | – rail |
| Mux pin 1 (SIG/COM) | **GPIO34 only** (nothing else in that row) |
| GPIO16 / 17 / 18 / 19 | mux pin 10 (S0) / 11 (S1) / 14 (S2) / 13 (S3) |
| Each sensor, wire A | + rail |
| Each sensor, wire B | its own row, with one leg of its 47 kΩ resistor (other leg → – rail) and a jumper to its mux channel pin |

Mux channel pins: C0 = pin 9, C1 = 8, C2 = 7, C3 = 6, C4 = 5, C5 = 4, C6 = 3, C7 = 2, C8 = 23, C9 = 22.
Row numbers don't matter; the mux pin decides the channel. Each sensor needs its own row; keep rows 1–12
(chip) clear.

### Status of the tests (be honest about this; nothing below is verified yet)

- Firmware compiles and uploads (upload trouble was fixed by closing the Serial Monitor / holding BOOT).
- **+ rail has 3.3 V**: GPIO34 wired straight to the + rail read 4094. ✓
- A mistake was found and fixed: mux pin 1 had been wired to the + rail (every channel read 4094). Removed.
- **Still failing**: all 10 channels rise and fall together (about 2580–2790, drifting line to line). That
  pattern means the mux output (GPIO34) is still floating: picking up room noise, not the sensors.
- **Next checks, in order**: (1) move GPIO34 directly into Sensor 1's row: a steady ~2600 that drops when bent
  means the sensors are fine and the mux is at fault; (2) mux: pin 15 → –, pin 24 → +, pin 12 → –, chip
  notch at the pin 1/24 end, select wires 16→10, 17→11, 18→14, 19→13, count rows carefully (off-by-one is
  easy). Lay sensors flat and taped, hands off, while testing. Done = each channel steady on its own and
  changing only when that sensor bends; the sketch's connection check prints "10/10 sensors OK".

### The existing ESP32 test sketch (keep and extend it)

Arduino sketch with: channel select over GPIO16–19, 8-sample averaging on GPIO34 with a 100 µs settle and a
discarded first read, exponential smoothing (0.7/0.3), **two-point calibration** (`s` = all straight,
`b` = all bent ~90°) stored in flash with `Preferences` (namespace `flexcal`), a **connection check**
(stuck at 0 → no 3.3 V or jumper not on the mux; stuck at 4095 → resistor not reaching GND; change < 200 →
wrong mux pin or sensor bent the wrong way), and an angle stream `A,ang1,...,ang10` (0–90°, ~50 Hz) for
Blender. Serial commands: `r` raw, `a` angles, `s`, `b`, `c` check, `x` clear, `h` help. 115200 baud,
"No line ending". It is already in `glove_capture/firmware/flex_mux_test/flex_mux_test.ino`: start from it.

### Planned glove design (decided)

- **One flex sensor per finger, both hands**: right hand thumb/index/middle/ring/pinky = C0–C4 (S1–S5),
  left hand = C5–C9 (S6–S10).
- Mount on the **back of each finger** across the knuckle and middle joint; striped ink side away from the
  finger. Cotton glove. Each sensor in a **fabric pocket fixed only at the pin end** (back of the hand) so the
  tip can slide when the finger bends; hot glue / heat-shrink over the pins (where sensors crack).
- Wiring off the breadboard: per glove one shared 3.3 V wire + 5 signal wires, flexible stranded or ribbon
  cable, a 6-pin JST/Dupont connector at the wrist, slack loop at the wrist, velcro along the forearm.
  Resistors on the wrist board, not on the glove.
- **Final electronics: one ESP32 per wrist, no mux.** 5 sensors per hand go straight to ADC1 pins
  (GPIO32, 33, 34, 35, 36, 39). **Use ADC1 only: ADC2 does not work while Wi-Fi is on.** Perfboard on a
  velcro wristband, power bank, data over **Wi-Fi UDP** to the laptop, so no cable limits the arms or shows
  in the camera.
- Calibrate per person at the start of every session (open hand, then fist).

### Known limits of the glove (design around them)

- One sensor per finger gives **one total bend value per finger**, not separate knuckle (MCP) and middle
  joint (PIP) angles, and **no finger spread** (abduction). The thumb's movement is more complex than one
  bend. Plan: distribute the bend across MCP/PIP/DIP with a measured ratio (e.g. DIP ≈ 2/3 PIP), take spread
  and thumb direction from the camera's hand landmarks when they are confident, and say clearly in the
  data which values came from which source.
- Sensors are not linear and drift with temperature and wear: calibrate every session, check the range.

## 4. What to build (suggested order; propose your own plan first)

1. **Firmware** (`firmware/`): (a) the existing mux test sketch, cleaned up; (b) the final per-wrist sketch:
   5 ADC1 channels, calibration in flash, packets over Wi-Fi UDP at 100 Hz with a sequence number and the
   ESP32's microsecond timestamp, hand ID (left/right), battery-friendly; (c) a serial fallback.
2. **Receiver** (`capture/receiver.py`): listens to both gloves, checks packet loss and order, converts to
   finger angles with the session calibration, logs raw packets untouched to `sessions/<id>/glove_raw.jsonl`.
3. **Time sync**: estimate each glove's clock offset to the laptop (e.g. a few ping/echo round trips at the
   start and every minute) and a **sync gesture** (a clap or fist-open-fist seen by both camera and gloves) to
   check alignment. Report the residual offset in ms; target ≤ 20 ms.
4. **Camera capture** (`capture/camera.py`): OpenCV recording (1080p, ≥ 30 fps, fixed exposure to reduce blur),
   plain background, frame timestamps from the same laptop clock; MediaPipe Holistic for pose, hands, face,
   using `isl_avatar/tools/extract_landmarks.py` as the reference.
5. **Fusion** (`fusion/`): per camera frame, the nearest (interpolated) glove reading; finger joint angles from
   the gloves, arms/wrists/body/head/face from the camera; output **`motion/v2`-compatible JSON** plus
   `{side}_glove_angles`, `{side}_glove_raw`, per-value source labels and quality fields. Keep raw and fused
   separate.
6. **Avatar preview**: drive the avatar from a recording (Blender script reusing `isl_avatar/tools/retarget_*`
   with the glove angles feeding the finger bones directly), and later a live preview in three.js.
7. **Checks**, with the same discipline as Phase 2: sensor range and noise per channel, glove-vs-camera
   agreement on frames where the camera sees the fingers clearly, sync residual, the 3-frame rule, and the
   existing visual loop check on the avatar result. Unit tests for every pure function.
8. **Data for sign analysis**: a session format (`sessions/<date>_<signer>/`) with consent record, signer ID
   (no names in the data), sign label, take number, and a simple labelling tool. Recognition models come
   later; first make the data clean and trustworthy.

## 5. Suggested folder layout

```
glove_capture/
  README.md            what it is, how to wire, how to run, status
  HARDWARE.md          parts, wiring tables, glove build steps, photos (no faces)
  firmware/            Arduino sketches (mux test, per-wrist UDP)
  capture/             receiver.py, camera.py, calibrate.py, session.py
  fusion/              sync.py, fuse.py, finger_model.py
  avatar/              blender preview script (reads isl_avatar's avatar, never writes it)
  sessions/            recordings (git-ignored at the project root; never published)
  tests/
  .gitignore           sessions/, .venv/, *.blend1
```

## 6. How I want you to work

- Ask me before buying-list decisions, before anything that sends data off this laptop, and before any
  publishing. Never put passwords or tokens in code; Wi-Fi credentials go in an untracked config file.
- Plain, short explanations; tell me what to plug where in tables; one change at a time on the breadboard,
  with a test that proves it worked.
- When the hardware isn't connected, say so and don't pretend a test ran.
- Keep a `STATUS.md` with what works, what's measured, and what's next.
