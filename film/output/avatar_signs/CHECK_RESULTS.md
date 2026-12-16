# Avatar sign videos: check against the ISLRTC recordings (17 Dec 2026)

The videos were rendered from `isl_avatar/avatar/avatar_v3.blend` (motion baked from each ISLRTC video, nothing retimed).
Each avatar video matches its ISLRTC recording's length to within 0.05 s.
Check: `tools/visual_loop_check.py --blend avatar/avatar_v3.blend` (report folder `isl_avatar/reports/motion/visual_v3_all/`).
Limits are unchanged: wrist median ≤ 0.15, wrist p90 ≤ 0.3, handshape median ≤ 0.3 (lower = closer to ISLRTC).
"Earlier avatar" = last check of avatar_source.blend (4 Dec 2026, `reports/visual_loop/`).

| Sign | Earlier avatar | v3 (these videos) | Handshape L / R: earlier → v3 |
| --- | --- | --- | --- |
| water | pass | **pass** | – / 0.27 → – / 0.21 |
| leaf | pass | **pass** | – / 0.29 → – / 0.28 |
| breathe | pass | **pass** | – / 0.17 → – / 0.29 |
| magnet (sign 2) | pass | **pass** | 0.29 / 0.30 → 0.30 / 0.26 |
| electricity | pass | **pass** | – / 0.27 → – / 0.26 |
| sun | pass | fail | – / 0.26 → – / 0.57 |
| photosynthesis | fail | fail | 0.52 / 0.20 → 0.58 / 0.23 |
| soil | fail | fail | 0.91 / 0.36 → 0.85 / 0.49 |
| carbon dioxide (sign 2) | fail | fail | 0.50 / 0.27 → 0.58 / 0.47 |
| food | fail | fail | – / 0.24 → – / 0.35 |
| make | fail | fail | 0.57 / 0.29 → 0.58 / 0.30 |
| sugar | fail | fail | – / 0.47 → – / 0.74 |
| energy | fail | fail | 0.32 / 0.14 → 0.31 / 0.28 |
| oxygen (sign 2) | fail | fail | 0.67 / 0.31 → 0.46 / 0.19 |
| grow (plants) | fail | fail | 0.55 / 0.20 → 0.51 / 0.29 |
| magnet | fail | fail | 0.34 / 0.20 → 0.33 / 0.26 |
| computer | fail | fail | 0.31 / 0.34 → 0.82 / 0.67 |

5 of 17 pass on v3 (6 passed on the earlier avatar). Most failures are handshape, as before (motion-blurred source videos).
Every sign is Draft until an ISL interpreter approves it.
