"""Second version of the photosynthesis film with Divya's ISL sign clips in the ISL window.

Reads film/output/FINAL_PHOTOSYNTHESIS_VIDEO.mp4 (never changed) and writes
film/output/FINAL_PHOTOSYNTHESIS_VIDEO_WITH_ISL.mp4: the same picture and sound, plus a sign card in
ISL_ZONE (right side, kept empty in the edit for this) beside the matching picture. One word at a
time, each card labelled with its English word and "Draft" (no interpreter has approved them yet).

The sign clips are Divya's Gemini Omni videos, copied unchanged to film/assets/divya_signs/.

    isl_avatar/.venv/bin/python film/tools/add_isl_signs.py [--stills 20 45 80] [--out PATH]
"""
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'film/output/FINAL_PHOTOSYNTHESIS_VIDEO.mp4'
SIGNS = ROOT / 'film/assets/divya_signs'
W, H, FPS = 1920, 1080, 30
ZONE = (1460, 300, 1900, 1060)
FONT = '/System/Library/Fonts/Avenir Next.ttc'

# (file, English word, start time in the film, scene). Times are after each scene's transition in;
# every sign stands alone (at least 0.5 s apart), never chained into a sentence.
SCHEDULE = [
    ('sunn.mp4', 'Sun', 17.8, '03 The sun'),
    ('energy.mp4', 'Energy', 22.9, '03 The sun'),
    ('soill.mp4', 'Soil', 28.0, '04 The soil'),
    ('water.mp4', 'Water', 35.6, '05 Water travels up'),
    ('leaf.mp4', 'Leaf', 44.3, '06 The leaf'),
    ('cholorophyll.mp4', 'Chlorophyll', 52.1, '07 Chlorophyll'),
    ('carbon dioxide.mp4', 'Carbon dioxide', 60.5, '08 Carbon dioxide enters'),
    ('food.mp4', 'Food', 68.6, '09 Making food'),
    ('makee.mp4', 'Make', 73.7, '09 Making food'),
    ('photosynthesis.mp4', 'Photosynthesis', 78.8, '10 How it works: diagram'),
    ('oxygen.mp4', 'Oxygen', 92.7, '11 Oxygen is released'),
    ('growplant.mp4', 'Grow (plants)', 100.4, '12 The plant grows'),
    ('sugar.mp4', 'Sugar', 122.0, '14 Recap'),
    ('breathee.mp4', 'Breathe', 127.1, '14 Recap'),
]
FADE = 0.35
HOLD = 0.3
CARD_W = ZONE[2] - ZONE[0]
IMG_W = CARD_W - 20
MAX_IMG_H = 600
LABEL_H = 86


def load_clip(path):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    a = np.array(frames[::3]).astype(np.int16)
    bg = np.median(a[:, :40].reshape(-1, 3), axis=0)
    m = (np.abs(a - bg).max(axis=3) > 40).any(axis=0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(m)
    h, w = m.shape
    # crop around everything that moves (hands never cut), plus a margin, at most the whole frame
    x0, x1 = max(0, xs.min() - 30), min(w, xs.max() + 30)
    y0, y1 = max(0, ys.min() - 30), h
    cw = x1 - x0
    if cw < 0.62 * (y1 - y0):                     # not narrower than a comfortable portrait card
        cx = (x0 + x1) // 2
        cw = int(0.62 * (y1 - y0))
        x0 = max(0, min(w - cw, cx - cw // 2))
        x1 = x0 + cw
    s = min(IMG_W / (x1 - x0), MAX_IMG_H / (y1 - y0))
    size = (round((x1 - x0) * s), round((y1 - y0) * s))
    out = [cv2.cvtColor(cv2.resize(f[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
           for f in frames]
    return out, fps


def rounded_mask(w, h, r):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    return m


def make_card(img, word):
    """RGBA card: sign picture on top, word + Draft label underneath."""
    iw, ih = img.size
    cw, chh = CARD_W, ih + LABEL_H + 20
    card = Image.new('RGBA', (cw, chh), (14, 22, 18, 215))
    card.paste(img, ((cw - iw) // 2, 10), rounded_mask(iw, ih, 16))
    d = ImageDraw.Draw(card)
    big = ImageFont.truetype(FONT, 34, index=2)
    small = ImageFont.truetype(FONT, 19, index=5)
    y = ih + 22
    d.rounded_rectangle([20, y + 8, 26, y + 46], 3, fill=(255, 205, 90, 255))
    d.text((38, y), word.upper(), font=big, fill=(255, 255, 255, 255))
    d.text((38, y + 46), 'ISL sign  ·  DRAFT: awaiting interpreter check', font=small,
           fill=(255, 214, 120, 255))
    mask = rounded_mask(cw, chh, 22)
    alpha = Image.fromarray((np.array(card.split()[3]) * (np.array(mask) / 255)).astype(np.uint8))
    card.putalpha(alpha)
    return card


def shadow_for(card):
    a = np.array(card.split()[3]).astype(np.float32)
    pad = 30
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.float32)
    big[pad:-pad, pad:-pad] = a
    big = cv2.GaussianBlur(big, (0, 0), 14) * 0.55
    return big / 255.0, pad


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def build_events():
    ev = []
    for fname, word, t0, scene in SCHEDULE:
        frames, fps = load_clip(SIGNS / fname)
        dur = len(frames) / fps
        cards = [make_card(Image.fromarray(f), word) for f in frames]
        sh, pad = shadow_for(cards[0])
        ev.append(dict(word=word, t0=t0, t1=t0 + dur + HOLD, fps=fps, cards=cards, shadow=sh, pad=pad, dur=dur))
        print(f'{word:16s} {fname:20s} {t0:6.1f}-{t0 + dur + HOLD:6.1f} s  ({scene})', flush=True)
    for a, b in zip(ev, ev[1:]):                  # each card fully gone before the next one starts
        assert b['t0'] - FADE >= a['t1'] + FADE - 1e-6, (a['word'], b['word'], round(b['t0'] - a['t1'], 2))
    return ev


def composite(frame, t, ev):
    for e in ev:
        if not (e['t0'] - FADE <= t <= e['t1'] + FADE):
            continue
        k = ease((t - (e['t0'] - FADE)) / FADE) * ease((e['t1'] + FADE - t) / FADE)
        i = int(np.clip((t - e['t0']) * e['fps'], 0, len(e['cards']) - 1))
        card = np.array(e['cards'][i]).astype(np.float32)
        ch, cw = card.shape[:2]
        x = ZONE[0]
        y = ZONE[3] - ch + int((1 - k) * 24)          # bottom-aligned in the ISL window, slides up as it fades in
        # shadow
        sh, pad = e['shadow'], e['pad']
        sy0, sx0 = y - pad + 8, x - pad
        ys0, xs0 = max(0, sy0), max(0, sx0)
        ys1, xs1 = min(H, sy0 + sh.shape[0]), min(W, sx0 + sh.shape[1])
        s = sh[ys0 - sy0:ys1 - sy0, xs0 - sx0:xs1 - sx0][..., None] * k
        frame[ys0:ys1, xs0:xs1] *= (1 - s)
        card = card[:H - y]                            # while sliding in, the bottom edge may sit below the frame
        a = card[..., 3:4] / 255.0 * k
        ch = card.shape[0]
        frame[y:y + ch, x:x + cw] = frame[y:y + ch, x:x + cw] * (1 - a) + card[..., :3] * a
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(ROOT / 'film/output/FINAL_PHOTOSYNTHESIS_VIDEO_WITH_ISL.mp4'))
    ap.add_argument('--stills', type=float, nargs='*')
    a = ap.parse_args()
    ev = build_events()
    for e in ev:
        assert ZONE[3] - e['cards'][0].size[1] >= ZONE[1], f"{e['word']} card taller than the ISL window"
    if a.stills:
        for t in a.stills:
            cap = cv2.VideoCapture(str(SRC))
            cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * FPS))
            f = cv2.cvtColor(cap.read()[1], cv2.COLOR_BGR2RGB).astype(np.float32)
            out = composite(f, t, ev).clip(0, 255).astype(np.uint8)
            Image.fromarray(out).save(Path(a.out).with_name(f'isl_still_{t:06.1f}.jpg'), quality=90)
        return
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', str(SRC), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(SRC),
                            '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                            '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart',
                            a.out], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = n / FPS
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if any(e['t0'] - FADE <= t <= e['t1'] + FADE for e in ev):
            f = composite(f.astype(np.float32), t, ev).clip(0, 255).astype(np.uint8)
        enc.stdin.write(f.tobytes())
        n += 1
        if n % 600 == 0:
            print(f'{n} frames', flush=True)
    enc.stdin.close()
    enc.wait()
    dec.wait()
    print(f'wrote {a.out} ({n} frames)')


if __name__ == '__main__':
    main()
