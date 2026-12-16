# Brief for Abhigna: photosynthesis picture shots (AI video)

**Your sample (shot 1, "Plant growing in clay pot", 8 s) is right on target.** Realistic, calm, golden light, no
text, no people, 8 seconds as planned. Please make the remaining shots the same way.

You made shot 1 with Google Flow: keep using it for every shot. Flow makes clips of about **8 seconds**, so
**every shot is now planned at 8 s**: no shot needs to be longer, and the film's timeline was recalculated to fit.

Prompts: use `AI_VIDEO_PROMPT.pdf` (style prompt + the shot's own prompt + the negative prompt). This brief adds
**timing, consistency and file rules** so your shots line up with Divya's ISL sign clips.

## How the film is put together

Each chapter is **your picture shot first, then a cut to the avatar signing that chapter's word(s)**, one word
at a time. Deaf students watch one thing at a time: picture, then sign. So your shots never need to wait for a
sign: just make each one the length in the table.

## Your shots and lengths

| File name | Shot (from the prompt PDF) | Length |
| --- | --- | --- |
| `shot01_opening.mp4` | 1. What is photosynthesis? | 8 s ✅ done |
| `shot02_plant.mp4` | 2. The plant | 8 s |
| `shot03_sun.mp4` | 3. The Sun | 8 s |
| `shot04_soil.mp4` | 4. Soil | 8 s |
| `shot05_water.mp4` | 5. Water travels up | 8 s |
| `shot06_leaf.mp4` | 6. The leaf | 8 s |
| `shot07_chlorophyll.mp4` | 7. Chlorophyll | 8 s |
| `shot08_co2.mp4` | 8. Carbon dioxide enters | 8 s |
| `shot09_making_food.mp4` | 9. Making food (the key shot) | 8 s |
| `shot10_oxygen.mp4` | 10. Oxygen goes out | 8 s |
| `shot11_growing.mp4` | 11. Growing | 8 s |
| `shot12_experiment.mp4` | 12. Experiment: light or dark | 8 s |
| `shot13_recap.mp4` | Ending: recap | 8 s |

Lengths can be ±0.5 s; the editor trims.

## Keeping the same background (continuity in Google Flow)

Different backgrounds between scenes happen because each clip is made from scratch from text. Fix it with
**start images**: the AI then continues from a picture instead of inventing a new place.

The 13 shots happen in **4 worlds**. The background must stay the same *inside* a world; it is fine (and
expected) that it changes *between* worlds:

| World | Shots | Anchor image (make or pick once, reuse for every shot in the world) |
| --- | --- | --- |
| A. Garden | 1, 2, 3, 10, 11, 13 | the best frame of your shot 1 (plant in the clay pot, garden, golden light) |
| B. Soil cut-away | 4, 5 | one image of the pot cut open: soil and roots |
| C. Inside the leaf (microscope look) | 6, 7, 8, 9 | one image of green leaf cells with chloroplasts |
| D. Experiment | 12 | one image of two identical pots side by side |

How, in Flow:

1. **Save the anchor image** for the world: for the garden it's ready: `anchor_A_garden.jpg` (in this folder,
   the last frame of your shot 1). For B, C and D, make one image from the shot's prompt (Flow's image
   option, or any image generator) and keep the one you like best.
2. **Make each shot from that image** (Flow's *frames-to-video* / start-frame option, or add it as an
   *ingredient*), with the shot's prompt from the PDF. Don't make any shot from text alone.
3. **For shots that follow straight on** (1 → 2 → 3, 4 → 5, 6 → 7 → 8 → 9, 10 → 11), use the **last frame of the
   previous shot** as the start image of the next one: the story then flows without a jump.
4. Keep the **style prompt word for word** the same in every shot, and add *"same plant, same pot, same garden
   as the start image"*.
5. If a clip still changes the place, don't fix it in editing: regenerate it from the start image.

Credits: making each shot from an image usually needs fewer retries than text-only, so it should also save
credits. Use your other accounts only for retries; the start images keep the look the same across accounts.

## Rules for every shot

1. **End on a calm, still last second.** No camera move and nothing changing in the last 1 s, so the cut to the
   signing avatar is smooth.
2. **Every shot starts from an image**, never from text alone: the world's anchor image, or the previous
   shot's last frame (see "Keeping the same background" above).
3. **Same colour code all the way:** sunlight gold, water blue, carbon dioxide grey, sugar amber, oxygen clear
   or white.
4. **No text, letters, people or hands** in the picture. Labels are added in the editor.
5. **Science check before sending:** water goes up from the roots; carbon dioxide goes **in** through the
   pores; oxygen comes **out**; the sugar is made inside the green chloroplasts. Regenerate any clip that
   shows it backwards.
6. **Export:** MP4, 1920×1080 if the app allows (your sample was 1280×720, which still works), 24 fps, no
   sound needed.

## Send back

Put the files in the shared folder with the names above, plus one line per shot: which app and which prompt
version you used. Mark any shot you think is weak; it's fine to send two versions of a shot.
