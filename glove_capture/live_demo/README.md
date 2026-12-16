# Live demo: gloves + webcam -> avatar

**Use v5:** `fusion_server5.py` + `index4.html` (+ `live_retarget.py`, the math, `recordings.py`, topic recordings; tests in `test_*.py`).
The team's v4 (`fusion_server4.py` + `index3.html`) is kept for comparison (`index3.html` unchanged; the server has only the start-up fixes listed below).
Firmware: `../firmware/isl_gloves/isl_gloves.ino` (v3, adaptive range).

```bash
cd glove_capture/live_demo
../../isl_avatar/.venv/bin/python fusion_server5.py              # webcam; the gloves connect when plugged in
../../isl_avatar/.venv/bin/python fusion_server5.py --no-glove   # webcam only
```

Open http://127.0.0.1:8000. Sit 1.5-2 m back so the camera sees you from the hips to the head with your hands,
light on your front; sit straight, look at the camera and press **Set neutral**. Dots under the video show what
the camera sees: only those parts move the avatar; a hidden arm or hand settles into a relaxed pose.
**Mirror** makes the avatar move like a mirror; off (default) it copies you side for side (your right hand = its
right hand), which keeps the dominant hand right for ISL. Options: `--video <file>` (test), `--mirror`,
`--camera 1`, `--avatar v3`, `--port`. Tests: `isl_avatar/.venv/bin/python -m unittest discover glove_capture/live_demo`.

## Gloves, recording a topic, and the avatar explaining it

**Gloves:** start the server without `--no-glove` and leave it running. When the gloves are plugged in (any ESP32
USB-serial port: `cu.usbserial*`, `cu.SLAB_USBtoUART*`, `cu.wchusbserial*`, `cu.usbmodem*`) it connects by itself;
the finger bends come **only** from the gloves; the camera drives everything else (hips, spine, arms, the palm's
turn, head, face). The camera never moves the fingers: unplugged, or while the firmware is learning ranges (8 s, no
finger data), the fingers stay relaxed. `--serial <port>` picks one port.

**Record** (left panel): choose the topic (the lesson's chapters), type the signer's name, tick *qualified ISL
interpreter / Deaf ISL expert* if they are, press Record, sign the whole explanation in one take (start and end with
the hands resting at the sides), press Stop. Every tracked frame is saved: glove fingers, body, arms, hands and face.
On Stop the take gets the project's quality check (`isl_avatar/tools/motion_qc.py`, same limits): a hand lost for
more than 3 frames in a row while signing, fewer than 24 frames/s, body tracked in under 95% of frames or face in
under 90% fails, and so does missing glove finger data: no gloves at all, or more than 3 frames in a row without
glove data (the same limit as a lost hand, counted over the whole take). A failed take must be recorded again.
Mirror is off while recording.

**Explain a topic** (right panel): lists the topics that have a take by a qualified signer which passed the check
and wasn't rejected; "Explain this topic" plays it on the avatar (an approved take first, otherwise the newest),
labelled **Draft** until an ISL interpreter approves it. Live tracking resumes when it ends.

**Review** (`?review=1`): lists every take (practice and failed ones too) with Approve / Reject for the interpreter.

Storage (git-ignored, on this laptop only): `sessions/<topic>/<date-time>/motion.jsonl` + `meta.json`, written once
and never changed; review decisions in `sessions/reviews.json`. Never commit or share them: they are recordings of people.

Project rules this follows: a take is one whole explanation by a qualified signer, never stitched together from
separate signs; takes by anyone else are practice and never shown in the explain list; every take is Draft until
an interpreter approves it; a take that fails the check is re-recorded, never patched.

Speed (needed for the 24 frames/s limit): the camera is read on its own thread and the face model runs alongside
the body model, so a frame takes 36.5 ms instead of 47 ms (`ISL_PROFILE=1` prints the stage times). Measured: test
video 24.4 tracked frames/s (was 19.7). The webcam must also be asked for 30 frames/s: without that it gave 15-25
(16.6 during the first real take, which failed the check); with it, 30.0 camera and 30.0 tracked. Dim light can
still slow a webcam down, so light the signer well; the check reports the rate of every take.

Tested 11 Dec 2026 with a fake glove on a pseudo-serial port and an ISLRTC video as the camera: the glove connected,
a 15 s take of "The leaf" saved at 24.1 frames/s and passed the check, and played back on the avatar (it kept
signing after the server was stopped, so it came from the recording) with the Draft label. That test take was
deleted. **Not yet tested with the real gloves.**

## Second round of fixes (11 Dec 2026, measured before and after)

| Problem | Cause found | Fix | Before | After |
| --- | --- | --- | --- | --- |
| Movements not smooth | the avatar changed only when a tracked frame arrived (~30/s) and stood still in between | each new pose is reached smoothly over one frame interval, drawn at the screen's 60/s (adds ~33 ms) | avatar still in 70% of screen frames while the arm moved | 1% |
| Arms wrong at times | v5's wrist placement (two-bone IK) flipped the elbow | removed; arms follow the camera's arm directions | forearm error median/p90: left 5°/102°, right 25°/39° | left 3°/10°, right 4°/9° |
| Slow on fast moves | the body filter (min_cutoff 1.2, beta 0.4) smoothed fast moves too | filter (1.0, 5.0), chosen on 34 ISLRTC videos, 14,546 frames | 10.9° behind on fast moves, still 8.8°/s | 3.3° behind, still 7.7°/s |
| Shirt vanishes when the arms go up | body skin poked through the T-shirt at the shoulders | `avatar_mask.py` finds the 2,950 body triangles under the shirt (rest pose, 5 cm) and the page doesn't draw them; the .glb is unchanged | skin patches through the shirt (arms overhead / out) | shirt intact |
| Fingers from the camera | fallback when the gloves were missing | fingers only from the gloves (above) | | |
| Face expressions | read-back test: your expressions from a take put on the avatar, rendered, read back by the same face model | outer brow raise and lower-lip shrug get 2x (they read half as strong); other gains made smiles/pucker worse and were dropped | error on 32 held-out frames: all shapes 0.041, brows 0.076 | 0.036, brows 0.041 |

Face limits, measured: with a neutral face the avatar's eyes already read as slightly squinted (0.38), which no
gain can lower; cheek puff, cheek squint and nose sneer are in the avatar but the face model can't see them on it,
so they couldn't be calibrated. Blink readings changed slightly with any gain (0.069 to 0.088) although the eyelids
got the same values: the face model reads the whole face together. The tongue sits a little high when the mouth
is wide open (the avatar model's own shape).

## v5: what was wrong in v4 and what was measured (11 Dec 2026)

Measured on ISLRTC dictionary videos played as the camera (`--video`), before and after:

| Problem in v4 | Measured | v5 |
| --- | --- | --- |
| Arms driven even where the camera can't see them (MediaPipe guesses) | elbow or wrist visibility < 0.5 in 22-34% of frames | only joints with visibility >= 0.5 drive the avatar; others relax |
| Hands on the wrong side | Holistic labels match the wrists (0 of 164 wrong); the v4 server swapped them | no swap |
| Arm depth invented (z x 0.12 + fixed lean); normalized coords used as if square | | image direction in pixels + 3D depth from MediaPipe world landmarks; elbow placed by its bend plane |
| Fixed lerp smoothing | | One Euro filter (smooth when still, quick when moving) |
| One bend value per finger, hand turned by a guess | | palm turn from the hand landmarks, each finger joint bent by its own angle, half the wrist twist in the forearm |
| Face from distances with hand-picked factors (blink, smile, brows, jaw) | | Google face model on a head crop: all 52 face shapes the avatar has (blinks, brows, eyes, cheeks, mouth, jaw); face found in 2279 of 2678 frames with the crop against 925 without |
| Spine from shoulder tilt only, no hips | | hips turn, spine bend and lean from shoulder and hip lines (when the hips are visible) |

Avatar on screen vs the video's 2D arms (angle between the avatar's upper arm/forearm and the signer's, only
where the camera sees the joints), and the wrist position relative to the shoulders (in shoulder widths):

| Video | v4 angle median / p90 / over 20 deg | v5 angle median / p90 / over 20 deg | v5 wrist position p90 |
| --- | --- | --- | --- |
| dict_Computer | 2.1 / 22.7 / 13.2% | 1.8 / 7.6 / 3.8% (before wrist placement) | |
| dict_Food | 2.6 / 15.2 / 2.8% | 2.7 / 6.0 / 1.4% before wrist placement; 3.9 / 8.9 / 1.5% after | 0.31 -> 0.10 |

Wrist placement (two-bone IK to where your hand is, relative to your shoulders) puts hands at the face/chest
where the signer's are, at the cost of slightly different elbow angles (the avatar's proportions differ).

**Limits (not fixed, camera limits):** fingers hidden behind the hand or in front of the face are guessed by
MediaPipe (for Food the bunched fingertips at the mouth come out half open): that is what the gloves are for.
Depth (toward/away from the camera) comes from one camera and is the least accurate part; this measurement only
checks the screen directions. Not yet tested with
a live signer in front of the webcam, or with the gloves.

### Firmware (both gloves)

| Finger | Left GPIO | Right GPIO |
| --- | --- | --- |
| Thumb | 25 | 36 (VP) |
| Index | 26 | 34 |
| Middle | 27 | 35 |
| Ring | 14 | 32 |
| Pinky | 13 | 33 |

The left pins are ADC2: they stop working when Wi-Fi or Bluetooth is on, so this firmware uses USB serial only.
Calibrate after power-on: press BOOT (or send `c`) and open and close every finger for 8 s. Serial commands:
`c` calibrate, `r` reset ranges, `p` print ranges, `v` raw view. Glove values: `{"left":[t,i,m,r,p],"right":[...]}`,
0 = open, 1 = bent, 115200 baud, 50 Hz. Close the Arduino Serial Monitor before starting the server.

---

# v4 (the team's version, kept for comparison)

## Run

```bash
isl_avatar/.venv/bin/pip install -r glove_capture/live_demo/requirements.txt   # once
ls /dev/cu.*                                                                   # find the glove's port
cd glove_capture/live_demo
../../isl_avatar/.venv/bin/python fusion_server4.py --serial /dev/cu.usbserial-0001
```

Then open http://127.0.0.1:8000. Options: `--camera 1`, `--no-camera`, `--no-glove`, `--avatar v3`, `--port`,
`--video <file>` (test: play a video file instead of the webcam, looped).

**Without the gloves** (`--no-glove`) the fingers come from the camera: sit 1-1.5 m back so the camera sees
you from head to waist, with your hands in view and good light on your front. Hands that are out of view keep
their last shape. If you restart the server, reload the page.
Close the Arduino Serial Monitor first (only one program can hold the port).

## Firmware (both gloves, as in v4)

| Finger | Left GPIO | Right GPIO |
| --- | --- | --- |
| Thumb | 25 | 36 (VP) |
| Index | 26 | 34 |
| Middle | 27 | 35 |
| Ring | 14 | 32 |
| Pinky | 13 | 33 |

The left pins are ADC2: they stop working when Wi-Fi or Bluetooth is on, so this firmware uses USB serial only.
Calibrate after power-on: press BOOT (or send `c`) and open and close every finger for 8 s. Serial commands:
`c` calibrate, `r` reset ranges, `p` print ranges, `v` raw view.

## Changes from the copy in test2.zip

- macOS asks for camera access only from the main thread, so the server opens the camera once at startup
  (before, it opened it from a background thread: no prompt, a black video pane and no error). If the
  camera still can't open, it prints how to allow access.
- `--video <file>` for testing without a person in front of the camera.


`index3.html` is unchanged. In `fusion_server4.py` the tracking and glove code is unchanged; added:
command-line options (port, camera, glove/camera off, avatar); the avatar is served from the repo;
the server no longer serves every file in its folder (it used to serve its own code). The firmware
header now names fusion_server4.py instead of fusion_server3.py.

## Tested (11 Dec 2026, without the gloves)

Against a fake glove on a pseudo-serial port, `--no-camera`: the page loads the avatar (52 bones,
19 sign buttons), shows "ESP32: Connected" and the WebSocket carries the glove values as they change.
Webcam: the camera opens and tracks the face and shoulders (one frame checked). Camera finger bends, with
`--video` on the ISLRTC Computer video: the avatar raised its arms and bent its fingers. Pointing index fingers
gave index 0.00 and middle/ring/pinky 0.84-1.00, matching the video. Hands were found in about half the frames
(MediaPipe's separate hand tracker found no more: within 3 points on 4 videos).
**Not yet tested:** the real gloves, and a live signer in front of the webcam.
`uvicorn` needs the `websockets` package for `/ws` (without it the page stays "Disconnected").

Nothing is recorded: camera frames and glove values stay in memory.
