# ISL Educator: Phase 1 assessment (11 Dec 2026)

Inspected (read-only): `isl_avatar/avatar/avatar_source.blend`, backed up unchanged (SHA-256 checked) in
`original_backup/`. Blender 4.5.4 LTS. Full data: `tests/phase1_inspection.json` (from `scripts/inspect_avatar.py`).
Before renders: `renders/phase1_before/` (EEVEE, temporary camera and lights; from `scripts/render_views.py`).

## What the file contains

| Part | Now | Verdict |
| --- | --- | --- |
| Body | MakeHuman/MPFB base mesh, 13,380 vertices, all quads, 1.53 m | Reuse: clean topology that deforms well |
| Face controls | 52 ARKit shape keys on the body (+ matching keys on brows, lashes, eyes, teeth, tongue) | Reuse: all 8 expressions can be built from these; the live demo and website already drive them |
| Rig | Mixamo armature, 52 bones, 3 bones per finger (30), no IK, no constraints, no face bones | Reuse the deform bones (names must stay); add a control rig on top |
| Animations | 145 actions = 17 baked ISLRTC signs (+ breathe) per mesh | Keep untouched |
| Skin | MakeHuman "young light-skinned female" 2K diffuse; Principled, roughness 0.5, no subsurface, no normal/roughness maps | Main reason it looks plastic |
| Eyes | MPFB high-poly eyes, 1K brown iris texture | Improve material (wet cornea, iris depth) |
| Hair | `ponytail01` mesh cards (helmet-like on top) | Replace: MPFB has braid hair (`braid01`, `elvs_double_mh_braid`, French braids) |
| Outfit | grey crude T-shirt (no texture), wool trousers, barefoot | Replace: MPFB has `cortu_cargo_pants` (cream cargo, as in the reference), shoes, a basic T-shirt to recolour green with a leaf emblem |
| Scene | EEVEE, no cameras, no lights | Add camera presets, lighting, Cycles |

## Constraints from this project (I will keep to these)

- The bone names (`mixamorig:*`) and the 52 shape-key names stay exactly as they are: the 17 baked signs, the
  sign pipeline, the website and the live glove demo all depend on them. New controls go **on top** of them.
- The original `.blend`/`.glb` are never overwritten; every phase is saved as a new file in `blender_project/`.
- CLAUDE.md rule 5: "a woman with fair skin". The reference shows a fair South Asian woman, so these agree.

## Limitations, said plainly before anything irreversible

1. **"Cinematic film" photorealism is not reachable by scripting on this base.** That level comes from scanned
   4K-8K skin textures (colour, normal, roughness, pores), sculpted face detail and groomed strand hair, made by
   artists. There are no such assets on this Mac, and I can't sculpt or paint them reliably with scripts. What I can
   reach: a clear step up to good real-time/game-cinematic quality: subsurface skin, procedural pore and roughness
   detail, wet eyes, braided hair with a proper hair shader, real cloth materials, good lighting in Cycles.
   To go further you'd need licensed scan-based skin/hair assets or a character artist.
2. **Face proportions can't be reshaped safely.** In this file the face is "baked": the MakeHuman sliders are gone,
   and editing the base shape would break the 52 expression keys (they store absolute positions). So the face keeps
   its current identity (which your brief asks for anyway); changes go into skin, eyes, brows, lashes and hair. It
   will not look like the woman in the reference image; it will be this avatar, made more realistic and dressed like her.
3. **Skin tone:** there's no South Asian skin texture in MPFB (its "asian" skins are East Asian). I'd warm and tint
   the current skin towards the reference's fair-wheatish tone instead.
4. **Hands:** already 3 bones per finger, so every finger is independent; finger spread uses the first bone's
   side swing. There are no palm (metacarpal) bones, so the palm can't cup much. Adding them means re-weighting the
   hands, which would change all 17 baked signs: I'd add them only in a separate variant if you want.
5. **Clothes** come from MPFB's library (fitted to this body by MPFB), recoloured and re-shaded, not modelled from
   scratch; sleeve length is whatever the chosen T-shirt has (I'll pick the closest to elbow length and check that
   no sleeve covers the wrists).
6. **Disk space: blocker.** The Mac has about 1.2 GB free. Each saved phase is ~135 MB+, plus textures, Cycles
   renders and the test animation's frames: at least 4-5 GB needed. Free up space or plug in the external drive.

## Plan (each phase saved and checked with renders before the next)

| Phase | Work | Check |
| --- | --- | --- |
| 2 | Skin shader (subsurface, roughness/pore detail, warmer tone), eye material, brows/lashes, braid hair | face renders vs Phase 1 |
| 3 | Green top with leaf emblem, cream cargo trousers, white sneakers; cloth materials | full-body renders; no skin through clothes at raised arms |
| 4 | Hands: skin detail, nails, finger limits so fingers don't intersect | handshape renders (open, fist, point, ISL letters held by the existing signs) |
| 5 | Control rig on top: arm IK/FK, finger controls, head/eyes; 8 expression presets from the shape keys | every control moved to its limit, renders; existing signs still play |
| 6 | Cycles, lighting for signing (clear palms, no motion blur, light DOF), camera presets: full, medium, medium close-up, face, hands | preset renders |
| 7 | Presentation renders + short test animation (expressions + finger articulation) | renders, video |

Deliverable: `blender_project/ISL_Educator_Final.blend`, with a report of what was done and what wasn't.

## Phase 2 result (11 Dec 2026): done

File: `blender_project/ISL_Educator_phase2b.blend` (built from the untouched copy by `scripts/phase2b_face_hair.py`).
All shape keys and all 52 bone names unchanged (checked by the script). Comparison: `renders/phase2b_vs_phase1.jpg`
(Cycles, same lights and exposure -1 for both).

| Change | Before | After |
| --- | --- | --- |
| Skin | flat Principled, no subsurface | MPFB subsurface skin + pores; warm tint 0.5 towards sRGB 224/172/140 (lips 0.15) |
| Cheek colour (render, RGB) | 193 / 176 / 166 | 193 / 172 / 160 (red-blue 27 to 33: warmer, still fair) |
| Hair | grey loose ponytail | her own slicked-back hair in front, French braid behind (join y = 0.03 m); face fully clear |
| Hair colour | neutral grey (texture mean 0.124) | dark brown-black (mean 0.030/0.020/0.015) on both pieces |
| Brows | light, mostly see-through (darkest px 120/96/83) | dark brown, twice as dense (68/55/49) |
| Eyes | unchanged | unchanged: a "wet eye" coat was tried and removed (white blotches over the iris) |

Measured problems found on the way: the test lights clipped the skin (cheeks 235/255), so the tint was invisible;
lights lowered and exposure set to -1 for all compared renders. Every MPFB braid has a fringe over one eye: rejected.

## Phase 3 result (12 Dec 2026): done, one known issue

File: `blender_project/ISL_Educator_phase3.blend` (from phase2b by `scripts/phase3_outfit.py`). Shape keys and bone
names unchanged (checked). Comparison: `renders/phase3_vs_phase2b.jpg`; pose check: `renders/phase3_poses_sheet.jpg`
(`scripts/pose_check.py`).

| Part | Now |
| --- | --- |
| Top | MPFB fitted rib-knit top recoloured forest green (sRGB ~46/110/70), sleeves cut on a clean plane 3 cm below the elbow (forearms and wrists free) |
| Leaf emblem | small light-green leaf on her left chest, follows the chest bone |
| Trousers | MPFB cargo trousers, cream (sRGB ~231/220/197) with the fabric's light/dark detail |
| Shoes | MPFB white sneakers (`shoes05`) |
| Body under clothes | hidden by a MASK modifier: MPFB's hide lists + any body point with a garment within 5 cm over it (4,972 vertices); forearms stay visible |
| Old T-shirt and wool trousers | removed from this copy only |

Fixed on the way (all seen in renders): trouser patches followed the hands (weights now copied from a body without
hands); skin through the top at the chest (ray hide added); ragged sleeve ends; olive-khaki trousers; the pose check
first showed no pose (the baked signs' NLA tracks re-applied at render time; muted in the check script only).

Pose check: arms out to the side and the signing pose (forward, elbows bent): clean.
**Known issue:** arms fully overhead (150 deg), the top tears open under her left arm. Outside normal signing space,
but not fixed. Merging seam points (6) and smoothing weights didn't help.

Note for later: the website and live demo still use `avatar.glb` (old outfit); nothing there changed.

Next: Phase 4 (hands).
