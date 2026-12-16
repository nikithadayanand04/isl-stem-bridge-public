"""Turn the avatar-only frames from tools/render_avatar_clips.py into videos, one per concept.

For every sign folder in <frames>:
  <out>/<sign>.mp4           1080x1080, 30 fps, H.264, soft background, English word + "Draft" label
  <out>/alpha/<sign>.mov     same frames, ProRes 4444 with transparency (for the film's ISL window)

    .venv/bin/python tools/make_avatar_videos.py --frames ../film/output/avatar_signs/frames \
        --out ../film/output/avatar_signs

The label never claims approval: every clip says Draft until an ISL interpreter approves it.
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = '/System/Library/Fonts/Avenir Next.ttc'


def background(size):
    """Soft studio backdrop: muted sage-grey, lighter behind the signer, darker at the edges."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.42) ** 2)
    k = np.clip(1 - r * 1.25, 0, 1) ** 1.4
    c0 = np.array([88, 104, 100], np.float32)
    c1 = np.array([150, 166, 158], np.float32)
    img = c0 + (c1 - c0) * k[..., None]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def label(size, word):
    over = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    big = ImageFont.truetype(FONT, 46, index=2)
    small = ImageFont.truetype(FONT, 24, index=5)
    w = d.textlength(word.upper(), font=big)
    x, y = 48, size - 128
    d.rounded_rectangle([x - 22, y - 16, x + max(w, 520) + 26, y + 96], 18, fill=(12, 20, 16, 150))
    d.text((x, y - 6), word.upper(), font=big, fill=(255, 255, 255, 255))
    d.text((x, y + 52), 'ISLRTC sign on the avatar  ·  DRAFT: not yet checked by an ISL interpreter',
           font=small, fill=(255, 214, 120, 255))
    return over


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--fps', type=float, default=30)
    a = ap.parse_args()
    frames, out = Path(a.frames), Path(a.out)
    (out / 'alpha').mkdir(parents=True, exist_ok=True)
    names = {r['sign_id']: r['english_term'] for r in csv.DictReader(open(ROOT / 'registry/signs.csv'))}
    made = {}
    for d in sorted(p for p in frames.iterdir() if p.is_dir()):
        pngs = sorted(d.glob('frame_*.png'))
        if not pngs:
            continue
        size = Image.open(pngs[0]).size[0]
        bg = background(size).convert('RGBA')
        lab = label(size, names.get(d.name, d.name))
        tmp = d / 'comp'
        tmp.mkdir(exist_ok=True)
        for i, f in enumerate(pngs):
            im = Image.alpha_composite(bg, Image.open(f).convert('RGBA'))
            im = Image.alpha_composite(im, lab)
            im.convert('RGB').save(tmp / f'c_{i:04d}.png', compress_level=1)
        mp4 = out / f'{d.name}.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', str(tmp / 'c_%04d.png'),
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                        str(mp4)], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', str(d / 'frame_%04d.png'),
                        '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le',
                        str(out / 'alpha' / f'{d.name}.mov')], check=True)
        for f in tmp.iterdir():
            f.unlink()
        tmp.rmdir()
        made[d.name] = {'english': names.get(d.name, d.name), 'frames': len(pngs), 'seconds': round(len(pngs) / a.fps, 2)}
        print(f'{d.name:24s} {len(pngs):4d} frames  {len(pngs) / a.fps:5.1f} s  -> {mp4.name}', flush=True)
    (out / 'clips.json').write_text(json.dumps(made, indent=1))


if __name__ == '__main__':
    main()
