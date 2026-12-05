"""Replace the hands of a MediaPipe motion file with WiLoR 3D hands (MANO-based, with a hand-shape prior).

    isl_avatar/.venv-wilor/bin/python pipeline/extract_wilor.py --video references/dict_Leaf.mp4 \\
        --motion pipeline/work/motion/leaf.json --out pipeline/work/motion/leaf_wilor.json

Body, face and everything else stay MediaPipe's (tools/extract_landmarks.py). For each video frame WiLoR
(WiLoR-mini, https://github.com/warmshao/WiLoR-mini; setup in docs/SETUP_EXTRACTION.md) detects hands and
returns 21 3D keypoints in the same joint order and camera axes as MediaPipe (checked 6 Dec 2026 on leaf:
bone directions agree, cosine 0.76-0.99; 2D keypoints within ~6 px of MediaPipe's at 1920x1080).
Per hand side (WiLoR's is_right = the signer's right hand) the frame gets:
    <side>_hand_world  WiLoR 3D keypoints, centred on their mean (MediaPipe's world hands are centred too)
    <side>_hand        WiLoR 2D keypoints, normalised to 0..1 like MediaPipe's image landmarks
    <side>_hand_source 'wilor'
Frames where MediaPipe lost the hand but WiLoR found it are filled (marked 'wilor'); frames where WiLoR finds
no hand keep MediaPipe's hand (marked as before). Two detections of one side: the one whose wrist is nearest
the body tracker's wrist. The input motion file is never changed; a new file is written.

Runs on the CPU (~0.5 s per 1080p frame on an M4): WiLoR's ViT fails on Apple MPS in torch 2.5.1
('view size is not compatible'), so --device defaults to cpu.
"""

import argparse
import json
import math
import sys
from pathlib import Path

POSE_WRIST = {'left': 15, 'right': 16}           # MediaPipe pose landmark ids (signer's left / right)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--video', required=True)
    ap.add_argument('--motion', required=True, help='MediaPipe motion JSON for the same video')
    ap.add_argument('--out', required=True)
    ap.add_argument('--device', default='cpu')
    args = ap.parse_args()

    import cv2
    import torch
    from wilor_mini.pipelines.wilor_hand_pose3d_estimation_pipeline import WiLorHandPose3dEstimationPipeline

    motion = json.loads(Path(args.motion).read_text())
    W, H = motion['width'], motion['height']
    frames = motion['frames']
    cap = cv2.VideoCapture(args.video)
    n_video = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if abs(n_video - len(frames)) > 1:
        raise SystemExit(f'video has {n_video} frames, motion file {len(frames)}: not the same recording?')
    pipe = WiLorHandPose3dEstimationPipeline(device=torch.device(args.device), dtype=torch.float32, verbose=False)

    counts = {'replaced': 0, 'filled': 0, 'kept_mediapipe': 0}
    for i, f in enumerate(frames):
        ok, img = cap.read()
        if not ok:
            break
        found = {}
        for h in pipe.predict(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)):
            side = 'right' if h['is_right'] > 0.5 else 'left'
            p = h['wilor_preds']
            k3 = [list(map(float, v)) for v in p['pred_keypoints_3d'][0]]
            k2 = [(float(x) / W, float(y) / H) for x, y in p['pred_keypoints_2d'][0]]
            pose = f.get('pose')
            dist = math.dist(k2[0], pose[POSE_WRIST[side]][:2]) if pose else 0.0
            if side not in found or dist < found[side][0]:
                found[side] = (dist, k3, k2)
        for side in ('left', 'right'):
            if side not in found:
                if f.get(f'{side}_hand') is not None:
                    counts['kept_mediapipe'] += 1
                continue
            _, k3, k2 = found[side]
            c = [sum(p[d] for p in k3) / 21 for d in range(3)]
            had = f.get(f'{side}_hand') is not None
            f[f'{side}_hand_world'] = [[round(p[d] - c[d], 5) for d in range(3)] for p in k3]
            f[f'{side}_hand'] = [[round(x, 5), round(y, 5), 0.0] for x, y in k2]
            f[f'{side}_hand_source'] = 'wilor'
            counts['replaced' if had else 'filled'] += 1
        if i % 20 == 0:
            print(f'frame {i}/{len(frames)}', flush=True)
    motion['extractor'] = dict(motion.get('extractor', {}), hands='WiLoR (WiLoR-mini 1.1, MANO), body/face MediaPipe')
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(motion))
    print(f'hand-frames: {counts["replaced"]} replaced by WiLoR, {counts["filled"]} filled where MediaPipe lost the '
          f'hand, {counts["kept_mediapipe"]} kept from MediaPipe (WiLoR found none) -> {args.out}')


if __name__ == '__main__':
    main()
