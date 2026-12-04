# ISL STEM Bridge

Indian Sign Language (ISL) science lessons for Deaf students, with a realistic 3D signing avatar.
RV College of Engineering, Experiential Learning (Phase II: avatar lesson; Phase 3: sensor-glove capture).

## Layout

| Folder | What | Start here |
| --- | --- | --- |
| `isl_avatar/` | Phase II: the avatar, the sign pipeline and the photosynthesis lesson website | `isl_avatar/README.md` |
| `glove_capture/` | Phase 3: flex-sensor gloves + OpenCV/MediaPipe capture (just started) | `glove_capture/README.md`, `glove_capture/MASTER_PROMPT.md` |
| `research/` | Survey Apps Scripts, school-visit script, form header | |
| `local_only/` | Presentations and walkthrough PDFs (show students): **git-ignored, never pushed** | |

## Run, test, check

```bash
cd isl_avatar
python3 tools/serve.py                       # lesson at http://localhost:8811/player/ (keep running)
.venv/bin/python -m unittest discover tests  # all tests must pass
python3 tools/check_registry.py              # validates registry + lesson, writes player/registry.json
sh tools/bake_all.sh <sign> ...              # bake signs onto the avatar (Blender 4.5) and export the GLB
.venv/bin/python tools/visual_loop_check.py <sign> ...   # avatar vs ISLRTC video, 2D comparison
```

Blender: `/Applications/Blender.app/Contents/MacOS/Blender`. Python env: `isl_avatar/.venv`
(`pip install -r isl_avatar/requirements.txt`). After editing player files, bump the `?v=` tags in
`player/index.html`. Lesson content lives in `isl_avatar/player/lessons/photosynthesis.json`
(chapters, steps in English + Kannada, glossary word cards, quiz); pictures in `player/scenes.js`
and `player/icons.js`.

## Rules (always)

1. **Never invent ISL signs** and never string dictionary signs together into fake sentences. Only real
   ISLRTC recordings (or a qualified interpreter's recordings) go on the avatar, one word at a time.
2. Raw recordings, motion files and sensor logs are never modified; processing works on copies.
3. **Measure before fixing; report before/after numbers. Never loosen a limit to make something pass.**
   If something fails, say so plainly. Quality limit: a hand lost > 3 frames in a row fails a recording.
4. Every sign is **Draft** until an ISL interpreter approves it. Students never see the source videos
   (review mode `?review=1` only).
5. The avatar is a woman with fair skin. No voice-driven lip-sync (Deaf audience); the voice option is off
   by default and only for hearing teachers. Kannada text is a draft until a fluent speaker checks it.
6. **Never publish or push**: ISLRTC/INCLUDE videos (`isl_avatar/references/*.mp4|mov`), anything showing
   their frames (`previews/`, `docs_*.jpg`, `side_by_side.mp4`), school photos, presentations, glove
   recordings of people. These are git-ignored; keep it that way.
7. The user's email is private: never send it to an outside service. Ask before pushing, publishing,
   deleting, or sending data off this laptop.
8. Don't claim a test, render or measurement that wasn't run. Keep the tests green.

## GitHub

`github.com/nikithadayanand04/isl-stem-bridge-public` (private; collaborator: divyasreenn).
Large files (`.glb`, `.blend`, `.task`, `.mp4`) use Git LFS: run `git lfs pull` after cloning.
The old working folder `~/Desktop/ISL` is the previous copy; this folder replaces it.

## Where things stand (Dec 2026)

- Lesson: 12 chapters, 72 steps, 41 word cards (13 with ISLRTC signs), sign wall, 7-question picture quiz,
  "watch the picture, then the signs" cues. 17 ISLRTC signs on the avatar; 6 pass the visual check,
  the rest differ mainly in handshape (source videos are motion-blurred): the reason for Phase 3.
- Glove: breadboard test not yet working (mux output floating); see `glove_capture/README.md`.
- Still needed from people: an ISL interpreter (review signs, record chapter explanations from
  `isl_avatar/INTERPRETER_RECORDING_SHEET.md`) and a fluent Kannada speaker.
