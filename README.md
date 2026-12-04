# ISL STEM Bridge

**An Indian Sign Language avatar for teaching science to Deaf students.**
Experiential Learning project, RV College of Engineering (Phase II) · Team 25, Byte Builders.

A web lesson in which a realistic 3D avatar performs Indian Sign Language (ISL) signs copied from
ISLRTC dictionary recordings, beside animated pictures, with captions and word cards in English and
Kannada. The first lesson is **photosynthesis**: 12 chapters (including a light-or-dark experiment), 72 animated steps,
41 word cards, a sign wall and a 7-question picture quiz. Each step shows the picture first, then the avatar
signs the step's word with the word shown under her.

The avatar only performs real ISL recorded by ISLRTC signers. It never invents a sign or strings
dictionary signs together into sentences, and every sign is marked "Draft" until a qualified ISL
interpreter approves it.

## What is in this repository

| Folder or file | Contents |
| --- | --- |
| `CLAUDE.md` | Project context and rules (read automatically by Claude Code) |
| `research/` | Google Forms surveys (Apps Script), school-visit script, form header |
| `glove_capture/` | Phase 3: flex-sensor gloves + camera capture (wiring, test sketch, plan) |
| `isl_avatar/README.md` | Full Phase II documentation; start here |
| `isl_avatar/avatar/avatar_source.blend` | Blender source of the avatar (Git LFS) |
| `isl_avatar/player/` | The lesson page (open with a local web server) |
| `isl_avatar/avatar/avatar.glb` | The avatar with all its signs |
| `isl_avatar/tools/` | Tracking, quality checks, retargeting and report scripts |
| `isl_avatar/motion/` | Tracked body, hand and face data per sign |
| `isl_avatar/reports/` | Check results per sign |
| `isl_avatar/tests/` | Automated tests |

## Run the lesson

```bash
cd isl_avatar
python3 tools/serve.py
```

Then open http://localhost:8811/player/

## Kept off GitHub (local only)

This repository is private (2 Dec 2026). The Blender source of the avatar is included:
`isl_avatar/avatar/avatar_source.blend` (135 MB, stored with Git LFS; run `git lfs pull` after cloning).

It began as the public version of the team repository. The following are not included:

- **ISLRTC dictionary videos** and every image or video that shows frames from them (the comparison
  previews and side-by-side check videos). The project has permission to use these recordings, not to
  republish them. Get them from ISLRTC.
- **School-visit photos**, the Phase-II presentation and the team walkthrough PDF, because they show
  students.

Some links in the documentation point to these files and will not open here.

## Credits

Signs: Indian Sign Language Research and Training Centre (ISLRTC). Avatar built with MPFB and
Blender. Tracking with MediaPipe. Lesson player with three.js.
