# Sign reference report: complete video, chapters and ISL dictionary (18 Dec 2026)

The machine-readable version is `player/media/sign_reference.json`. The website reads it at
start-up, so every page uses one mapping.

## How it was measured

The complete-process ISL video (`player/media/process_isl.mp4`, a silent copy of `isl_full.mp4`)
was checked against every single-word sign video in `player/sign_videos/` in three ways:

1. **Tracking.** Body and both hands were tracked in every frame (MediaPipe Holistic 0.10.14).
2. **Whole-clip comparison (DTW).** Each clip of the complete video was compared with each word
   video, using elbows, wrists and fingers relative to the shoulders plus the hand shape. Lower
   means closer.
3. **Pixels.** Every frame of every word video was compared with every frame of the complete
   video (48×27 grey frames). A frame counts as identical when the mean difference is below 2/255.

Timestamps come from these measurements. None were guessed from the temporary English voice.

## Word-to-video table

| Word | Complete video | Chapter tab | Dictionary video | Evidence | Status |
|---|---|---|---|---|---|
| Sun | 12.04–13.79 s | The Sun: the take, synced with animation 13.3–18.6 s | `sun.mp4` (same take), played 0.17–3.75 s | DTW 0.076 (others 0.16–0.43); 70/96 take frames identical | Matched · Draft |
| Soil | 19.85–22.53 s | Soil: the take, synced with animation 20.2–25.0 s | `soil.mp4` (same take), played 0.38–3.96 s | DTW 0.013 (others 0.13–0.58); 66/96 identical | Matched · Draft |
| Carbon dioxide | 39.66–42.55 s | Carbon dioxide: the take, synced with animation 48.5–52.9 s | `carbon_dioxide_sign_2.mp4` (same take), played 0.08–3.96 s | DTW 0.052 (others 0.14–0.39); 78/96 identical | Matched · Draft |
| Leaf | not found as a single sign | The leaf: its signed sentence 28.65–34.09 s | `leaf.mp4` (ISLRTC copy) | best DTW 0.164, 0 identical frames | Pending: interpreter |
| Water | not found | Water: sentence 22.61–28.65 s | `water.mp4` | best DTW 0.328, 0 identical | Pending: interpreter |
| Chlorophyll | not found | Chlorophyll: sentence 34.09–39.74 s | `chlorophyll.mp4` | best DTW 0.130, 0 identical | Pending: interpreter |
| Oxygen | not found | Oxygen: sentence 60.39–66.43 s | `oxygen_sign_2.mp4` | best DTW 0.104, 0 identical | Pending: interpreter |
| Food | not found | Making food: sentence 54.35–60.39 s | `food.mp4` | best DTW 0.156, 0 identical | Pending: interpreter |
| Sugar (glucose) | not found | (Growing: sentence 66.43–72.47 s) | `sugar.mp4` | best DTW 0.308, 0 identical | Pending: interpreter |
| Energy | not found | (no chapter) | `energy.mp4` | best DTW 0.112, 0 identical | Pending: interpreter |
| Make | not found | (no chapter) | `make.mp4` | best DTW 0.094, 0 identical | Pending: interpreter |
| Breathe | not found | (no chapter) | `breathe.mp4` | best DTW 0.115, 0 identical | Pending: interpreter |
| Grow | not found | Growing: sentence 66.43–72.47 s | `grow_plants.mp4` | best DTW 0.124, 0 identical | Pending: interpreter |
| Photosynthesis | not found | (complete video) | `photosynthesis.mp4` | best DTW 0.269, 0 identical | Pending: interpreter |
| Plant | no plant sign video exists | The plant: sentence 6.04–12.10 s | none | | Pending: needs an ISLRTC reference |

### Why the three matched words play the whole take

The complete video contains each of these three takes as an exact copy, with a mean pixel
difference of 0.3/255. But it cuts each one **after the hands are already raised**:

- **Sun:** the complete video starts at `sun.mp4` 1.96 s and misses the hand rise.
- **Soil:** it starts at `soil.mp4` 1.21 s.
- **Carbon dioxide:** it starts at `carbon_dioxide_sign_2.mp4` 0.50 s.

Cutting from the complete video would therefore cut off the first hand formation. So the chapter
and the dictionary play the same recording from just before the movement starts. Only still
frames are trimmed. Students see the same sign in all three places.

## Signed sentences (not split into words)

These clips of the complete video are continuous signing: several signs in a row with no pause.
Word boundaries inside them were **not** guessed. An ISL interpreter needs to mark them before any
part of them can be used as a dictionary sign.

| Clip (s) | English voice (temporary) or what the animation shows |
|---|---|
| 0.00–6.04 | Have you wondered how plants make their own food? They use a special process called photosynthesis. |
| 6.04–12.10 | This little plant needs food to grow. But unlike us, it makes its own food. |
| 13.86–19.93 | First, leaves capture sunlight. This light provides the energy plants need to make food. |
| 22.61–28.65 | Roots absorb water from the soil. The water travels up the stem to the leaves. |
| 28.65–34.09 | (no voice) shown with the leaf |
| 34.09–39.74 | (no voice) shown with chlorophyll |
| 42.64–54.35 | Carbon dioxide enters the leaf through tiny openings called stomata. Using sunlight, water and carbon dioxide, the plant makes its own food. This is photosynthesis. |
| 54.35–60.39 | (no voice) shown with making food |
| 60.39–66.43 | (no voice) shown with oxygen |
| 66.43–72.47 | The plant uses glucose for energy and growth, helping it develop roots, stems, leaves and flowers. |
| 72.47–78.18 | (no voice) shown with light / dark |
| 78.18–84.15 | That is how plants make their own food. Photosynthesis helps sustain life. Thank you. |

## Change to the complete process

The clip at 12.10–13.86 s is the sun sign. It used to sit at the end of the "plant" part, and is
now the start of the "sun" part (`media/process_sync.json`). Clip 19.93–22.61 s (the soil sign)
now has its own "Soil" stage.

## Checks run (18 Dec 2026, in the browser)

- **Speed.** All six speeds were tested on the complete process. The speed is applied to both
  videos at once, and the gap between the two sides stayed small:

  | Speed | Median gap | Max gap | Measured speed |
  |---|---|---|---|
  | 0.5× | 0.000 s | 0.000 s | 0.50× |
  | 0.75× | 0.013 s | 0.013 s | 0.75× |
  | 1× | 0.000 s | 0.011 s | 1.00× |
  | 1.25× | 0.021 s | 0.021 s | 1.24× |
  | 1.5× | 0.013 s | 0.013 s | 1.49× |
  | 2× | 0.033 s | 0.034 s | 1.99× |

- **Chapters.** Sun, Soil and Carbon dioxide play their take beside the matching animation.
  Water and The leaf play their sentence clip. The chosen speed carries over between chapters.
- **Dictionary.** The dictionary plays the same takes at the chosen speed.
- **Page health.** No console errors. No horizontal overflow at 614 px width.
- **Not tested.** A real phone and Safari.
