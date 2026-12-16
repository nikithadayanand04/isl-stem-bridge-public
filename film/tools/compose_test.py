"""Composite the test scene for Deaf children.

Design rules (Deaf-child viewing):
- PICTURE first, then the SIGN (twice): first time just watch the hands, second time with the word card.
- One thing at a time: text never competes with signing; labels appear one by one, earlier ones dim.
- Captions short, big, high-contrast, placed beside the signer (short eye travel), never over the hands.
- Orientation: a journey bar (Garden → Leaf → Inside), a step-by-step magnifier (×10, ×100, ×400),
  a "you are here" picture of the real leaf, TOP/BOTTOM markers, and a zoom back out at the end.
- Colourful animated graphics (pop-ins, self-drawing lines, pulses) over realistic 3D footage.
- Nothing depends on sound.

  isl_avatar/.venv/bin/python film/tools/compose_test.py            # full video
  isl_avatar/.venv/bin/python film/tools/compose_test.py --preview 300 960 1100   # single frames to renders/stills
"""
import json
import math
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
R = os.path.join(ROOT, 'film', 'renders', 'test')
OUT = os.path.join(ROOT, 'film', 'output')
COMP = os.path.join(R, 'comp')
W, H, FPS = 1920, 1080, 30
AV = '/System/Library/Fonts/Avenir Next.ttc'
EMOJI = '/System/Library/Fonts/Apple Color Emoji.ttc'


def font(size, face=5):
    return ImageFont.truetype(AV, size, index=face)


F_TITLE, F_SUB = font(96, 8), font(40, 2)
F_PILL, F_WORD, F_SMALL = font(46, 0), font(96, 8), font(24, 5)
F_CAP, F_LAB, F_MEAN = font(46, 2), font(31, 0), font(25, 5)
F_HEAD, F_BADGE, F_JOUR = font(34, 0), font(44, 8), font(25, 2)

meta = json.load(open(os.path.join(ROOT, 'film', 'scenes', 'test_garden_meta.json')))
sec = json.load(open(os.path.join(ROOT, 'film', 'scenes', 'test_leaf_section_labels.json')))
G_N, S_N = meta['end'], sec['end']
SHOTS = meta['shots']
MAG = 80          # magnifier transition (uses section frames 1..MAG)
OUTRO = 70
T_SEC0 = G_N + MAG                       # final frame where the plain section part starts
TOTAL = G_N + S_N + OUTRO

# ------------------------------------------------------------------ helpers
clamp = lambda x, a=0.0, b=1.0: min(max(x, a), b)


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.9):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def window(f, a, b, ramp=10):
    if f < a or f > b:
        return 0.0
    return min(1.0, (f - a + 1) / ramp, (b - f + 1) / ramp)


def hexc(h, a=255):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


@lru_cache(maxsize=64)
def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 160)
    im = Image.new('RGBA', (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20, 20), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)


def gradient(w, h, c1, c2, vertical=False):
    t = np.linspace(0, 1, h if vertical else w)
    a = np.array(c1[:3], float)[None] * (1 - t[:, None]) + np.array(c2[:3], float)[None] * t[:, None]
    if vertical:
        arr = np.repeat(a[:, None, :], w, axis=1)
    else:
        arr = np.repeat(a[None, :, :], h, axis=0)
    return Image.fromarray(arr.astype(np.uint8)).convert('RGBA')


def shadow_layer(size, draw_fn, blur=8, alpha=170):
    m = Image.new('L', size, 0)
    draw_fn(ImageDraw.Draw(m))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new('RGBA', size, (0, 0, 0, 0))
    sh.putalpha(m.point(lambda v: v * alpha // 255))
    return sh


def paste_scaled(img, layer, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0:
        return
    lw, lh = layer.size
    sl = layer.resize((max(1, int(lw * s)), max(1, int(lh * s))), Image.LANCZOS)
    if alpha < 1:
        a = sl.getchannel('A').point(lambda v: int(v * alpha))
        sl.putalpha(a)
    img.alpha_composite(sl, (int(cx - sl.width / 2), int(cy - sl.height / 2)))


def text_w(txt, fnt):
    b = fnt.getbbox(txt)
    return b[2] - b[0]


def make_pill(text, emo, c1, c2, fnt=F_PILL, f=0, h=88):
    tw = text_w(text, fnt)
    ew = 62 if emo else 0
    w = tw + ew + 80
    pad = 24
    layer = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    layer.alpha_composite(shadow_layer(layer.size, lambda d: d.rounded_rectangle((pad, pad + 6, pad + w, pad + h + 6), h // 2, fill=255), 10, 140))
    g = gradient(w, h, c1, c2)
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=255)
    layer.paste(g, (pad, pad), mask)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), h // 2, outline=(255, 255, 255, 200), width=3)
    x = pad + 36
    if emo:
        e = emoji(emo, 58).rotate(9 * math.sin(f * 0.35), resample=Image.BICUBIC, expand=True)
        layer.alpha_composite(e, (int(x - 4), int(pad + h / 2 - e.height / 2)))
        x += ew
    d.text((x + 2, pad + h / 2 + 3), text, font=fnt, fill=(0, 0, 0, 90), anchor='lm')
    d.text((x, pad + h / 2), text, font=fnt, fill=(255, 255, 255, 255), anchor='lm')
    return layer


def cue(img, f, a, b, text, emo, c1, c2, cx=W / 2, y=92):
    if f < a or f > b:
        return
    p_in = ease_out_back((f - a) / 16)
    p_out = ease((f - (b - 10)) / 10)
    layer = make_pill(text, emo, c1, c2, f=f)
    cy = y - 170 * (1 - p_in) - 170 * p_out
    paste_scaled(img, layer, cx, cy, 1.0, 1.0)


def star(d, x, y, r, col):
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.28
        a = k * math.pi / 4
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    d.polygon(pts, fill=col)


# ------------------------------------------------------------------ grading
def grade(im, sat=1.18, con=1.06):
    im = ImageEnhance.Color(im).enhance(sat)
    return ImageEnhance.Contrast(im).enhance(con)


_vig = {}


def vignette(im, strength=0.25):
    if strength not in _vig:
        y, x = np.mgrid[0:H, 0:W]
        r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
        _vig[strength] = (1 - strength * np.clip(r, 0, 1) ** 2.2)[..., None].astype(np.float32)
    a = np.asarray(im.convert('RGB')).astype(np.float32) * _vig[strength]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')


_backdrop = None


def section_backdrop(im, f):
    """Replace the near-black studio background with a deep teal→indigo gradient and soft drifting
    light spots, only where the frame is dark (cells untouched)."""
    global _backdrop
    if _backdrop is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        top, bot = np.array([10, 62, 78], np.float32), np.array([38, 18, 74], np.float32)
        t = (y / H)[..., None]
        base = top * (1 - t) + bot * t
        cx, cy = 0.36 * W, 0.45 * H
        glow = np.exp(-(((x - cx) / (0.55 * W)) ** 2 + ((y - cy) / (0.6 * H)) ** 2))[..., None]
        _backdrop = (base + glow * np.array([20, 45, 40], np.float32), x, y)
    base, x, y = _backdrop
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    lum = a.mean(axis=2, keepdims=True)
    mask = np.clip(1 - lum / 26.0, 0, 1)
    spots = np.zeros((H, W, 1), np.float32)
    for k in range(5):
        sx = (0.15 + 0.18 * k) * W + 60 * math.sin(f * 0.01 + k)
        sy = (0.2 + 0.15 * ((k * 3) % 5)) * H + 40 * math.cos(f * 0.013 + k * 2)
        spots += 22 * np.exp(-(((x - sx) / 120) ** 2 + ((y - sy) / 120) ** 2))[..., None]
    out = a + (base + spots * np.array([0.6, 1.0, 0.9], np.float32)) * mask
    return Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert('RGBA')


def zoom(im, s, cx=0.5, cy=0.5):
    if abs(s - 1) < 1e-3:
        return im
    w, h = im.size
    cw, ch = w / s, h / s
    x0 = clamp(cx * w - cw / 2, 0, w - cw)
    y0 = clamp(cy * h - ch / 2, 0, h - ch)
    return im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


@lru_cache(maxsize=8)
def load(kind, n):
    p = os.path.join(R, kind, f'f_{n:04d}.png')
    im = Image.open(p).convert('RGB')
    return grade(im, 1.22 if kind == 'section' else 1.18).convert('RGBA')


# ------------------------------------------------------------------ garden overlays
SIGNS = meta['signs']                    # each sign appears twice
GLOSS = {'sun': ('SUN', '#FFB300', '#FF6F00', 245, '☀️'), 'leaf': ('LEAF', '#43A047', '#00BFA5', 570, '🍃')}
CUES = []                                # (a, b, text) for the .srt


def title(img, f):
    if f < 15 or f > 140:
        return
    out_a = 1 - ease((f - 125) / 15)
    txt = 'THE SECRET LIFE OF PLANTS'
    tw = text_w(txt, F_TITLE)
    x0, y = W / 2 - tw / 2, 250
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    for i, ch in enumerate(txt):
        p = ease_out_back((f - 15 - i * 1.6) / 12)
        if p <= 0:
            continue
        x = x0 + F_TITLE.getlength(txt[:i])
        md.text((x, y + 40 * (1 - p)), ch, font=F_TITLE, fill=int(255 * clamp(p) * out_a), anchor='ls')
    sh = mask.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 0.8)
    shl = Image.new('RGBA', (W, H), (0, 20, 0, 0))
    shl.putalpha(sh)
    img.alpha_composite(shl, (3, 6))
    g = gradient(W, H, hexc('#FFF59D'), hexc('#69F0AE'), vertical=True)
    g = Image.composite(g, Image.new('RGBA', (W, H), (0, 0, 0, 0)), mask)
    img.alpha_composite(g)
    sa = ease((f - 55) / 15) * out_a
    if sa > 0:
        layer = make_pill('Discovering Photosynthesis through Indian Sign Language', '🌱', hexc('#1B5E20'), hexc('#00897B'), F_SUB, f, 70)
        paste_scaled(img, layer, W / 2, 330 + 30 * (1 - sa), 1.0, sa)


def journey(img, f, step):
    a = ease((f - 150) / 15) if step == 0 else 1.0
    if a <= 0:
        return
    steps = [('Garden', '🌳'), ('Leaf', '🍃'), ('Inside the leaf', '🔬')]
    x, y = 28, 22
    d = ImageDraw.Draw(img)
    for i, (name, emo) in enumerate(steps):
        w = text_w(name, F_JOUR) + 74
        box = (x, y, x + w, y + 48)
        if i == step:
            g = gradient(w, 48, hexc('#7C4DFF'), hexc('#00B0FF'))
            m = Image.new('L', (w, 48), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, 47), 24, fill=int(255 * a))
            img.paste(g, (x, y), m)
        else:
            d.rounded_rectangle(box, 24, fill=(0, 0, 0, int(110 * a)), outline=(255, 255, 255, int(150 * a)), width=2)
        e = emoji(emo, 30)
        img.alpha_composite(e, (x + 12, y + 9))
        d.text((x + 50, y + 24), name, font=F_JOUR, fill=(255, 255, 255, int(255 * a if i == step else 190 * a)), anchor='lm')
        x += w + 10
        if i < 2:
            d.text((x - 2, y + 24), '›', font=F_HEAD, fill=(255, 255, 255, int(200 * a)), anchor='lm')
            x += 22


_sun_xy = None


def sun_glow(img, f):
    """The 'look' shot of the sun: a clear sun disc, bloom and gentle rays at the sky's brightest spot."""
    global _sun_xy
    if _sun_xy is None:
        a = np.asarray(load('garden', SHOTS['look_sun'][0] + 5).convert('L').resize((192, 108))).astype(np.float32)
        a[90:] = 0
        k = np.unravel_index(np.argmax(a), a.shape)
        _sun_xy = (k[1] * 10 + 5, k[0] * 10 + 5)
    sx, sy = _sun_xy
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(12):
        ang = k * math.pi / 6 + f * 0.004
        p1 = (sx + 60 * math.cos(ang), sy + 60 * math.sin(ang))
        p2 = (sx + 520 * math.cos(ang - 0.03), sy + 520 * math.sin(ang - 0.03))
        p3 = (sx + 520 * math.cos(ang + 0.03), sy + 520 * math.sin(ang + 0.03))
        d.polygon([p1, p2, p3], fill=(255, 240, 200, 30))
    layer = layer.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(layer)
    for r, al in ((260, 40), (160, 70), (90, 120)):
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 236, 170, al))
    layer = layer.filter(ImageFilter.GaussianBlur(30))
    d = ImageDraw.Draw(layer)
    d.ellipse((sx - 42, sy - 42, sx + 42, sy + 42), fill=(255, 252, 235, 255))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.5)))


def word_card(img, f, a, b, sign):
    word, c1, c2, thumb_f, emo = GLOSS[sign]
    if f < a or f > b:
        return
    s = ease_out_back((f - a) / 14) * (1 - ease((f - (b - 8)) / 8))
    cw, ch = 540, 250
    pad = 20
    card = Image.new('RGBA', (cw + 2 * pad, ch + 2 * pad), (0, 0, 0, 0))
    card.alpha_composite(shadow_layer(card.size, lambda d: d.rounded_rectangle((pad, pad + 8, pad + cw, pad + ch + 8), 28, fill=255), 12, 150))
    g = gradient(cw, ch, hexc(c1), hexc(c2))
    m = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), 28, fill=255)
    card.paste(g, (pad, pad), m)
    inner = Image.new('L', (cw - 12, ch - 12), 0)
    ImageDraw.Draw(inner).rounded_rectangle((0, 0, cw - 13, ch - 13), 24, fill=255)
    card.paste(Image.new('RGBA', (cw - 12, ch - 12), (12, 22, 18, 235)), (pad + 6, pad + 6), inner)
    th = load('garden', thumb_f).resize((200, 113), Image.LANCZOS)
    tm = Image.new('L', th.size, 0)
    ImageDraw.Draw(tm).rounded_rectangle((0, 0, 199, 112), 16, fill=255)
    card.paste(th, (pad + 24, pad + 28), tm)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((pad + 24, pad + 28, pad + 223, pad + 140), 16, outline=hexc(c1), width=3)
    d.text((pad + 250, pad + 84), word, font=F_WORD, fill=(255, 255, 255, 255), anchor='lm')
    d.text((pad + 26, pad + 178), 'ISL sign · ISLRTC dictionary', font=F_SMALL, fill=(220, 240, 225, 255))
    d.text((pad + 26, pad + 208), 'DRAFT: not yet checked by an ISL interpreter', font=F_SMALL, fill=(255, 213, 140, 255))
    e = emoji(emo, 54).rotate(10 * math.sin(f * 0.3), resample=Image.BICUBIC, expand=True)
    card.alpha_composite(e, (pad + cw - 80, pad + 12))
    cx, cy = 1225, 330
    paste_scaled(img, card, cx, cy, s)
    if s > 0.6:
        d = ImageDraw.Draw(img)
        for k in range(5):
            ph = f * 0.18 + k * 1.3
            al = int(255 * max(0, math.sin(ph)) * min(1.0, (s - 0.6) / 0.4))
            ang = k * 1.26 + 0.4
            star(d, cx + 315 * math.cos(ang), cy + 150 * math.sin(ang), 9 + 5 * math.sin(ph * 1.3), hexc(c1, al))


def caption(img, f, a, b, txt, emo=None):
    if f < a or f > b:
        return
    al = window(f, a, b, 8)
    layer = make_pill(txt, emo, hexc('#263238', 255), hexc('#37474F', 255), F_CAP, f, 80)
    paste_scaled(img, layer, W - 60 - layer.width / 2, 1010 + 20 * (1 - ease((f - a) / 10)), 1.0, al)


CUT_P0, CUT_P1 = (230, 770), (1700, 640)


def cut_line(img, f, a, b):
    if f < a:
        return
    p = ease((f - a) / (b - a - 10))
    x = CUT_P0[0] + (CUT_P1[0] - CUT_P0[0]) * p
    y = CUT_P0[1] + (CUT_P1[1] - CUT_P0[1]) * p
    d = ImageDraw.Draw(img)
    n = int(40 * p)
    for k in range(n):
        t0, t1 = k / 40, (k + 0.55) / 40
        d.line([(CUT_P0[0] + (CUT_P1[0] - CUT_P0[0]) * t0, CUT_P0[1] + (CUT_P1[1] - CUT_P0[1]) * t0),
                (CUT_P0[0] + (CUT_P1[0] - CUT_P0[0]) * t1, CUT_P0[1] + (CUT_P1[1] - CUT_P0[1]) * t1)],
               fill=(255, 255, 255, 235), width=7)
    e = emoji('✂️', 84).rotate(-8 + 14 * math.sin(f * 0.8), resample=Image.BICUBIC, expand=True)
    img.alpha_composite(e, (int(x - e.width / 2), int(y - e.height / 2)))


def garden_frame(f):
    img = vignette(load('garden', f))
    sh = SHOTS
    if sh['look_sun'][0] <= f <= sh['look_sun'][1]:
        sun_glow(img, f)
    title(img, f)
    step = 1 if f >= sh['look_leaf'][0] else 0
    journey(img, f, step)
    cue(img, f, sh['look_sun'][0] + 2, sh['look_sun'][1], 'LOOK', '👀', hexc('#FF9100'), hexc('#FF4081'))
    cue(img, f, sh['look_leaf'][0] + 2, sh['look_leaf'][1], 'LOOK', '👀', hexc('#FF9100'), hexc('#FF4081'))
    first = {}
    for s in SIGNS:
        if s['sign'] not in first:
            first[s['sign']] = s
            cue(img, f, s['start'] - 12, s['end'] - 20, 'WATCH THE SIGN', '🤟', hexc('#7C4DFF'), hexc('#00B0FF'))
        else:
            word_card(img, f, s['start'] + 4, s['end'] + 26, s['sign'])
    a, b = sh['into_leaf']
    caption(img, f, a + 2, a + 44, 'Let’s look inside a leaf!', '🔍')
    caption(img, f, a + 46, G_N, 'Imagine we cut the leaf.', '✂️')
    cut_line(img, f, a + 46, G_N)
    return img


# ------------------------------------------------------------------ magnifier transition
LENS_C = (960, 560)
_ring = {}


def lens_overlay(img, r, f, badge, badge_t):
    d = ImageDraw.Draw(img)
    cx, cy = LENS_C
    # handle
    hx, hy = cx + r * 0.72, cy + r * 0.72
    d.line([(hx, hy), (hx + r * 0.55, hy + r * 0.55)], fill=(70, 45, 120, 255), width=max(6, int(r * 0.13)))
    d.line([(hx, hy), (hx + r * 0.55, hy + r * 0.55)], fill=(124, 77, 255, 255), width=max(4, int(r * 0.09)))
    # ring: gradient-ish double outline
    for k, col in enumerate(((255, 255, 255, 255), (0, 176, 255, 255), (124, 77, 255, 255))):
        w = 7
        rr = r + k * w
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=w)
    # glass highlight
    hl = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).arc((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), 200, 250, fill=(255, 255, 255, 120), width=max(3, int(r * 0.05)))
    img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(3)))
    if badge:
        s = ease_out_back((f - badge_t) / 10)
        layer = make_pill(badge, '🔬' if '400' in badge else '🔍', hexc('#FF4081'), hexc('#7C4DFF'), F_BADGE, f, 84)
        paste_scaled(img, layer, cx + r * 0.2, cy - r - 70, s)


def magnifier_frame(m):
    """m: 0..MAG-1. Lens appears on the cut leaf, magnifies ×10, ×100, then shows the cell model (×400)
    and opens to full screen."""
    G = load('garden', G_N)
    S = section_backdrop(load('section', m + 1), m)
    r0 = 330
    if m < 56:
        r = r0 * ease_out_back(m / 14)
    else:
        r = r0 + (1400 - r0) * ease((m - 56) / 24)
    if m < 20:
        inner, badge, bt = zoom(G, 2.0, LENS_C[0] / W, LENS_C[1] / H), '×10', 4
    elif m < 40:
        inner, badge, bt = zoom(G, 2.0 + 3.0 * ease((m - 20) / 20), LENS_C[0] / W, LENS_C[1] / H), '×100', 20
    else:
        t = ease((m - 40) / 14)
        z = zoom(G, 5.0 + 2 * t, LENS_C[0] / W, LENS_C[1] / H)
        ss = zoom(S, 1.6 - 0.6 * ease((m - 56) / 24) if m >= 56 else 1.6, 0.45, 0.5)
        inner, badge, bt = Image.blend(z, ss, t), '×400 microscope', 40
    out = vignette(G)
    dark = Image.new('RGBA', out.size, (0, 0, 0, int(120 * ease(m / 14))))
    out.alpha_composite(dark)
    mask = Image.new('L', out.size, 0)
    ImageDraw.Draw(mask).ellipse((LENS_C[0] - r, LENS_C[1] - r, LENS_C[0] + r, LENS_C[1] + r), fill=255)
    out.paste(inner, (0, 0), mask)
    if r < 1300:
        lens_overlay(out, r, m, badge if m < 60 else None, bt)
    journey(out, 999, 2 if m >= 40 else 1)
    return out


# ------------------------------------------------------------------ section overlays
LABELS = [  # name, meaning, colour  (order = order of appearance, top to bottom of the leaf)
    ('Cuticle (wax layer)', 'keeps water in', '#FFD54F'),
    ('Upper epidermis', 'the leaf’s clear skin', '#81D4FA'),
    ('Palisade mesophyll', 'makes most of the food', '#69F0AE'),
    ('Spongy mesophyll', 'cells with air spaces between', '#C6FF00'),
    ('Vein: xylem (water) and phloem (sugars)', 'carries water and food', '#FF8A65'),
    ('Air space', 'gases move here', '#B388FF'),
    ('Lower epidermis', 'the skin underneath', '#40C4FF'),
    ('Stoma (between two guard cells)', 'a tiny door for gases', '#FF4081'),
]
SHORT = {'Vein: xylem (water) and phloem (sugars)': 'Vein: xylem + phloem', 'Stoma (between two guard cells)': 'Stoma + guard cells'}
L_T0 = {n: 100 + i * 50 for i, (n, _, _) in enumerate(LABELS)}
GAS0 = 480
lab1 = sec['labels']['1']
ORDER = sorted([n for n, _, _ in LABELS], key=lambda k: -lab1[k][1])
LAB_Y = dict(zip(ORDER, np.linspace(255, 905, len(ORDER))))


def section_overlay(img, sf, f_global):
    lab = sec['labels'][str(int(clamp(sf, 1, S_N)))]
    P = lambda k: (lab[k][0] * W, (1 - lab[k][1]) * H)
    journey(img, 999, 2)
    ha = ease((sf - 60) / 15)
    if ha:
        layer = make_pill('MAGNIFIED VIEW  ×400', '🔬', hexc('#FF4081'), hexc('#7C4DFF'), F_HEAD, sf, 66)
        img.alpha_composite(layer, (16, 76)) if ha >= 1 else paste_scaled(img, layer, 16 + layer.width / 2, 76 + layer.height / 2, ha)
        d = ImageDraw.Draw(img)
        d.text((46, 182), 'A model of the inside of a leaf (real cells are tiny)', font=F_MEAN, fill=(235, 245, 240, int(255 * ha)))
    # you-are-here inset (the real leaf)
    ia = ease((sf - 70) / 15)
    if ia:
        th = load('garden', G_N - 20).resize((300, 169), Image.LANCZOS)
        tm = Image.new('L', th.size, 0)
        ImageDraw.Draw(tm).rounded_rectangle((0, 0, 299, 168), 18, fill=int(255 * ia))
        img.paste(th, (1590, 22), tm)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((1590, 22, 1889, 190), 18, outline=(255, 255, 255, int(230 * ia)), width=3)
        pulse = 4 * math.sin(sf * 0.25)
        d.rectangle((1725 - 22 - pulse, 106 - 14 - pulse, 1725 + 22 + pulse, 106 + 14 + pulse), outline=hexc('#FF4081', int(255 * ia)), width=4)
        d.text((1740, 212), 'You are here: inside this leaf', font=F_SMALL, fill=(255, 255, 255, int(255 * ia)), anchor='mm')
    # TOP / BOTTOM of the leaf
    ta = ease((sf - 85) / 15)
    if ta:
        d = ImageDraw.Draw(img)
        x, y = P('TOP')
        e = emoji('☀️', 40)
        img.alpha_composite(e, (int(x - 120), int(y - 70)))
        d.text((x - 72, y - 50), 'TOP of the leaf (sunny side)', font=F_MEAN, fill=hexc('#FFE082', int(255 * ta)), anchor='lm')
        x, y = P('BOTTOM')
        d.text((x - 90, y + 34), 'BOTTOM of the leaf', font=F_MEAN, fill=hexc('#80D8FF', int(255 * ta)), anchor='lm')
    # labels, one at a time
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for name, mean, col in LABELS:
        t0 = L_T0[name]
        if sf < t0:
            continue
        active = sf < t0 + 50
        al = 1.0 if active else 0.62
        ax, ay = P(name)
        ty = LAB_Y[name]
        tx = 1330
        grow = ease((sf - t0) / 12)
        # self-drawing leader line
        pts = [(ax, ay), (tx - 110, ty), (tx - 16, ty)]
        segs = [(pts[0], pts[1]), (pts[1], pts[2])]
        L1 = math.dist(*segs[0])
        L2 = math.dist(*segs[1])
        dist = grow * (L1 + L2)
        c = hexc(col, int(255 * al))
        if dist > 0:
            e1 = min(dist / L1, 1.0)
            d.line([pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * e1, pts[0][1] + (pts[1][1] - pts[0][1]) * e1)], fill=c, width=4 if active else 3)
            if dist > L1:
                e2 = (dist - L1) / L2
                d.line([pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * e2, pts[1][1])], fill=c, width=4 if active else 3)
        if active:
            pr = 12 + 10 * (0.5 + 0.5 * math.sin((sf - t0) * 0.35))
            d.ellipse((ax - pr, ay - pr, ax + pr, ay + pr), outline=c, width=5)
            d.ellipse((ax - 7, ay - 7, ax + 7, ay + 7), fill=c)
        else:
            d.ellipse((ax - 6, ay - 6, ax + 6, ay + 6), fill=c)
        s_in = ease_out_back((sf - t0 - 6) / 12)
        if s_in > 0:
            off = 80 * (1 - clamp(s_in))
            nm = SHORT.get(name, name)
            d.text((tx + off, ty - 16), nm, font=F_LAB, fill=c, anchor='lm')
            d.text((tx + off, ty + 18), mean, font=F_MEAN, fill=(255, 255, 255, int(235 * al)), anchor='lm')
    img.alpha_composite(layer)
    # gas exchange: bobbing IN/OUT arrows at the stoma + molecule key
    if sf >= GAS0:
        ga = ease((sf - GAS0) / 15)
        sx, sy = P('Stoma (between two guard cells)')
        bob = 10 * math.sin(sf * 0.25)
        d = ImageDraw.Draw(img)

        def arrow(x, y, up, col, label):
            dy = -1 if up else 1
            y0, y1 = y - dy * 70 + bob * dy, y + dy * 10 + bob * dy
            d.line([(x, y0), (x, y1)], fill=hexc(col, int(255 * ga)), width=12)
            d.polygon([(x - 22, y1), (x + 22, y1), (x, y1 + dy * 30)], fill=hexc(col, int(255 * ga)))
            d.text((x, y0 - dy * 26 if up else y0 - 26), label, font=F_HEAD, fill=hexc(col, int(255 * ga)), anchor='mm')
        arrow(sx - 70, sy + 90, True, '#76FF03', 'IN')
        arrow(sx + 70, sy + 20, False, '#40C4FF', 'OUT')
        # key
        kx, ky = 40, 800
        box = Image.new('RGBA', (720, 230), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((0, 0, 719, 229), 24, fill=(10, 20, 30, int(190 * ga)), outline=(255, 255, 255, int(120 * ga)), width=2)
        img.alpha_composite(box, (kx, ky))
        dd = ImageDraw.Draw(img)

        def atom(x, y, r, c):
            dd.ellipse((x - r, y - r, x + r, y + r), fill=(*c, int(255 * ga)), outline=(255, 255, 255, int(90 * ga)))
        Cc, Oc, Hc = (70, 70, 78), (230, 40, 35), (240, 240, 240)
        y = ky + 50
        atom(kx + 50, y, 13, Oc); atom(kx + 78, y, 14, Cc); atom(kx + 106, y, 13, Oc)
        dd.text((kx + 140, y), 'CO₂ carbon dioxide', font=F_LAB, fill=(255, 255, 255, int(255 * ga)), anchor='lm')
        dd.text((kx + 470, y), 'goes IN', font=F_LAB, fill=hexc('#76FF03', int(255 * ga)), anchor='lm')
        y = ky + 112
        atom(kx + 64, y, 13, Oc); atom(kx + 92, y, 13, Oc)
        dd.text((kx + 140, y), 'O₂ oxygen', font=F_LAB, fill=(255, 255, 255, int(255 * ga)), anchor='lm')
        dd.text((kx + 470, y), 'comes OUT', font=F_LAB, fill=hexc('#40C4FF', int(255 * ga)), anchor='lm')
        y = ky + 172
        atom(kx + 78, y - 5, 13, Oc); atom(kx + 58, y + 9, 8, Hc); atom(kx + 98, y + 9, 8, Hc)
        dd.text((kx + 140, y), 'H₂O water vapour', font=F_LAB, fill=(255, 255, 255, int(255 * ga)), anchor='lm')
        dd.text((kx + 470, y), 'comes OUT', font=F_LAB, fill=hexc('#40C4FF', int(255 * ga)), anchor='lm')
    caption(img, f_global, T_SEC0 + GAS0 - MAG + 15, T_SEC0 + 600 - MAG, 'Carbon dioxide goes IN.', '⬆️')
    caption(img, f_global, T_SEC0 + 604 - MAG, T_SEC0 + S_N - MAG - 4, 'Oxygen and water vapour come OUT.', '⬇️')


def outro_frame(k):
    """Zoom back out: the cell model shrinks into the lens over the real leaf."""
    S = section_backdrop(load('section', S_N), S_N)
    G = vignette(load('garden', G_N))
    r = 1400 - (1400 - 300) * ease(k / 30)
    inner = zoom(S, 1.0 + 0.6 * ease(k / 30), 0.45, 0.5)
    mask = Image.new('L', G.size, 0)
    ImageDraw.Draw(mask).ellipse((LENS_C[0] - r, LENS_C[1] - r, LENS_C[0] + r, LENS_C[1] + r), fill=255)
    G.paste(inner, (0, 0), mask)
    if r < 1300:
        lens_overlay(G, r, k, None, 0)
    journey(G, 999, 1)
    return G


# ------------------------------------------------------------------ main
def frame(f):
    if f <= G_N:
        img = garden_frame(f)
    elif f <= G_N + MAG:
        img = magnifier_frame(f - G_N - 1)
    elif f <= G_N + S_N:
        sf = f - G_N
        img = vignette(section_backdrop(load('section', sf), sf), 0.3)
        section_overlay(img, sf, f)
    else:
        k = f - G_N - S_N
        img = outro_frame(k)
        caption(img, f, G_N + S_N + 28, TOTAL - 4, 'That was inside the leaf!', '🍃')
    k = min(1.0, f / 18, (TOTAL - f + 1) / 20)
    if k < 1:
        img = Image.blend(Image.new('RGBA', img.size, (0, 0, 0, 255)), img, k)
    return img.convert('RGB')


SUBS = [
    (20, 135, 'The Secret Life of Plants: discovering photosynthesis through Indian Sign Language'),
    (SHOTS['look_sun'][0] + 2, SHOTS['look_sun'][1], '[Look: the sun]'),
    (SHOTS['look_leaf'][0] + 2, SHOTS['look_leaf'][1], '[Look: leaves]'),
]
for s in SIGNS:
    SUBS.append((s['start'], s['end'], f"[ISL sign: {GLOSS[s['sign']][0]}]"))
a = SHOTS['into_leaf'][0]
SUBS += [(a + 2, a + 44, 'Let’s look inside a leaf!'), (a + 46, G_N, 'Imagine we cut the leaf.'),
         (G_N + 4, G_N + MAG, '[Magnifying ×10, ×100, ×400]')]
for name, mean, _ in LABELS:
    SUBS.append((G_N + L_T0[name], G_N + L_T0[name] + 49, f'{name}: {mean}'))
SUBS += [(T_SEC0 + GAS0 - MAG + 15, T_SEC0 + 600 - MAG, 'Carbon dioxide goes IN.'),
         (T_SEC0 + 604 - MAG, T_SEC0 + S_N - MAG - 4, 'Oxygen and water vapour come OUT.'),
         (G_N + S_N + 28, TOTAL - 4, 'That was inside the leaf!')]


def ts(fr):
    s = (fr - 1) / FPS
    return f'{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(round((s % 1) * 1000)):03d}'


if __name__ == '__main__':
    if '--preview' in sys.argv:
        outd = os.path.join(ROOT, 'film', 'renders', 'stills')
        for f in map(int, sys.argv[sys.argv.index('--preview') + 1:]):
            frame(f).save(os.path.join(outd, f'comp_{f:04d}.jpg'), quality=90)
            print('preview', f)
        sys.exit()
    os.makedirs(COMP, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    for f in range(1, TOTAL + 1):
        frame(f).save(os.path.join(COMP, f'c_{f:04d}.jpg'), quality=94)
        if f % 100 == 0:
            print('composed', f, '/', TOTAL, flush=True)
    with open(os.path.join(OUT, 'test_scene.srt'), 'w') as fh:
        for i, (a, b, txt) in enumerate(sorted(SUBS), 1):
            fh.write(f'{i}\n{ts(a)} --> {ts(b)}\n{txt}\n\n')
    dur = TOTAL / FPS
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(COMP, 'c_%04d.jpg'),
           '-f', 'lavfi', '-i', f'anoisesrc=color=brown:amplitude=0.5:duration={dur}:seed=7',
           '-filter_complex', f'[1:a]lowpass=f=420,highpass=f=40,volume=0.22,tremolo=f=0.12:d=0.5,afade=t=in:d=2,afade=t=out:st={dur - 2}:d=2[a]',
           '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', os.path.join(OUT, 'test_scene.mp4')]
    subprocess.run(cmd, check=True)
    print('WROTE', os.path.join(OUT, 'test_scene.mp4'), f'{TOTAL} frames, {dur:.1f} s')
