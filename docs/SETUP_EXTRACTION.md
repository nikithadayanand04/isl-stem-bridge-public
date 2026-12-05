# Setting up the 3D hand extractor (WiLoR)

Motion pipeline phase 3: `pipeline/process_sign.py --extractor wilor`. Body and face stay MediaPipe; the hands
come from WiLoR (a hand model trained on large 3D hand datasets, output as MANO hand parameters and 21 3D
keypoints), which has a hand-shape prior that MediaPipe does not.

## Why WiLoR (and not HaMeR or SMPLer-X)

This laptop is an Apple M4 with 16 GB and no NVIDIA GPU. HaMeR and SMPLer-X need CUDA plus detectron2 / mmcv,
which do not install here. WiLoR-mini installs with pip and runs in plain PyTorch.

- Apple GPU (MPS): **fails** in torch 2.5 inside WiLoR's ViT ("view size is not compatible with input tensor's
  size and stride"). So it runs on the **CPU**: about 0.5 s per 1080p frame, about 45 s for a 90-frame sign.
- An MLX port (wilor-mlx) exists and may run on the Apple GPU; not tried.

## Install (once, ~3.3 GB with weights)

```bash
cd isl_avatar
/opt/homebrew/bin/python3.11 -m venv .venv-wilor
.venv-wilor/bin/pip install --upgrade pip setuptools wheel "numpy<2"
.venv-wilor/bin/pip install torch==2.5.0 torchvision==0.20.0
.venv-wilor/bin/pip install --no-build-isolation "chumpy @ git+https://github.com/mattloper/chumpy@580566eafc9ac68b2614b64d6f7aaa84eebb70da"
.venv-wilor/bin/pip install --no-build-isolation -r requirements-wilor.txt
```

`chumpy` (an old dependency of smplx) does not build in pip's isolated build environment, hence
`--no-build-isolation`. The first run downloads the weights from Hugging Face into
`.venv-wilor/lib/python3.11/site-packages/wilor_mini/pretrained_models/` (detector.pt 54 MB,
wilor_final.ckpt 2.6 GB, MANO_RIGHT.pkl 4 MB).

## Licences (read before using the output outside the project)

- **WiLoR weights**: CC BY-NC-ND 4.0 (non-commercial). Academic project use is fine; check before any commercial use.
- **MANO** (`MANO_RIGHT.pkl`, downloaded by WiLoR-mini): the MANO licence (mano.is.tue.mpg.de) allows
  non-commercial research after registering. Register there and accept the licence yourself; WiLoR-mini's
  automatic download does not do that for you.
- Nothing from `.venv-wilor` (weights, MANO) is ever committed: `.gitignore` covers the venv, `*.pkl`, `*.ckpt`
  and `isl_avatar/models/wilor|mano/`.

## Run

```bash
.venv/bin/python pipeline/process_sign.py --video references/dict_Leaf.mp4 --sign-id leaf --extractor wilor \
    --out avatar/avatar_v3.blend
```

Or only the extraction (writes a new motion file; the input is never changed):

```bash
.venv-wilor/bin/python pipeline/extract_wilor.py --video references/dict_Leaf.mp4 \
    --motion motion/v2/leaf.json --out pipeline/work/motion/leaf_wilor.json
```

Coordinate check (leaf, 6 Dec 2026): WiLoR's keypoints use MediaPipe's joint order and camera axes; bone
directions agree with MediaPipe's 3D hand (cosine 0.76-0.99) and the 2D keypoints are within ~6 px at 1920x1080.
