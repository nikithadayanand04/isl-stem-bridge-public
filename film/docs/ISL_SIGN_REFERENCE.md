# ISL sign reference for *The Secret Life of Plants*

Status of every science term the film brief asks for, checked against `isl_avatar/registry/signs.csv`
and the NLA tracks in `isl_avatar/avatar/avatar_v3.blend` on 11 Dec 2026.

Project rules (see `CLAUDE.md`) apply to the film too:

- Only real ISLRTC recordings, or a qualified interpreter's recordings, go on the avatar.
- Dictionary signs are never chained into made-up ISL sentences.
- Every sign stays **Draft** until an ISL interpreter approves it. No sign below has been approved yet.

| Term in the brief | Sign available | On the avatar (baked) | Notes |
| --- | --- | --- | --- |
| Photosynthesis | ISLRTC `photosynthesis` (11.5 s explanation) | yes | motion QC: fail (hand lost 4 frames); `photosynthesis_process` baked but fails the contact check, so not used |
| Plant | ISLRTC `plant_nutrition` (explanation) only | no | no single "plant" sign in the registry yet |
| Root | none | no | needs interpreter |
| Stem | none | no | needs interpreter |
| Leaf | ISLRTC `leaf` | yes | used in the test scene |
| Sunlight | ISLRTC `sun` | yes | used in the test scene; "sunlight" as distinct from "sun" needs interpreter advice |
| Water | ISLRTC `water` | yes | |
| Carbon dioxide | ISLRTC `carbon_dioxide_sign_2` | yes | `carbon_dioxide` (sign 1) failed motion QC |
| Oxygen | ISLRTC `oxygen_sign_2` | yes | `oxygen_academic` failed motion QC |
| Food | ISLRTC `food` | yes | |
| Glucose | ISLRTC `sugar` | yes | sugar ≠ glucose: an interpreter must say whether a separate sign or fingerspelling is used |
| Chlorophyll | ISLRTC `chlorophyll`, `chlorophyll_academic` | no (motion extracted in `motion/v2`) | needs baking + checks |
| Chloroplast | none | no | needs interpreter |
| Stomata | ISLRTC `stomata` | no (motion extracted in `motion/v2`) | needs baking + checks |
| Guard cells | none | no | needs interpreter |
| Xylem | none | no | needs interpreter |
| Phloem | none | no | needs interpreter |
| Energy | ISLRTC `energy`, `energy_explanation` | `energy` yes | |
| ATP | none | no | likely fingerspelled: interpreter to confirm |
| NADPH | none | no | likely fingerspelled: interpreter to confirm |
| Calvin cycle | none | no | needs interpreter |

Also baked and usable: `soil`, `grow_plants`, `breathe`, `make`, `air`.

## What this means for the film

The brief asks for "full ISL explanation" in all 14 scenes. That signed explanation does not exist
yet. Writing it means making up ISL sentences, which the brief itself and the project rules forbid.
The film can show:

1. **Single ISLRTC signs**, each labelled as a word with an English gloss and "DRAFT" (as in the
   test scene).
2. The **ISLRTC photosynthesis explanation** clip, once its motion QC failure is fixed or accepted by
   an interpreter.
3. **Everything else needs recordings by a qualified ISL interpreter.** Those recordings run through the
   existing pipeline (`isl_avatar/pipeline`, `tools/bake_all.sh`) onto the same avatar.

`isl_avatar/INTERPRETER_RECORDING_SHEET.md` already lists recordings for the website lesson. The film
script (`FILM_SCRIPT.md`) marks every line that needs one.

## Changes made for the film (sign data itself not changed)

- Clips play at the signer's real speed (60 fps actions at 0.5 scale on a 30 fps timeline), trimmed
  to `player/clip_timing.json`, with 0.35 s before and 0.55 s after kept for natural entry and exit.
- **Collision fix only:** in `sun` and `leaf` the non-signing left hand rests partly inside the thigh,
  and its fingers showed through the trousers. A 7° upper-arm abduction is combined on top during
  those strips. The axis is measured in the build script, which logs it. The signing hand, the
  handshapes and the face are not touched.
- Skin under the T-shirt and trousers is masked so it cannot poke through; the neckline is excluded.
