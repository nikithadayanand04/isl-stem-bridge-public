# Brief for Divya: ISL sign clips in Gemini Omni (photosynthesis film)

Thank you for the two test videos! Video 1 (copying the ISLRTC video) is the right idea: we're going with it.
Video 2 can't be used: its hand movements were made up by the AI, and made-up signs teach Deaf students wrong ISL.

**The one rule:** every clip copies **one real ISLRTC sign video**. Never ask Omni to "sign" something from text,
and never join signs into a sentence: both make invented ISL.

## Your job

One short clip per word: our avatar (a young woman with fair skin) signs exactly what the ISLRTC video shows.
Abhigna makes the picture shots; in the film each of her 8-second shots is followed by your sign clip(s) for
that chapter (timeline below).

## What to fix from video 1

| Problem in video 1 | Fix |
| --- | --- |
| Top of the head cut off | Framing from **a little above the head down to the hips**, both elbows inside the frame |
| Arms/hands go out of frame | Hands must **stay inside the frame the whole time**, also when raised |
| Different person each time (risk) | Use the **same avatar image** as the character reference in every clip |

## Before you start (once)

1. **Avatar image:** `avatar_reference.jpg` (in this folder) is our website avatar, front view. Use it for
   **every** clip.
2. **ISLRTC videos:** `islrtc_videos/` has the 13 ISLRTC dictionary videos, one per word. They stay on your
   laptop and in Omni only: don't post them or send them anywhere else, and delete the uploads from your Omni
   history when the clips are done.

## The prompt (paste for every clip; change only the WORD)

Upload: the ISLRTC video for the word (as the **motion/video reference**) + `avatar_reference.jpg` (as the
**character/image reference**). Then:

```
Recreate the sign language movement in the reference video exactly, performed by the woman in the reference image. This is Indian Sign Language: the sign for "WORD". Copy the hand shapes, finger positions, palm directions, where the hands are relative to the body, the movement path, the number of repeats and the speed EXACTLY as in the reference video. Do not add, remove, simplify or smooth any movement. Same woman as the reference image: fair skin, same face, same hair, same clothes, in every frame. Camera fixed, front view, eye level, no camera movement. Framing: from a little above the top of her head down to her hips, centred, with both hands and both elbows fully inside the frame at all times, including when the hands are raised. Plain soft light-cream background, soft even studio light, sharp focus on the hands, no motion blur. She starts standing still with hands relaxed for half a second, then signs, then holds still with a calm neutral face for one second at the end. Mouth relaxed and closed, no talking. 16:9, 1920x1080, 24 fps, no sound.
```

Negative prompt (if Omni has a field for it; else add "Avoid: …" at the end):

```
extra fingers, missing fingers, merged or melting hands, blurred hands, hands leaving the frame, cropped head, cropped arms, different person, changing face or clothes, talking or lip movement, text, captions, subtitles, logos, watermark, extra gestures, camera movement, zoom, busy background, other people
```

## Clips to make

All at **the same speed as the ISLRTC video** (never speed up or slow down to fit a length).

| Your file | Word | ISLRTC video | ISLRTC length | Your clip (≈ 0.5 s still + sign + 1 s still) |
| --- | --- | --- | --- | --- |
| `sign_photosynthesis.mp4` | Photosynthesis | `islrtc_photosynthesis.mp4` | 13.6 s | about 15 s |
| `sign_sun.mp4` | Sun | `islrtc_sun.mp4` | 2.8 s | about 4.5 s |
| `sign_energy.mp4` | Energy | `islrtc_energy.mp4` | 3.4 s | about 5 s |
| `sign_soil.mp4` | Soil | `islrtc_soil.mp4` | 5.3 s | about 7 s |
| `sign_water.mp4` | Water | `islrtc_water.mp4` | 3.2 s | about 4.5 s |
| `sign_leaf.mp4` | Leaf | `islrtc_leaf.mp4` | 3.5 s | about 5 s |
| `sign_carbon_dioxide.mp4` | Carbon dioxide | `islrtc_carbon_dioxide.mp4` | 2.3 s | about 4 s |
| `sign_make.mp4` | Make | `islrtc_make.mp4` | 3.9 s | about 5.5 s |
| `sign_food.mp4` | Food | `islrtc_food.mp4` | 3.2 s | about 4.5 s |
| `sign_sugar.mp4` | Sugar | `islrtc_sugar.mp4` | 3.8 s | about 5.5 s |
| `sign_oxygen.mp4` | Oxygen | `islrtc_oxygen.mp4` | 1.7 s | about 3.5 s |
| `sign_breathe.mp4` | Breathe | `islrtc_breathe.mp4` | 4.2 s | about 6 s |
| `sign_grow_plants.mp4` | Grow (plants) | `islrtc_grow_plants.mp4` | 4.0 s | about 5.5 s |

If Omni's maximum length is shorter than a clip (photosynthesis is the long one), **don't cut or speed up the
sign**: tell Nikitha, and we'll decide together.

**Chlorophyll and stomata:** their ISLRTC videos are long (23 s and 49 s) and include more than the sign. Don't
make these yet; Nikitha will send the exact seconds that hold the sign. **Plant, light, dark:** there is no ISLRTC
sign, so no clip (the film shows the English word).

## Check every clip before sending (play it next to the ISLRTC video)

- [ ] Same handshape, palm direction, place and movement as ISLRTC, same number of repeats
- [ ] Five clear fingers on each hand in every frame; no melting, merging or blurred hands
- [ ] Head and both hands inside the frame the whole time
- [ ] Same woman, face, hair and clothes as `avatar_reference.jpg`
- [ ] Still for about 0.5 s at the start and 1 s at the end; no talking mouth, no text

If any box fails, regenerate. Don't fix a wrong sign in editing. Every clip is still **Draft** until an ISL
interpreter checks it, so the editor adds a small "DRAFT" mark and the English word under each sign.

## Timeline (how your clips line up with Abhigna's shots)

| Starts | What | File | Length |
| --- | --- | --- | --- |
| 0:00.00 | **What is photosynthesis?**: picture | `shot01_opening.mp4` (Abhigna) | 8.0 s |
| 0:08.00 | sign **photosynthesis** | `sign_photosynthesis.mp4` (Divya) | 13.09 s |
| 0:21.09 | **The plant**: picture | `shot02_plant.mp4` (Abhigna) | 8.0 s |
|  | *no ISLRTC 'plant' sign yet: English label only, no sign* |  |  |
| 0:29.09 | **The Sun**: picture | `shot03_sun.mp4` (Abhigna) | 8.0 s |
| 0:37.09 | sign **sun** | `sign_sun.mp4` (Divya) | 3.82 s |
| 0:40.91 | sign **energy** | `sign_energy.mp4` (Divya) | 4.35 s |
| 0:45.26 | **Soil**: picture | `shot04_soil.mp4` (Abhigna) | 8.0 s |
| 0:53.26 | sign **soil** | `sign_soil.mp4` (Divya) | 6.30 s |
| 0:59.56 | **Water travels up**: picture | `shot05_water.mp4` (Abhigna) | 8.0 s |
| 1:07.56 | sign **water** | `sign_water.mp4` (Divya) | 3.82 s |
| 1:11.38 | **The leaf**: picture | `shot06_leaf.mp4` (Abhigna) | 8.0 s |
| 1:19.38 | sign **leaf** | `sign_leaf.mp4` (Divya) | 4.18 s |
| 1:23.56 | **Chlorophyll**: picture | `shot07_chlorophyll.mp4` (Abhigna) | 8.0 s |
|  | *chlorophyll: English label only for now (see the note on chlorophyll and stomata)* |  |  |
| 1:31.56 | **Carbon dioxide enters**: picture | `shot08_co2.mp4` (Abhigna) | 8.0 s |
| 1:39.56 | sign **carbon dioxide** | `sign_carbon_dioxide.mp4` (Divya) | 3.27 s |
|  | *stomata: English label only for now* |  |  |
| 1:42.83 | **Making food**: picture | `shot09_making_food.mp4` (Abhigna) | 8.0 s |
| 1:50.83 | sign **make** | `sign_make.mp4` (Divya) | 4.18 s |
| 1:55.01 | sign **food** | `sign_food.mp4` (Divya) | 4.07 s |
| 1:59.08 | sign **sugar** | `sign_sugar.mp4` (Divya) | 4.07 s |
| 2:03.15 | **Oxygen goes out**: picture | `shot10_oxygen.mp4` (Abhigna) | 8.0 s |
| 2:11.15 | sign **oxygen** | `sign_oxygen.mp4` (Divya) | 2.67 s |
| 2:13.82 | sign **breathe** | `sign_breathe.mp4` (Divya) | 5.18 s |
| 2:19.00 | **Growing**: picture | `shot11_growing.mp4` (Abhigna) | 8.0 s |
| 2:27.00 | sign **grow (plants)** | `sign_grow_plants.mp4` (Divya) | 4.95 s |
| 2:31.95 | **Experiment: light or dark**: picture | `shot12_experiment.mp4` (Abhigna) | 8.0 s |
|  | *no ISLRTC 'light'/'dark' signs yet: English label only, no sign* |  |  |
| 2:39.95 | **Recap**: picture | `shot13_recap.mp4` (Abhigna) | 8.0 s |
| 2:47.95 | sign **sun** | `sign_sun.mp4` (Divya) | 3.82 s |
| 2:51.77 | sign **water** | `sign_water.mp4` (Divya) | 3.82 s |
| 2:55.59 | sign **carbon dioxide** | `sign_carbon_dioxide.mp4` (Divya) | 3.27 s |
| 2:58.86 | sign **sugar** | `sign_sugar.mp4` (Divya) | 4.07 s |
| 3:02.93 | sign **oxygen** | `sign_oxygen.mp4` (Divya) | 2.67 s |

Total: about 3 min 10 s. The lengths here are estimates; your real clip lengths will move the start times a little, and the editor lines everything up.

## Send back

All clips in the shared folder with the names above, plus a note of anything that failed the check.
