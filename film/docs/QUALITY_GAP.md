# Quality test: what is needed for a photorealistic film (11 Dec 2026)

Production was stopped at the director's request. These are measured facts about the current assets
and this Mac, and what each requirement needs.

## Measured

| Item | Measurement |
| --- | --- |
| Cycles, 1080p, 256 samples + OIDN denoise, garden shot with avatar | **138 s per frame** on the Apple M4 (8-core GPU, Metal) |
| 20–30 s quality test at 30 fps (600–900 frames) | about **23–35 hours** of rendering |
| Full 10–12 min film (18,000–21,600 frames) | about **690–830 hours** (roughly a month without a break) |
| Avatar mesh | MPFB/MakeHuman base: 13,380 vertices; one 2K colour texture for the skin, with no normal, roughness or displacement maps; hair is a ponytail of textured cards; eyes are low-poly with a texture |
| ISLRTC signs baked on the avatar | 17 baked (13 named in the summary). Science signs that pass the visual check: **sun, leaf, water** (also breathe). **None is approved by an ISL interpreter.** |
| Rig | Mixamo skeleton, 52 bones, 3 bones per finger, 52 face shapes. No IK controls (added only temporarily while baking). |

## Each requirement: what can be done here, what is needed from outside

| Requirement | Possible with what is on this Mac | What is needed |
| --- | --- | --- |
| Realistic face, keeping her identity | Better skin shading (SSS, pores from procedural bump), Cycles lighting | Skin texture maps of real-skin detail (colour, normal, roughness, displacement at 4K+); a higher-resolution head (subdivided and sculpted to the same likeness) or a skilled character artist; a realistic eye model (cornea, iris depth) |
| Realistic hair | Strand hair can be groomed in Blender to the same hairstyle | Time from a groomer, or a hair asset. Strand hair also adds render time. |
| Photoreal botanical garden and plant | Procedural plants (current), which read as "3D asset" | Scanned plant and ground assets plus a garden HDRI. Free CC0 sources exist (Poly Haven: HDRIs, soil, bark and ground textures, some plants); downloading needs your OK. Paid libraries (e.g. Botaniq, Megascans) look much better. |
| Walking, turning, bending, touching | Pointing and looking (baked IK, shown in the last test); hand-keyed motion looks stiff | **Motion capture.** The rig uses Mixamo bone names, so Mixamo walk, turn, bend and reach clips fit it directly. They have to be downloaded with your Adobe account. A suit or video capture (e.g. Rokoko, Move.ai) would look better. |
| **Verified ISL signing** | Only ISLRTC dictionary signs, single words, all Draft | **A qualified ISL interpreter** to (1) approve the sign clips and (2) record the signed explanations. Nothing in the film can be called verified ISL until this happens. |
| Render time | 138 s/frame locally | A cloud GPU render farm or rented GPU machine (paid); or render only the quality test locally (about a day) |
