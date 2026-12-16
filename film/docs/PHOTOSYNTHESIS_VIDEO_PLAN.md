# Photosynthesis film: plan and who does what (16 Dec 2026)

## Where things stand

| Done | By | Notes |
| --- | --- | --- |
| School visit: teacher tried the gloves; students signed | team | Two WhatsApp videos. They show students and staff: **never share or publish** (project rule 6). |
| Avatar video 1: copy of the ISLRTC "photosynthesis" video | Divya | Made with Gemini Omni (AI video). Head and arms cut off; AI redraws the hands; ISLRTC video uploaded to an online tool. Not usable. |
| Avatar video 2: "person explains photosynthesis" | Divya | Gemini Omni, 4 s. Clear, but **not real ISL signs**: can't be used with students (rule 1). |
| Picture shot 1: plant in a clay pot, 8 s | Abhigna | Made with Google Flow. Matches the prompt very well. Problems since: backgrounds change between scenes; clips are limited to about 8 s. Fixed in the brief: every shot is 8 s, and each "world" (garden, soil, leaf, experiment) starts from one anchor image. |

## The film

**Picture, then signs**, chapter by chapter (the lesson's own "watch the picture, then the signs" pattern, so Deaf
students look at one thing at a time):

1. **Abhigna (Google Flow): the visual explanation.** 13 realistic 8-second shots, each one sub-part of
   photosynthesis: opening, plant, sunlight, soil, water, leaf, chlorophyll, carbon dioxide, making food,
   oxygen, growing, light-or-dark experiment, recap. No people, no signs.
2. **Divya (Gemini Omni): the signing.** One clip per word: the avatar copies one real ISLRTC sign video,
   with the full head and both hands in frame. 13 words now (photosynthesis, sun, energy, soil, water, leaf,
   carbon dioxide, make, food, sugar, oxygen, breathe, grow).

About **3 min 6 s** in total. The timeline with start times is in `BRIEF_DIVYA.md`
(made by `film/tools/photosynthesis_timeline.py`).

## What to send

| To | File | What they do |
| --- | --- | --- |
| Abhigna | `BRIEF_ABHIGNA.pdf` + `ISL_Educator/AI_VIDEO_PROMPT.pdf` | Shots 2–13, 8 s each, each world from one start image |
| Divya | `BRIEF_DIVYA.pdf` | 13 sign clips in Gemini Omni, copied from the ISLRTC videos, checked side by side |

## Decisions and limits

- **ISLRTC videos go to Gemini Omni** (decided by Nikitha, 16 Dec 2026), only for making the sign clips; they
  are not shared anywhere else, and the uploads are deleted from Omni afterwards. This is an exception to
  project rule 6, which otherwise keeps them on our laptops.
- **AI-copied signs must be checked.** Omni redraws the hands in every frame, so each clip is compared side by
  side with ISLRTC and regenerated if any handshape or movement differs. All clips are **Draft** until an ISL
  interpreter approves them.
- **Not a signed explanation.** The film shows key words in ISL, one at a time; a full ISL explanation in
  sentences needs a qualified interpreter's recording (`isl_avatar/INTERPRETER_RECORDING_SHEET.md`). Signs
  are never joined into sentences.
- **No sign yet for plant, light, dark** (no ISLRTC video). Chlorophyll and stomata have long ISLRTC videos;
  the exact sign seconds still need to be picked out before Divya makes them.
- The school visit videos stay private and are never uploaded to AI apps.
