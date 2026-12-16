# ISL STEM Bridge: where the project stands (16 Dec 2026)

Indian Sign Language (ISL) science lessons for Deaf students, with a realistic 3D signing avatar.
RV College of Engineering, Experiential Learning. Team: Nikitha (lead), Divya, Abhigna.

## In one minute

- **Done:** a working photosynthesis lesson website with a signing avatar (17 real ISLRTC signs), an improved
  motion pipeline, one sensor glove that works, a live glove demo, a more realistic avatar look (phases 1–3), and a
  **school visit** where a teacher and students at the school for the Deaf tried the gloves.
- **Now:** a **photosynthesis film**: Abhigna makes the realistic picture shots (Google Flow), Divya makes the
  avatar sign clips (Gemini Omni, copying real ISLRTC sign videos), and the two are joined into one film.
- **Still needed from people:** an ISL interpreter to review the signs, and a fluent Kannada speaker.

## 1. What has been done

### 1.1 Lesson website (Phase II)

| Part | Status |
| --- | --- |
| Lesson | 12 chapters, 72 steps in English + Kannada (Kannada is a draft), 41 word cards (13 with signs), sign wall, 7-question picture quiz |
| Teaching pattern | "Watch the picture, then the signs", so Deaf students look at one thing at a time |
| Avatar | A woman with fair skin, 3D, in the browser. No voice lip-sync; the voice option is off by default (for hearing teachers) |
| Signs on the avatar | 17 ISLRTC signs, one word at a time, never joined into sentences |
| Quality check | Avatar compared with each ISLRTC video: **6 pass** (sun, water, leaf, breathe, electricity, magnet 2); the rest differ mainly in handshape, because the ISLRTC videos are motion-blurred |
| Review | Every sign is **Draft** until an ISL interpreter approves it |

### 1.2 Motion pipeline (how signs get onto the avatar)

- New version **v3**: better hand tracking (WiLoR 3D hands), an elbow limit and before/after measurements for
  every sign. Saved in the project (branch `motion-pipeline`), not yet published.
- The website still uses the older version by default; v3 can be viewed with `?avatar=v3`. It becomes the
  default only after an interpreter approves the signs.
- The blurred handshapes in the ISLRTC videos are the main limit, which is why the gloves are needed.

### 1.3 Sensor gloves (Phase 3)

| Part | Status |
| --- | --- |
| Glove | One glove built: 5 flex sensors, ESP32 + multiplexer. Sensors working (4 Dec) |
| Live demo | Software that combines the glove (fingers) with the camera (body and face) and moves the avatar live; can record a whole topic explanation and play it back on the avatar as Draft |
| Tested | With a simulated glove on the laptop; the full live demo still needs testing on the real gloves |
| School visit | The teacher and students at the school for the Deaf used the gloves and made signs (videos kept private) |

### 1.4 More realistic avatar (Blender, phases 1–3 of 7)

| Phase | Done |
| --- | --- |
| 1. Check | Inspected the avatar, backed up the original, wrote down what can and can't be improved |
| 2. Face and hair | Softer, more realistic skin (subsurface), warmer fair-wheatish tone, darker brows, a braid hairstyle |
| 3. Outfit | Green top with a leaf emblem, cream cargo trousers, sneakers |

The original avatar is unchanged. Phases 4–7 (hands, controls, lighting, final renders) are **on hold**.
Known issue: the green top tears under the arm when the arms are raised fully overhead. This new look is not
used in the lesson or the film yet, because it hasn't been checked with the signs.

### 1.5 The first film tests (16 Dec)

| Video | By | Result |
| --- | --- | --- |
| Avatar copying the ISLRTC "photosynthesis" sign | Divya (Gemini Omni) | Right idea; but the head and arms were cut off |
| "Person explains photosynthesis" | Divya (Gemini Omni) | Can't be used: the hand movements were invented by the AI, not real ISL |
| Shot 1: plant in a clay pot, 8 s | Abhigna (Google Flow) | Good: matches the prompt; this is shot 1 of the film |

Problems found: Abhigna's backgrounds changed between scenes and Flow limits clips to about 8 s; Divya's
framing cut off the head and hands.

## 2. What everyone is doing now: the photosynthesis film

### 2.1 The idea

The film explains photosynthesis step by step with realistic pictures, and the avatar shows the key words in
ISL. Layout for each chapter: **the picture shot plays, then its last frame stays on screen while the avatar
signs that chapter's word(s) beside it**. The sign always sits next to the thing it is about, and Deaf
students never have to watch two moving things at once.

### 2.2 Who does what

| Person | Tool | Task | Sent |
| --- | --- | --- | --- |
| **Abhigna** | Google Flow | 12 more picture shots (shots 2–13), 8 s each: plant, sun, soil, water, leaf, chlorophyll, carbon dioxide, making food, oxygen, growing, light/dark experiment, recap | `SEND_TO_ABHIGNA.pdf` + start image `anchor_A_garden.jpg` |
| **Divya** | Gemini Omni | 13 sign clips, one word each, each copying a real ISLRTC video onto the avatar: photosynthesis, sun, energy, soil, water, leaf, carbon dioxide, make, food, sugar, oxygen, breathe, grow | `SEND_TO_DIVYA.pdf` + `avatar_reference.jpg` + 13 ISLRTC videos (sent privately) |
| **Nikitha** | | Send the packs, collect and check the clips, find an interpreter, decide who joins the film | |
| **Claude (assistant)** | | Wrote the prompts and briefs; can check the test clips against the ISLRTC videos and join the final film with a script | |

### 2.3 How the problems are fixed

| Problem | Fix |
| --- | --- |
| Backgrounds change between scenes | Every shot starts from an image: 4 "worlds" (garden, soil, inside the leaf, experiment), each from one anchor image; follow-on shots start from the previous shot's last frame |
| Flow's ~8 s limit | Every picture shot is exactly 8 s; long sign groups sit on the frozen last frame |
| Head and hands cut off | The prompt fixes the framing: head to hips, both hands and elbows always in frame |
| Different-looking avatar | The same avatar image is used for every clip |
| Invented signs | Every clip copies one real ISLRTC video; never signing from text, never sentences; each clip is checked side by side with ISLRTC |

### 2.4 Film structure (about 3 minutes)

| # | Chapter | Picture (Abhigna) | Sign(s) (Divya) |
| --- | --- | --- | --- |
| 1 | What is photosynthesis? | shot01 ✅ done | photosynthesis |
| 2 | The plant | shot02 | (no ISLRTC sign: English word) |
| 3 | The Sun | shot03 | sun, energy |
| 4 | Soil | shot04 | soil |
| 5 | Water travels up | shot05 | water |
| 6 | The leaf | shot06 | leaf |
| 7 | Chlorophyll | shot07 | (later: sign part to be picked out) |
| 8 | Carbon dioxide enters | shot08 | carbon dioxide (stomata later) |
| 9 | Making food | shot09 | make, food, sugar |
| 10 | Oxygen goes out | shot10 | oxygen, breathe |
| 11 | Growing | shot11 | grow |
| 12 | Experiment: light or dark | shot12 | (no ISLRTC sign: English words) |
| 13 | Recap | shot13 | sun, water, carbon dioxide, sugar, oxygen |

Abhigna's 13 shots joined alone also make a ~1 min 44 s visual explanation without signing.

### 2.5 Next steps, in order

1. **Test first:** Abhigna sends shot 2; Divya sends `sign_sun` and `sign_water`. They are checked (same plant
   and pot; head and hands in frame; handshape and movement match ISLRTC) before anyone makes the rest.
2. If the tests pass: all shots and clips are made and checked.
3. The clips are joined into the film, with the English word and a "DRAFT" mark under each sign.
4. An ISL interpreter reviews the signs before students see the film.

## 3. Limits, said plainly

- **Nothing is guaranteed yet.** The prompts haven't been tested in Flow or Omni by us. AI video can get finger
  shapes wrong, so a sign clip can look fine but mean something else: hence the test and side-by-side check.
- **The film shows key words in ISL, not a signed explanation in sentences.** A full ISL explanation needs a
  qualified interpreter's recording (`isl_avatar/INTERPRETER_RECORDING_SHEET.md`).
- **No ISLRTC sign for plant, light, dark.** Chlorophyll and stomata have long ISLRTC videos; the exact sign
  part still needs to be picked out.
- **ISLRTC videos are uploaded to Gemini Omni** for this film only (Nikitha's decision, 16 Dec): an exception
  to the project rule that keeps them on our laptops. They are not shared anywhere else and are deleted from
  Omni afterwards. School visit videos are never uploaded or shared.
- **Every sign stays Draft** until an ISL interpreter approves it. Kannada text stays draft until a fluent
  speaker checks it.

## 4. Still open

| Item | Waiting on |
| --- | --- |
| ISL interpreter (review signs, record chapter explanations) | Finding one |
| Fluent Kannada speaker | Finding one |
| Live glove demo on the real gloves | The gloves being back / a test session |
| Motion pipeline v3 as the website default; publishing to GitHub | Interpreter review; Nikitha's go-ahead |
| Avatar phases 4–7; the overhead tear in the green top | Nikitha's go-ahead |
| Who joins the final film | Nikitha's decision |
