# Photosynthesis film: edit report (Abhigna's Google Flow clips)

**Output:** `film/output/FINAL_PHOTOSYNTHESIS_VIDEO.mp4`, about 2 min 27 s (1920×1080, 30 fps, H.264 + AAC).
**Captions:** `film/output/FINAL_PHOTOSYNTHESIS_VIDEO.srt` contains every on-screen title and label (30 entries).

**Checked on the final file:**

| Check | Result |
| --- | --- |
| Length | 147.5 s, 4,425 frames |
| Video | H.264 High |
| Audio | AAC 48 kHz stereo |
| Loudness | −20.1 LUFS, peak −7 dBFS |
| Audio gaps | none longer than 0.4 s |
| Black frames | none except the planned fade-out (last 0.3 s) |
| ISL area | no text or graphics inside it |

The whole film was looked at one frame per second. It was not listened to: the audio was checked by
measurement only.
**Editing source:** `film/tools/edit_flow_film.py`. Edit the `SCENES` list there and re-run it.

```bash
isl_avatar/.venv/bin/python film/tools/edit_flow_film.py --timeline    # scene start/end times
isl_avatar/.venv/bin/python film/tools/edit_flow_film.py --stills 40 88 # check single frames
isl_avatar/.venv/bin/python film/tools/edit_flow_film.py --check-isl   # no text in the ISL area
isl_avatar/.venv/bin/python film/tools/edit_flow_film.py               # full render (~10 min)
```

## Clips and order

There are 13 clips, each 8 s long, 1280×720 at 24 fps, with no audio. They arrived on WhatsApp in
reverse order. Their download order (bottom to top), checked frame by frame against the storyboard
(`film/docs/BRIEF_ABHIGNA.pdf`), gives the sequence below. Each clip is used exactly once.
The copies are in `film/assets/flow_clips/`, which is git-ignored; the originals in Downloads are untouched.

| # | Copy | Original file | What it shows | Film scene |
| --- | --- | --- | --- | --- |
| 1 | shot01_plant_intro | Plant_growing_in_clay_pot_b16a8885 (1) | Seedling in a clay pot, camera moves in | 1 Introduction |
| 2 | shot02_plant | Plant_growing_in_pot_edc4778a | Same plant, slow orbit | 1 Meet the plant |
| 3 | shot03_sun | Sunlight_shining_through_leaf | Low angle: sun shining through a leaf | 2 Sun |
| 4 | shot04_soil | Roots_spreading_in_soil_pot | Cut-away pot, roots in soil, push-in | 3 Soil |
| 5 | shot05_water | Water_absorption_in_plant_roots | Water into roots, up the stem, into leaf veins | 4 Water travels up |
| 6 | shot06_leaf | Camera_filming_green_leaf_structure | Macro: inside the leaf, cell layers | 5 Leaf |
| 7 | shot07_chlorophyll | Sunlight_illuminating_leaf_chlor… | Cells packed with green chloroplasts | 6 Chlorophyll |
| 8 | shot08_co2 | Carbon_dioxide_entering_leaf_sto… | Cells, then stomata; grey CO₂ particles enter | 7 Carbon dioxide |
| 9 | shot09_making_food | Chloroplast_performing_photosynt… | CO₂ particles, golden sugar spheres, bubbles | 8 Making food |
| – | (diagram) | made in the script from shot 9's last frame | Sunlight, water and CO₂ into a chloroplast → glucose + oxygen; word equation | 8 How it works |
| 10 | shot10_oxygen | Oxygen_bubbles_emerging_from_leaf | Bubbles rise from the plant; camera pulls back | 9 Oxygen |
| 11 | shot11_growing | Sunflower_growing_and_blooming | Time-lapse: seedling → sunflower | 10 Growing |
| 12 | shot12_experiment | Comparing_plant_growth_in_sunlig… | Windowsill (light) vs cupboard (dark) | 11 Experiment |
| – | (recap) | made in the script on a blurred frame of shot 13 | Four rows of labels and arrows | 12 Recap |
| 13 | shot13_sunflower | Mature_sunflower_in_gentle_breeze | Sunflower, golden light, slow pull-back | 13 Ending |

## Editing

- **Timing:** clips are slowed to 0.7–0.85× so that every title stays on screen for 5–8 s. Slow motion
  uses frame blending. No footage is repeated.
- **Picture:** clips are upscaled to 1080p with mild sharpening. One shared warm grade and vignette
  make the clips match. Gentle digital push-ins and pull-backs are added.
- **Transitions:**
  - fade from black at the start;
  - dissolves between related shots;
  - a warm light-leak into the sun shot;
  - a macro zoom from the water shot into the leaf;
  - a zoom-out from the microscope view back to the garden (oxygen);
  - a rack focus from the recap into the final sunflower;
  - a fade to black at the end.
- **Graphics:** each colour always means the same thing:

  | Colour | Means |
  | --- | --- |
  | Gold | Sunlight |
  | Blue | Water |
  | Grey | Carbon dioxide |
  | Pale cyan | Oxygen |
  | Green | Chlorophyll |
  | Amber | Glucose |

  The graphics include sun rays, a "water goes up" arrow and flow, chloroplast glows, CO₂ particles
  entering the stomata, O₂ bubbles, the chloroplast diagram and the recap chips. Labels on pointer
  lines mark the sun, roots, chloroplasts and stomata.
- **Text:** Avenir Next in capitals for titles, with one short simple-English line under each. Chemical
  formulas are written properly as H₂O, CO₂ and O₂.
- **Audio:** everything is synthesised in the script; there are no downloaded sounds:
  - a soft warm music pad with sparse notes;
  - wind ambience in the garden scenes;
  - water trickles and drips in the soil and water scenes;
  - a quiet hum in the microscope scenes;
  - faint birds;
  - gentle whooshes at transitions;
  - a shimmer when glucose forms;
  - bubbles for oxygen;
  - soft chimes for the recap and ending.

  No information is given by sound alone.

## ISL area

The box x 1460–1900, y 300–1060 (bottom right) is kept free of titles, labels and graphics; the
script checks this with `--check-isl`. A signing video or the avatar can be placed there later. No
signer was generated. In shot 12 the dark-cupboard plant partly sits in this box, so if a signer is
added there, make that window smaller for this scene.

## Science notes

- **Glucose in shot 9:** the clip shows sugar forming at the stoma pore. Sugar is really made inside
  the chloroplasts, so the film does not label the glucose there. The diagram that follows shows it
  correctly: sunlight, water and CO₂ go into a chloroplast, and glucose and oxygen come out.
- **Sunlight is energy, not food:** the word equation is written as on the storyboard, with an extra
  line: "Sunlight gives the energy to join water and carbon dioxide."
- **Experiment:** the experiment scene says "In the dark, the plant cannot make enough food". It does
  not say "no photosynthesis at all".

## Things to know

- The clips carry Google's small **"Veo" mark** in the bottom-right corner, and shots 1 and 12 also
  show the **Gemini sparkle**. These mark the footage as AI-generated, so they were left in. They sit
  inside the ISL area, where a signer would cover them.
- The English is a draft for the interpreter. Every sign added later stays **Draft** until an ISL
  interpreter approves it.
