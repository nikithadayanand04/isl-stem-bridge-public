# Film: *The Secret Life of Plants* (photosynthesis in ISL)

A cinematic 3D lesson built on the project's own avatar (`isl_avatar/avatar/avatar_v3.blend`). The
original `.blend` files are opened read-only; every scene is saved separately under `film/scenes/`.

## Layout

| Path | What |
| --- | --- |
| `blender/fx.py`, `blender/scatter.py` | Shared helpers: procedural leaves (veins, translucency), grass, bark, soil, scattering with wind |
| `blender/build_garden.py` | Garden scene with the avatar: grass, wildflowers, trees, hedges, the plant with a dewy hero leaf, sun and sky, camera moves, ISLRTC signs placed on the NLA, blinking, skin/cloth fixes |
| `blender/build_leaf_section.py` | Magnified 3D model of a leaf cross-section with CO₂ in / O₂ and H₂O out through a stoma; writes per-frame label anchors |
| `blender/render_stills.py` | Quick stills for checking |
| `tools/compose_test.py` | Grade, transition, titles, ISL captions, labels, molecule key, subtitles, ambience → MP4 + SRT |
| `docs/FILM_SCRIPT.md` | 14-scene lesson script (English draft for interpreter recording) |
| `docs/ISL_SIGN_REFERENCE.md` | Which science terms have ISLRTC signs on the avatar, which need recordings |
| `scenes/` | Generated `.blend` scenes and their metadata |
| `renders/` | Frames (git-ignored) |
| `output/` | Finished videos and subtitle files |

## Rebuild the test scene

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b isl_avatar/avatar/avatar_v3.blend --python film/blender/build_garden.py
$B -b --factory-startup --python film/blender/build_leaf_section.py
$B -b film/scenes/test_garden.blend -a          # 540 frames, about 23 s each on the M4
$B -b film/scenes/test_leaf_section.blend -a    # 270 frames
isl_avatar/.venv/bin/python film/tools/compose_test.py
```
