#!/usr/bin/env python3
"""Edit Abhigna's 13 Google Flow clips into one photosynthesis film.

Input : film/assets/flow_clips/shot01..shot13 (copies; the originals in Downloads are untouched)
Output: film/output/FINAL_PHOTOSYNTHESIS_VIDEO.mp4  (1920x1080, 30 fps, H.264 + AAC)
        film/output/FINAL_PHOTOSYNTHESIS_VIDEO.srt  (every on-screen text, with timings)

Usage:
  isl_avatar/.venv/bin/python film/tools/edit_flow_film.py                 # full render
  isl_avatar/.venv/bin/python film/tools/edit_flow_film.py --stills 5 31   # check frames (seconds)
  isl_avatar/.venv/bin/python film/tools/edit_flow_film.py --from 60 --to 80 --out part.mp4

Everything (titles, labels, particles, diagrams, music, sound effects) is drawn or synthesised here,
so the film can be changed by editing the SCENES list below and re-running.

ISL area: the box ISL_ZONE (bottom right) is kept free of titles, labels and graphics so an ISL
signing video or the avatar can be placed there later. No signer is generated here.
"""
import argparse
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[2]
CLIPS = ROOT / "film/assets/flow_clips"
OUTDIR = ROOT / "film/output"
W, H, FPS = 1920, 1080, 30
SR = 48000
ISL_ZONE = (1460, 300, 1900, 1060)          # x0, y0, x1, y1: nothing of ours is drawn here
FONT = "/System/Library/Fonts/Avenir Next.ttc"

# colour code (BGR, 0..1): the same colour always means the same thing
GOLD = np.array([78, 193, 242]) / 255       # sunlight
BLUE = np.array([255, 179, 79]) / 255       # water
GREY = np.array([214, 206, 201]) / 255      # carbon dioxide
CYAN = np.array([255, 243, 191]) / 255      # oxygen
GREEN = np.array([87, 217, 126]) / 255      # chlorophyll
AMBER = np.array([0, 176, 255]) / 255       # glucose
WHITE = np.array([1.0, 1.0, 1.0])


def bgr255(c):
    return tuple(int(round(v * 255)) for v in c)


# ----------------------------------------------------------------------------- easing helpers
def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def env(t, t0, t1, fi=0.7, fo=0.6):
    """0 before t0, fades in, 1, fades out to 0 at t1."""
    if t < t0 or t > t1:
        return 0.0
    return smooth((t - t0) / fi) * smooth((t1 - t) / fo)


def lerp(a, b, x):
    return a + (b - a) * x


# ----------------------------------------------------------------------------- footage
def make_lut():
    x = np.arange(256) / 255.0
    s = x + 0.06 * np.sin(2 * np.pi * x) * (x * (1 - x)) * 4 * 0.5      # gentle S-curve
    s = np.clip(0.012 + s * 0.985, 0, 1)                                   # soft black lift
    b = np.clip(s * 0.975, 0, 1)
    g = np.clip(s * 1.0, 0, 1)
    r = np.clip(s * 1.025 + 0.004, 0, 1)                                   # a touch warmer
    return np.dstack([(c * 255).astype(np.uint8) for c in (b, g, r)])


LUT = make_lut()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = (1 - 0.16 * np.clip(_r - 0.55, 0, 1) ** 1.6 / 0.6)[..., None].astype(np.float32)
# readability shading behind lower-left captions and top-left titles
SHADE_LOW = (0.52 * np.vectorize(smooth)((yy[:, :1] - 600) / 480) *
             (1 - np.vectorize(smooth)((xx[:1, :] - 950) / 800))).astype(np.float32)
SHADE_TOP = (0.48 * (1 - np.vectorize(smooth)(yy[:, :1] / 400)) *
             (1 - np.vectorize(smooth)((xx[:1, :] - 950) / 800))).astype(np.float32)
del yy, xx, _r


class Clip:
    cache = {}

    @classmethod
    def frames(cls, name):
        if name not in cls.cache:
            if len(cls.cache) >= 3:
                cls.cache.pop(next(iter(cls.cache)))
            cap = cv2.VideoCapture(str(CLIPS / f"{name}.mp4"))
            fr = []
            while True:
                ok, f = cap.read()
                if not ok:
                    break
                fr.append(cv2.LUT(f, LUT))
            cls.cache[name] = fr
        return cls.cache[name]

    @classmethod
    def src(cls, name, st):
        """720p frame at source time st (seconds), blending neighbours for slow motion."""
        fr = cls.frames(name)
        p = clamp01(st * 24 / (len(fr) - 1)) * (len(fr) - 1)
        i = int(p)
        a = p - i
        if a < 0.02 or i + 1 >= len(fr):
            return fr[i]
        return cv2.addWeighted(fr[i], 1 - a, fr[i + 1], a, 0)


def place(src, zoom=1.0, cx=640, cy=360):
    """Scale a 720p frame to 1080p with an extra zoom about source point (cx, cy)."""
    k = 1.5 * zoom
    cx = min(max(cx, 640 / zoom), 1280 - 640 / zoom)
    cy = min(max(cy, 360 / zoom), 720 - 360 / zoom)
    M = np.float32([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy]])
    out = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    f = out.astype(np.float32) / 255
    bl = cv2.GaussianBlur(f, (0, 0), 1.1)
    f = np.clip(f + 0.35 * (f - bl), 0, 1)                                  # light sharpening
    return f * VIGNETTE, (k, W / 2 - k * cx, H / 2 - k * cy)


def shot(name, t, speed, z0=1.0, z1=1.0, dur=10, cx=640, cy=360, offset=0.0):
    z = lerp(z0, z1, smooth(t / dur))
    img, M = place(Clip.src(name, offset + t * speed), z, cx, cy)
    return img, M


def mp(M, p):
    """Map a source (1280x720) point into output pixels for the current zoom."""
    k, bx, by = M
    return (k * p[0] + bx, k * p[1] + by)


# ----------------------------------------------------------------------------- text
WEIGHT = {"bold": 0, "demi": 2, "medium": 5, "regular": 7, "heavy": 8}


@lru_cache(None)
def font(size, weight="demi"):
    return ImageFont.truetype(FONT, size, index=WEIGHT[weight])


def tokens(s):
    """'CO_2' -> [('C',0),('O',0),('2',1)]  (underscore makes the following digit a subscript)."""
    out, i = [], 0
    while i < len(s):
        if s[i] == "_" and i + 1 < len(s) and s[i + 1].isdigit():
            out.append((s[i + 1], 1))
            i += 2
        else:
            out.append((s[i], 0))
            i += 1
    return out


def line_width(s, size, weight, track):
    f, fs = font(size, weight), font(int(size * 0.62), weight)
    return sum((fs.getlength(c) + track * 0.6) if sub else (f.getlength(c) + track) for c, sub in tokens(s))


def draw_line(d, x, y, s, size, weight, track, fill):
    f, fs = font(size, weight), font(int(size * 0.62), weight)
    for c, sub in tokens(s):
        if sub:
            d.text((x, y + size * 0.47), c, font=fs, fill=fill)
            x += fs.getlength(c) + track * 0.6
        else:
            d.text((x, y), c, font=f, fill=fill)
            x += f.getlength(c) + track
    return x


def wrap(s, size, weight, track, maxw):
    words, lines, cur = s.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if cur and line_width(t, size, weight, track) > maxw:
            lines.append(cur)
            cur = w_
        else:
            cur = t
    lines.append(cur)
    return lines


STYLES = {
    "hero": dict(size=74, weight="demi", track=3, color=(255, 255, 255), gap=1.12),
    "hero2": dict(size=62, weight="demi", track=3, color=(255, 255, 255), gap=1.14),
    "title": dict(size=56, weight="demi", track=2.5, color=(255, 255, 255), gap=1.14),
    "sub": dict(size=36, weight="medium", track=0.5, color=(236, 242, 236), gap=1.3),
    "big": dict(size=110, weight="demi", track=6, color=(255, 255, 255), gap=1.1),
    "eq": dict(size=46, weight="demi", track=2, color=(255, 255, 255), gap=1.2),
    "chip": dict(size=32, weight="demi", track=1.5, color=(255, 255, 255), gap=1.2),
}


class Sprite:
    def __init__(self, rgba, ox=0, oy=0):
        a = rgba[..., 3:4].astype(np.float32) / 255
        self.rgb = rgba[..., [2, 1, 0]].astype(np.float32) / 255 * a     # premultiplied BGR
        self.a = a[..., 0]
        self.h, self.w = self.a.shape
        self.ox, self.oy = ox, oy                                         # text origin inside sprite


def _shadowed(img, pad):
    a = img.split()[3]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.7)))
    base = Image.new("RGBA", img.size, (0, 0, 0, 0))
    base.alpha_composite(sh, (0, 3))
    base.alpha_composite(img)
    return base


@lru_cache(None)
def text_sprite(lines, maxw=1250):
    """lines: tuple of (text, style[, rgb]). Returns a Sprite with soft shadow."""
    laid = []
    for item in lines:
        text, st = item[0], STYLES[item[1]]
        col = item[2] if len(item) > 2 else st["color"]
        for part in text.split("\n"):
            for ln in wrap(part, st["size"], st["weight"], st["track"], maxw):
                laid.append((ln, st, col))
    pad = 24
    wmax = max(line_width(l, s["size"], s["weight"], s["track"]) for l, s, _ in laid)
    htot = sum(s["size"] * s["gap"] for _, s, _ in laid)
    img = Image.new("RGBA", (int(wmax) + 2 * pad, int(htot) + 2 * pad + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = pad
    for ln, s, col in laid:
        draw_line(d, pad, y, ln, s["size"], s["weight"], s["track"], col + (255,))
        y += s["size"] * s["gap"]
    return Sprite(np.array(_shadowed(img, pad)), pad, pad)


@lru_cache(None)
def chip_sprite(text, color, size=32, dot=True):
    """Rounded label pill with a colour dot (colour = meaning)."""
    st = dict(STYLES["chip"], size=size)
    tw = line_width(text, st["size"], st["weight"], st["track"])
    S = 2                                                                 # supersample
    padx, h = 26, int(size * 1.75)
    dotw = int(size * 0.9) if dot else 0
    w = int(tw + 2 * padx + dotw)
    img = Image.new("RGBA", ((w + 16) * S, (h + 16) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c255 = tuple(int(v * 255) for v in color[::-1])
    d.rounded_rectangle([8 * S, 8 * S, (8 + w) * S, (8 + h) * S], radius=h * S // 2,
                        fill=(14, 22, 18, 196), outline=c255 + (235,), width=3 * S)
    if dot:
        r = size * 0.27 * S
        cx, cy = (8 + padx + size * 0.3) * S, (8 + h / 2) * S
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c255 + (255,))
    img = img.resize((w + 16, h + 16), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    draw_line(d, 8 + padx + dotw, 8 + (h - size * 1.36) / 2, text, size, st["weight"], st["track"], (255, 255, 255, 255))
    return Sprite(np.array(_shadowed(img, 8)), 8, 8)


SPRITE_BOXES = []          # (x0, y0, x1, y1, label) for the ISL-zone check


def blit(img, sp, x, y, op=1.0, tag=""):
    x, y = int(round(x - sp.ox)), int(round(y - sp.oy))
    if op <= 0.003:
        return
    SPRITE_BOXES.append((x + sp.ox, y + sp.oy, x + sp.w - sp.ox, y + sp.h - sp.oy, tag))
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + sp.w, W), min(y + sp.h, H)
    if x1 <= x0 or y1 <= y0:
        return
    a = sp.a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + sp.rgb[y0 - y:y1 - y, x0 - x:x1 - x] * op


def caption(img, t, t0, t1, title, sub=None, where="low", hero=False, sub_style="sub"):
    """Documentary lower-third (or top-left) caption with a gold accent bar that draws in."""
    op = env(t, t0, t1, 0.8, 0.6)
    if op <= 0:
        return
    lines = ((title, "hero" if hero else "title"),) + (((sub, sub_style),) if sub else ())
    sp = text_sprite(lines, 1330)
    shade = SHADE_LOW if where == "low" else SHADE_TOP
    img *= 1 - shade[..., None] * op
    rise = (1 - smooth((t - t0) / 0.9)) * 22
    x = 110
    th = sp.h - 2 * sp.oy - 20
    y = (1012 - th if where == "low" else 92) + rise
    bar = smooth((t - t0 - 0.15) / 0.8)
    by = int(y - 16)
    bw = int(90 * bar)
    if bw > 1:
        img[by:by + 6, x + 2:x + 2 + bw] = img[by:by + 6, x + 2:x + 2 + bw] * (1 - op) + GOLD * op
    blit(img, sp, x, y, op, title)


# ----------------------------------------------------------------------------- vector layer
class Layer:
    """Full-frame drawing layer: colour + alpha, composited with optional glow."""

    def __init__(self):
        self.c = np.zeros((H, W, 3), np.uint8)
        self.a = np.zeros((H, W), np.uint8)

    def circle(self, p, r, col, a=1.0, fill=True, th=2):
        p = (int(round(p[0] * 4)), int(round(p[1] * 4)))
        cv2.circle(self.c, p, int(r * 4), bgr255(col), -1 if fill else th, cv2.LINE_AA, 2)
        cv2.circle(self.a, p, int(r * 4), int(255 * a), -1 if fill else th, cv2.LINE_AA, 2)

    def line(self, p, q, col, th=3, a=1.0):
        P = (int(p[0] * 4), int(p[1] * 4))
        Q = (int(q[0] * 4), int(q[1] * 4))
        cv2.line(self.c, P, Q, bgr255(col), th, cv2.LINE_AA, 2)
        cv2.line(self.a, P, Q, int(255 * a), th, cv2.LINE_AA, 2)

    def poly(self, pts, col, a=1.0):
        P = (np.array(pts) * 4).astype(np.int32)
        cv2.fillPoly(self.c, [P], bgr255(col), cv2.LINE_AA, 2)
        cv2.fillPoly(self.a, [P], int(255 * a), cv2.LINE_AA, 2)

    def comp(self, img, op=1.0, glow=0.0, glow_sigma=10):
        a = self.a.astype(np.float32)[..., None] / 255 * op
        c = self.c.astype(np.float32) / 255
        if glow > 0:
            small = cv2.resize(self.a, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            small_c = cv2.resize(self.c, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            g = cv2.GaussianBlur(small[..., None] * small_c, (0, 0), glow_sigma / 4)
            g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
            img += g * glow * op
        img[:] = img * (1 - a) + c * a


def arrow(L, p, q, col, prog=1.0, th=4, head=18, a=1.0):
    """Arrow from p to q that grows with prog (0..1)."""
    if prog <= 0:
        return
    q2 = (lerp(p[0], q[0], prog), lerp(p[1], q[1], prog))
    L.line(p, q2, col, th, a)
    ang = math.atan2(q2[1] - p[1], q2[0] - p[0])
    for s in (-1, 1):
        L.line(q2, (q2[0] - head * math.cos(ang + s * 0.5), q2[1] - head * math.sin(ang + s * 0.5)), col, th, a)


def pointer(img, t, t0, t1, text, color, at, target):
    """Label chip at 'at' with a line that draws out to 'target' (a ring marks the target)."""
    op = env(t, t0, t1, 0.6, 0.5)
    if op <= 0:
        return
    sp = chip_sprite(text, tuple(color))
    L = Layer()
    prog = smooth((t - t0 - 0.3) / 0.8)
    start = (at[0] + (sp.w - 2 * sp.ox) / 2, at[1] + (sp.h - 2 * sp.oy) / 2)
    end = (lerp(start[0], target[0], prog), lerp(start[1], target[1], prog))
    L.line(start, end, WHITE, 3, 0.9)
    if prog > 0.95:
        r = 16 + 3 * math.sin(t * 4)
        L.circle(target, r, color, 0.95, fill=False, th=3)
        L.circle(target, 4, WHITE, 0.95)
    L.comp(img, op, glow=0.4)
    blit(img, sp, at[0], at[1], op, text)


def stream(L, t, n, path, speed, col, rmin, rmax, seed, a=1.0, jitter=10.0, t0=0.0):
    """n particles flowing along a polyline path (list of points), deterministic in t."""
    rng = np.random.default_rng(seed)
    ph, rr, jx, jy, sp = rng.random(n), rng.uniform(rmin, rmax, n), rng.normal(0, 1, n), rng.normal(0, 1, n), rng.uniform(0.8, 1.2, n)
    P = np.array(path, np.float32)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    for i in range(n):
        e_i = (t - t0) * speed * sp[i]
        u = (ph[i] + e_i) % 1.0
        if e_i < 1.0 and u > e_i:          # the stream grows out from its source first
            continue
        d = u * cum[-1]
        j = np.searchsorted(cum, d) - 1
        j = min(max(j, 0), len(seg) - 1)
        f = (d - cum[j]) / max(seg[j], 1e-6)
        p = P[j] + (P[j + 1] - P[j]) * f
        wob = math.sin(t * 2.3 + i) * 0.5
        fade = smooth(u / 0.12) * smooth((1 - u) / 0.15)
        L.circle((p[0] + jx[i] * jitter + wob * jitter * 0.3, p[1] + jy[i] * jitter), rr[i], col, a * fade)


def light_rays(img, sun, toward, t, strength):
    """Soft animated golden rays from the sun towards a point."""
    if strength <= 0:
        return
    s = 4
    lay = np.zeros((H // s, W // s), np.float32)
    base = math.atan2(toward[1] - sun[1], toward[0] - sun[0])
    for i in range(9):
        ang = base + (i - 4) * 0.075 + 0.02 * math.sin(t * 0.7 + i * 1.7)
        width = 0.018 + 0.01 * (i % 3)
        length = 1500
        p0 = (sun[0] / s, sun[1] / s)
        pa = (p0[0] + length / s * math.cos(ang - width), p0[1] + length / s * math.sin(ang - width))
        pb = (p0[0] + length / s * math.cos(ang + width), p0[1] + length / s * math.sin(ang + width))
        inten = 0.45 + 0.35 * math.sin(t * 1.1 + i * 2.1)
        cv2.fillPoly(lay, [np.array([p0, pa, pb], np.int32)], inten)
    lay = cv2.GaussianBlur(lay, (0, 0), 6)
    yy, xx = np.mgrid[0:H // s, 0:W // s]
    fall = np.exp(-np.hypot(xx - sun[0] / s, yy - sun[1] / s) / (420 / s))
    lay = cv2.resize(lay * fall, (W, H))
    img += lay[..., None] * GOLD * strength * 0.55


def light_leak(img, p, strength):
    """Warm light-leak wash sweeping across the frame (transition)."""
    if strength <= 0:
        return
    s = 8
    yy, xx = np.mgrid[0:H // s, 0:W // s].astype(np.float32)
    cx = lerp(-200, W + 200, p) / s
    g = np.exp(-(((xx - cx) / (700 / s)) ** 2 + ((yy - H / s * 0.35) / (520 / s)) ** 2))
    g = cv2.resize(g, (W, H))[..., None]
    col = np.array([90, 170, 255]) / 255
    img += g * col * strength


# ----------------------------------------------------------------------------- scenes
# Each scene: name, dur (s), tin (transition length into it), ttype, render(t)->image,
# texts [(t0, t1, text)] for the SRT, sfx [(t, kind)], tags for the audio bed.
SCENES = []


def scene(name, dur, tin=1.2, ttype="dissolve", texts=(), sfx=(), bed=()):
    def deco(fn):
        SCENES.append(dict(name=name, dur=dur, tin=tin, ttype=ttype, render=fn,
                           texts=list(texts), sfx=list(sfx), bed=set(bed)))
        return fn
    return deco


# 1 INTRO: meet the plant ---------------------------------------------------------------
T1 = "HOW DO PLANTS MAKE\nTHEIR OWN FOOD?"


@scene("01 Intro (shot01)", 10.0, tin=1.4, ttype="fade_black",
       texts=[(1.6, 9.0, "HOW DO PLANTS MAKE THEIR OWN FOOD?")], bed=("garden", "birds"))
def s01(t):
    img, M = shot("shot01_plant_intro", t, 0.8, 1.0, 1.04, 10)
    caption(img, t, 1.6, 9.0, T1, where="top", hero=True)
    return img


@scene("02 Meet the plant (shot02)", 9.5, tin=1.3,
       texts=[(1.6, 8.0, "MEET OUR PLANT | Like us, a plant needs food to live and grow.")], bed=("garden", "birds"))
def s02(t):
    img, M = shot("shot02_plant", t, 0.8, 1.0, 1.03, 9.5)
    caption(img, t, 1.6, 8.0, "MEET OUR PLANT", "Like us, a plant needs food to live and grow.")
    return img


# 2 THE SUN ---------------------------------------------------------------------------------
@scene("03 The sun (shot03)", 10.0, tin=1.6, ttype="leak",
       texts=[(1.8, 9.0, "SUNLIGHT – THE ENERGY SOURCE | The leaf catches light from the sun.")], bed=("garden", "birds"))
def s03(t):
    img, M = shot("shot03_sun", t, 0.8, 1.0, 1.05, 10, cx=600, cy=300)
    sun = mp(M, (787, 318))
    leaf = mp(M, (300, 260))
    light_rays(img, sun, leaf, t, env(t, 0.6, 9.6, 1.6, 1.0))
    caption(img, t, 1.8, 9.0, "SUNLIGHT – THE ENERGY SOURCE", "The leaf catches light from the sun.")
    pointer(img, t, 3.0, 8.6, "SUN", GOLD, (sun[0] - 70, sun[1] - 230), (sun[0], sun[1] - 18))
    return img


# 3 THE SOIL --------------------------------------------------------------------------------
@scene("04 The soil (shot04)", 10.0, tin=1.2,
       texts=[(1.6, 9.0, "PLANTS ABSORB WATER FROM THE SOIL | Roots spread through the soil to find water.")],
       bed=("garden", "water_soft"))
def s04(t):
    img, M = shot("shot04_soil", t, 0.8, 1.0, 1.1, 10, cx=640, cy=430)
    # soft spotlight on the root system
    k = env(t, 2.5, 10.5, 2.0, 0.5)
    if k > 0:
        c = mp(M, (640, 560))
        s = 8
        yy, xx = np.mgrid[0:H // s, 0:W // s].astype(np.float32)
        g = np.exp(-(((xx - c[0] / s) / (560 / s)) ** 2 + ((yy - c[1] / s) / (300 / s)) ** 2))
        g = cv2.resize(g, (W, H))[..., None]
        img *= 1 - 0.22 * k * (1 - g)
        img += 0.05 * k * g * np.array([0.8, 0.95, 1.0])
    caption(img, t, 1.6, 9.0, "PLANTS ABSORB WATER FROM THE SOIL", "Roots spread through the soil to find water.")
    pointer(img, t, 4.5, 8.8, "ROOTS", WHITE * 0.95, (230, 300), mp(M, (560, 600)))
    return img


# 4 WATER TRAVELS UP -------------------------------------------------------------------------
@scene("05 Water travels up (shot05)", 10.0, tin=1.0,
       texts=[(1.4, 9.0, "WATER (H₂O) – ABSORBED BY ROOTS | Water travels up the stem to the leaves.")],
       bed=("water",))
def s05(t):
    img, M = shot("shot05_water", t, 0.8, 1.0, 1.02, 10)
    st = t * 0.8
    L = Layer()
    a = env(st, 2.0, 6.2, 0.6, 0.8)
    if a > 0:
        x = mp(M, (587, 0))[0]
        stream(L, t, 46, [(x, 1080), (x, -20)], 0.45, BLUE * 1.1, 3, 6.5, 5, a, jitter=9)
        arrow(L, (x - 240, 840), (x - 240, 300), WHITE, smooth((st - 2.2) / 1.2), th=6, head=26, a=0.95 * a)
    L.comp(img, 1.0, glow=1.2)
    if a > 0:
        x = mp(M, (587, 0))[0]
        blit(img, chip_sprite("WATER GOES UP", tuple(BLUE)), x - 470, 210, a * smooth((st - 2.6) / 0.6), "WATER GOES UP")
    caption(img, t, 1.4, 9.0, "WATER (H_2O) – ABSORBED BY ROOTS", "Water travels up the stem to the leaves.")
    return img


# 5 THE LEAF --------------------------------------------------------------------------------
@scene("06 The leaf (shot06)", 9.0, tin=1.3, ttype="zoom",
       texts=[(1.5, 7.8, "THE LEAF – THE FOOD FACTORY | Plants make their food inside their leaves.")], bed=("micro",))
def s06(t):
    img, M = shot("shot06_leaf", t, 0.85, 1.0, 1.12, 9.0)
    caption(img, t, 1.5, 7.8, "THE LEAF – THE FOOD FACTORY", "Plants make their food inside their leaves.")
    return img


# 6 CHLOROPHYLL -------------------------------------------------------------------------------
CHL = [(467, 227), (720, 333), (907, 440), (587, 560), (840, 250), (380, 420)]


@scene("07 Chlorophyll (shot07)", 9.4, tin=1.2,
       texts=[(1.5, 8.6, "CHLOROPHYLL – THE GREEN PIGMENT | Chlorophyll in the chloroplasts catches sunlight."),
              (3.4, 8.4, "Label: CHLOROPLASTS")], bed=("micro",))
def s07(t):
    img, M = shot("shot07_chlorophyll", t, 0.85, 1.0, 1.04, 9.4)
    L = Layer()
    for i, p in enumerate(CHL):
        q = mp(M, p)
        pulse = 0.5 + 0.5 * math.sin(t * 2.2 + i * 1.3)
        L.circle(q, 26 + 6 * pulse, GREEN, 0.25 + 0.25 * pulse)
    L.comp(img, env(t, 2.0, 9.0, 1.2, 0.8), glow=1.6, glow_sigma=18)
    caption(img, t, 1.5, 8.6, "CHLOROPHYLL – THE GREEN PIGMENT", "Chlorophyll in the chloroplasts catches sunlight.")
    pointer(img, t, 3.4, 8.4, "CHLOROPLASTS", GREEN, (150, 150), mp(M, CHL[0]))
    return img


# 7 CARBON DIOXIDE ENTERS ---------------------------------------------------------------------
@scene("08 Carbon dioxide enters (shot08)", 9.4, tin=1.0,
       texts=[(3.4, 8.8, "CARBON DIOXIDE (CO₂) ENTERS THE LEAF | It comes in from the air through tiny pores."),
              (4.0, 8.6, "Label: STOMATA (tiny pores)")], bed=("micro",))
def s08(t):
    img, M = shot("shot08_co2", t, 0.85, 1.0, 1.0, 9.4)
    L = Layer()
    a = env(t, 3.6, 9.0, 0.8, 0.6)
    if a > 0:
        pore = mp(M, (427, 347))
        pore2 = mp(M, (867, 347))
        stream(L, t, 22, [(-40, pore[1] - 120), (pore[0] - 200, pore[1] - 40), pore], 0.32, GREY, 5, 9, 11, a * 0.95, jitter=16, t0=3.6)
        stream(L, t, 18, [(pore2[0] + 30, -40), (pore2[0] + 10, pore2[1] - 160), pore2], 0.3, GREY, 5, 9, 12, a * 0.95, jitter=16, t0=3.6)
    L.comp(img, 1.0, glow=0.5)
    if a > 0:
        blit(img, chip_sprite("CO_2", tuple(GREY), 28, dot=True), 120, 300, a, "CO2 tag")
    caption(img, t, 3.4, 8.8, "CARBON DIOXIDE (CO_2) ENTERS THE LEAF", "It comes in from the air through tiny pores.")
    pointer(img, t, 4.0, 8.6, "STOMATA (tiny pores)", WHITE * 0.95, (520, 120), mp(M, (427, 347)))
    return img


# 8 MAKING FOOD (footage, then the diagram) ---------------------------------------------------
@scene("09 Making food (shot09)", 10.0, tin=1.0,
       texts=[(0.8, 9.2, "PHOTOSYNTHESIS | Inside the leaf, the plant makes its own food.")], sfx=[(4.3, "shimmer")], bed=("micro", "magic"))
def s09(t):
    img, M = shot("shot09_making_food", t, 0.8, 1.0, 1.04, 10)
    caption(img, t, 0.8, 9.2, "PHOTOSYNTHESIS", "Inside the leaf, the plant makes its own food.", where="top", hero=True)
    # no glucose label here: in this clip the sugar appears at the pore, but it is really made in the
    # chloroplasts, which the next (diagram) scene shows
    return img


@lru_cache(None)
def frozen(name, st, blur, dark):
    f = Clip.src(name, st).astype(np.float32) / 255
    f = cv2.GaussianBlur(f, (0, 0), blur)
    return np.clip(f * dark, 0, 1)


@lru_cache(None)
def chloroplast_sprite():
    """The diagram's leaf (17 Dec 2026: a leaf shape instead of a chloroplast oval, same box, so the
    streams still meet its edges): pointed tip on the right (where glucose leaves), stalk on the left,
    midrib, side veins and a few small chloroplasts inside, where the food is made."""
    S = 2
    w, h = 520, 330
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def bez(p0, p1, p2, p3, n=60):
        return [((1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u * u * p2[0] + u ** 3 * p3[0],
                 (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u * u * p2[1] + u ** 3 * p3[1])
                for u in (i / n for i in range(n + 1))]
    base, tip = (58, 168), (506, 158)
    upper = bez(base, (95, 40), (330, -10), tip)
    lower = bez(tip, (340, 330), (110, 300), base)
    sc = lambda pts: [(x * S, y * S) for x, y in pts]
    # stalk
    d.line(sc([(8, 214), (34, 192), (base[0] + 4, base[1])]), fill=(70, 130, 50, 255), width=9 * S, joint="curve")
    # blade: dark rim, lighter upper half
    d.polygon(sc(upper + lower[1:]), fill=(48, 128, 52, 240), outline=(160, 232, 140, 255), width=5 * S)
    mid = [(x, y) for x, y in bez(base, (200, 150), (360, 150), tip)]
    d.polygon(sc(upper + mid[::-1]), fill=(66, 156, 62, 235))
    # chloroplasts (small, inside the leaf)
    for cx, cy in [(150, 120), (240, 95), (330, 110), (410, 135), (175, 215), (265, 235), (355, 215), (430, 185)]:
        d.ellipse([(cx - 17) * S, (cy - 8) * S, (cx + 17) * S, (cy + 8) * S], fill=(30, 92, 36, 220), outline=(110, 190, 100, 200), width=2 * S)
    # midrib and side veins
    d.line(sc(mid), fill=(200, 240, 170, 255), width=5 * S, joint="curve")
    for k, ux in enumerate([0.18, 0.32, 0.46, 0.60, 0.74]):
        x0, y0 = mid[int(ux * 60)]
        for sgn in (-1, 1):
            L = 92 - k * 12
            d.line(sc(bez((x0, y0), (x0 + 0.35 * L, y0 + sgn * 0.45 * L), (x0 + 0.7 * L, y0 + sgn * 0.75 * L), (x0 + L, y0 + sgn * 0.85 * L), 20)),
                   fill=(180, 228, 150, 230), width=3 * S, joint="curve")
    img = img.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    return Sprite(np.array(img), 0, 0)


@lru_cache(None)
def sun_sprite():
    S = 2
    r = 70
    img = Image.new("RGBA", (300 * S, 300 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = 150 * S
    for i in range(12):
        a = i * math.pi / 6
        d.line([(c + 92 * S * math.cos(a), c + 92 * S * math.sin(a)), (c + 128 * S * math.cos(a), c + 128 * S * math.sin(a))],
               fill=(255, 205, 90, 255), width=9 * S)
    d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], fill=(255, 196, 70, 255))
    img = img.resize((300, 300), Image.LANCZOS)
    return Sprite(np.array(img), 150, 150)


def hexagon(L, c, r, col, a):
    pts = [(c[0] + r * math.cos(math.pi / 6 + i * math.pi / 3), c[1] + r * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)]
    L.poly(pts, col, a)
    inner = [(c[0] + 0.55 * r * math.cos(math.pi / 6 + i * math.pi / 3), c[1] + 0.55 * r * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)]
    L.poly(inner, np.minimum(col * 1.25, 1), a)


DIAG_TXT = [
    (1.2, 14.2, "Label: SUNLIGHT – light energy"),
    (2.4, 14.2, "Label: WATER (H₂O)"),
    (3.6, 14.2, "Label: CARBON DIOXIDE (CO₂)"),
    (5.4, 14.2, "Label: GLUCOSE – FOOD"),
    (6.8, 14.2, "Label: OXYGEN (O₂)"),
    (8.6, 14.4, "SUNLIGHT + WATER + CARBON DIOXIDE → GLUCOSE + OXYGEN | Sunlight gives the energy to join water and carbon dioxide."),
]


@scene("10 How it works: diagram", 15.0, tin=1.3,
       texts=[(0.6, 14.4, "PHOTOSYNTHESIS")] + DIAG_TXT, sfx=[(5.4, "shimmer"), (6.8, "bubbles"), (8.6, "chime")],
       bed=("micro", "magic"))
def s10(t):
    z = lerp(1.04, 1.12, t / 15)
    bg = frozen("shot09_making_food", 7.9, 9, 0.42)
    k = 1.5 * z
    Mb = np.float32([[k, 0, W / 2 - k * 640], [0, k, H / 2 - k * 360]])
    img = cv2.warpAffine(bg, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * VIGNETTE
    C = (700, 470)                                   # leaf centre (chloroplasts inside it)
    cs = chloroplast_sprite()
    breath = 1 + 0.015 * math.sin(t * 2)
    blit(img, cs, C[0] - cs.w / 2, C[1] - cs.h / 2, env(t, 0.3, 15.5, 1.0, 0.5) * 0.95, "chloroplast")
    L = Layer()
    on = lambda t0: env(t, t0, 14.4, 0.8, 0.6)
    # inputs
    sun = (1010, 205)
    if on(1.2):
        stream(L, t, 26, [(sun[0] - 60, sun[1] + 60), (C[0] + 60, C[1] - 120)], 0.55, GOLD, 4, 7, 21, on(1.2), jitter=14, t0=1.2)
    if on(2.4):
        stream(L, t, 26, [(130, 760), (330, 680), (C[0] - 140, C[1] + 85)], 0.4, BLUE, 4, 7, 22, on(2.4), jitter=12, t0=2.4)
    if on(3.6):
        stream(L, t, 26, [(-20, 330), (260, 380), (C[0] - 230, C[1] - 10)], 0.4, GREY, 5, 8, 23, on(3.6), jitter=14, t0=3.6)
    # outputs
    g = on(5.4)
    if g:
        for i, (dx, dy) in enumerate([(0, 0), (52, -30), (52, 30), (104, 0), (-4, 60), (100, -60)]):
            grow = smooth((t - 5.4 - i * 0.25) / 0.6)
            if grow > 0:
                hexagon(L, (1105 + dx * 1.3, 470 + dy * 1.3), 34 * grow, AMBER, g)
        arrow(L, (C[0] + 262, C[1]), (1050, 470), AMBER, smooth((t - 5.0) / 0.6), th=5, head=20, a=g)
    o = on(6.8)
    if o:
        stream(L, t, 22, [(C[0] + 180, C[1] + 90), (1120, 650), (1380, 610)], 0.35, CYAN, 6, 11, 24, o, jitter=16, t0=6.8)
    L.comp(img, 1.0, glow=1.3, glow_sigma=14)
    for i in range(4):                                # bubble rims for oxygen
        pass
    blit(img, sun_sprite(), sun[0], sun[1], on(1.0), "sun icon")
    blit(img, chip_sprite("SUNLIGHT – light energy", tuple(GOLD)), 1140, 180, on(1.2), "SUNLIGHT")
    blit(img, chip_sprite("WATER (H_2O)", tuple(BLUE)), 110, 590, on(2.4), "WATER")
    blit(img, chip_sprite("CARBON DIOXIDE (CO_2)", tuple(GREY)), 90, 255, on(3.6), "CO2")
    blit(img, chip_sprite("GLUCOSE – FOOD", tuple(AMBER)), 1030, 318, on(5.4), "GLUCOSE")
    blit(img, chip_sprite("OXYGEN (O_2)", tuple(CYAN)), 1140, 655, on(6.8), "OXYGEN")
    caption(img, t, 0.6, 14.4, "PHOTOSYNTHESIS", where="top", hero=True)
    # the word equation
    e = on(8.6)
    if e:
        img *= 1 - 0.75 * e * SHADE_LOW[..., None] / 0.52
        parts = [("SUNLIGHT", (255, 205, 90)), ("+", None), ("WATER", (130, 190, 255)), ("+", None), ("CARBON DIOXIDE", (220, 224, 230))]
        sps = [text_sprite(((txt, "eq") + ((col,) if col else ()),)) for txt, col in parts]
        gap = 24
        wtot = sum(sp.w - 2 * sp.ox for sp in sps) + gap * (len(sps) - 1)
        x, y0 = 720 - wtot / 2, 742
        for sp, (txt, _) in zip(sps, parts):
            blit(img, sp, x, y0, e, "eq " + txt)
            x += sp.w - 2 * sp.ox + gap
        L2 = Layer()
        arrow(L2, (720, y0 + 72), (720, y0 + 124), WHITE, smooth((t - 9.0) / 0.5), th=5, head=16)
        L2.comp(img, e)
        e2 = env(t, 9.4, 14.4, 0.7, 0.6)
        eq2 = text_sprite((("GLUCOSE  +  OXYGEN", "eq", (255, 190, 60)),))
        blit(img, eq2, 720 - (eq2.w - 2 * eq2.ox) / 2, y0 + 136, e2, "eq2")
        note = text_sprite((("Sunlight gives the energy to join water and carbon dioxide.", "sub"),))
        blit(img, note, 720 - (note.w - 2 * note.ox) / 2, y0 + 222, env(t, 10.2, 14.4, 0.8, 0.6), "note")
    return img


# 9 OXYGEN IS RELEASED ------------------------------------------------------------------------
@scene("11 Oxygen is released (shot10)", 10.0, tin=1.4, ttype="zoomout",
       texts=[(1.6, 9.0, "OXYGEN (O₂) IS RELEASED INTO THE AIR | People and animals breathe this oxygen.")],
       sfx=[(2.5, "bubbles")], bed=("garden", "birds"))
def s11(t):
    zin = lerp(1.35, 1.0, smooth(t / 2.6))
    img, M = place(Clip.src("shot10_oxygen", t * 0.8), zin * lerp(1.0, 1.02, t / 10), 640, 300)
    L = Layer()
    a = env(t, 1.2, 9.4, 1.0, 0.8)
    if a > 0:
        rng = np.random.default_rng(7)
        for i in range(34):
            x0 = rng.uniform(470, 900)
            y0 = rng.uniform(220, 330)
            ph = rng.random()
            v = rng.uniform(70, 120)
            life = ((t * 0.45 + ph) % 1.0)
            p = mp(M, (x0 + 14 * math.sin(t * 1.5 + i), y0 - life * v * 3.2))
            fade = smooth(life / 0.15) * smooth((1 - life) / 0.3)
            r = rng.uniform(4, 8)
            L.circle(p, r, CYAN, 0.35 * a * fade)
            L.circle(p, r, WHITE, 0.85 * a * fade, fill=False, th=2)
    L.comp(img, 1.0, glow=0.5)
    blit(img, chip_sprite("O_2", tuple(CYAN), 28), mp(M, (820, 120))[0], mp(M, (820, 120))[1], env(t, 2.4, 8.8, 0.6, 0.6), "O2 tag")
    caption(img, t, 1.6, 9.0, "OXYGEN (O_2) IS RELEASED INTO THE AIR", "People and animals breathe this oxygen.")
    return img


# 10 THE PLANT GROWS ---------------------------------------------------------------------------
@scene("12 The plant grows (shot11)", 10.0, tin=1.3,
       texts=[(1.6, 9.0, "THE PLANT USES GLUCOSE FOR ENERGY AND GROWTH | Day by day, it grows tall and blooms.")],
       bed=("garden", "birds"))
def s12(t):
    img, M = shot("shot11_growing", t, 0.8, 1.0, 1.03, 10)
    caption(img, t, 1.6, 9.0, "THE PLANT USES GLUCOSE FOR ENERGY AND GROWTH", "Day by day, it grows tall and blooms.")
    return img


# 11 EXPERIMENT: LIGHT VS DARK ------------------------------------------------------------------
@scene("13 Experiment: light vs dark (shot12)", 10.7, tin=1.3,
       texts=[(0.9, 10.0, "Labels: WITH SUNLIGHT | WITHOUT SUNLIGHT"),
              (5.0, 10.0, "Labels: Green and healthy | Pale and weak"),
              (5.6, 10.0, "NO LIGHT, NO FOOD | In the dark, the plant cannot make enough food.")],
       bed=("indoor",))
def s13(t):
    img, M = shot("shot12_experiment", t, 0.75, 1.0, 1.0, 10.7)
    a = env(t, 0.9, 10.0, 0.7, 0.6)
    l = chip_sprite("WITH SUNLIGHT", tuple(GOLD), 36)
    r = chip_sprite("WITHOUT SUNLIGHT", tuple(GREY * 0.7), 36)
    blit(img, l, 480 - (l.w - 2 * l.ox) / 2, 60, a, "WITH SUNLIGHT")
    blit(img, r, 1440 - (r.w - 2 * r.ox) / 2, 60, a, "WITHOUT SUNLIGHT")
    b = env(t, 5.0, 10.0, 0.7, 0.6)
    l2 = chip_sprite("Green and healthy", tuple(GREEN), 28, dot=False)
    r2 = chip_sprite("Pale and weak", tuple(np.array([120, 200, 220]) / 255), 28, dot=False)
    blit(img, l2, 480 - (l2.w - 2 * l2.ox) / 2, 150, b, "Green and healthy")
    blit(img, r2, 1440 - (r2.w - 2 * r2.ox) / 2, 150, b, "Pale and weak")
    caption(img, t, 5.6, 10.0, "NO LIGHT, NO FOOD", "In the dark, the plant cannot make enough food.")
    return img


# 12 RECAP ---------------------------------------------------------------------------------------
RECAP = [
    [("SUNLIGHT", GOLD), ("LEAF", GREEN)],
    [("WATER (H_2O)", BLUE), ("ROOTS", WHITE * 0.9), ("STEM", WHITE * 0.9), ("LEAVES", GREEN)],
    [("CARBON DIOXIDE (CO_2)", GREY), ("STOMATA", WHITE * 0.9), ("LEAF", GREEN)],
    [("PHOTOSYNTHESIS", GREEN), ("GLUCOSE + OXYGEN", AMBER)],
]


@scene("14 Recap", 17.0, tin=1.3,
       texts=[(0.6, 16.0, "RECAP | How a plant makes its food")] +
             [(1.6 + 2.8 * i, 16.0, " → ".join(c[0].replace("_2", "₂") for c in row)) for i, row in enumerate(RECAP)],
       sfx=[(1.6 + 2.8 * i, "tick") for i in range(4)], bed=("garden",))
def s14(t):
    bg = frozen("shot13_sunflower", 0.0, 10, 0.5)
    z = lerp(1.06, 1.1, t / 17)
    k = 1.5 * z
    Mb = np.float32([[k, 0, W / 2 - k * 640], [0, k, H / 2 - k * 300]])
    img = cv2.warpAffine(bg, Mb, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * VIGNETTE
    caption(img, t, 0.6, 16.0, "RECAP", "How a plant makes its food", where="top", hero=True)
    L = Layer()
    sprites = []
    for i, row in enumerate(RECAP):
        t0 = 1.6 + 2.8 * i
        y = 330 + i * 160
        x = 110
        for j, (txt, col) in enumerate(row):
            tj = t0 + j * 0.45
            sp = chip_sprite(txt, tuple(col), 34)
            op = env(t, tj, 16.0, 0.5, 0.6)
            sprites.append((sp, x, y, op, txt))
            wj = sp.w - 2 * sp.ox
            if j < len(row) - 1:
                ax = x + wj + 14
                arrow(L, (ax, y + 30), (ax + 58, y + 30), WHITE, smooth((t - tj - 0.25) / 0.35), th=4, head=14, a=env(t, tj, 16.0, 0.3, 0.6))
            x += wj + 86
    L.comp(img, 1.0)
    for sp, x, y, op, txt in sprites:
        blit(img, sp, x, y, op, txt)
    return img


# 13 ENDING ---------------------------------------------------------------------------------------
@scene("15 Ending (shot13)", 15.5, tin=1.8, ttype="focus",
       texts=[(1.5, 8.8, "PHOTOSYNTHESIS – THE PROCESS THAT SUSTAINS LIFE."), (9.6, 14.2, "THANK YOU!")],
       sfx=[(9.6, "chime")], bed=("garden", "birds", "ending"))
def s15(t):
    st = min(t * 0.7, 8.0)
    z = lerp(1.08, 1.0, smooth(t / 15.5))
    img, M = place(Clip.src("shot13_sunflower", st), z, 640, 330)
    if t < 1.8:                                        # rack focus out of the recap
        sig = 10 * (1 - smooth(t / 1.8))
        if sig > 0.3:
            img = cv2.GaussianBlur(img, (0, 0), sig)
    caption(img, t, 1.5, 8.8, "PHOTOSYNTHESIS –", "THE PROCESS THAT SUSTAINS LIFE.", hero=True, sub_style="hero2")
    b = env(t, 9.6, 14.2, 1.0, 0.9)
    if b:
        sp = text_sprite((("THANK YOU!", "big"),))
        img *= 1 - SHADE_LOW[..., None] * b
        blit(img, sp, 110, 1012 - (sp.h - 2 * sp.oy - 20) + (1 - smooth((t - 9.6) / 1.0)) * 20, b, "THANK YOU!")
    img *= 1 - smooth((t - 13.2) / 2.3)                 # fade to black
    return img


# ----------------------------------------------------------------------------- timeline
def build_timeline():
    t = 0.0
    for i, s in enumerate(SCENES):
        if i == 0:
            s["start"] = 0.0
        else:
            s["start"] = t - s["tin"]
        t = s["start"] + s["dur"]
    return t


TOTAL = build_timeline()


def frame_at(T):
    act = [s for s in SCENES if s["start"] - 1e-9 <= T < s["start"] + s["dur"]]
    if not act:
        return np.zeros((H, W, 3), np.float32)
    if len(act) == 1:
        s = act[0]
        img = s["render"](T - s["start"])
        if s is SCENES[0] and T < s["tin"]:
            img *= smooth(T / s["tin"])
        return img
    a, b = act[0], act[-1]
    p = (T - b["start"]) / b["tin"]
    A = a["render"](T - a["start"])
    B = b["render"](T - b["start"])
    m = smooth(p)
    if b["ttype"] == "zoom":                       # macro push into the leaf
        z = 1 + 0.6 * smooth(p)
        Mz = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]])
        A = cv2.warpAffine(A, Mz, (W, H), flags=cv2.INTER_LINEAR)
        A = cv2.GaussianBlur(A, (0, 0), 0.1 + 6 * p)
    out = A * (1 - m) + B * m
    if b["ttype"] == "leak":
        light_leak(out, p, 0.75 * math.sin(math.pi * p))
    return out


# ----------------------------------------------------------------------------- audio
def synth_audio(total):
    n = int(total * SR) + SR
    rng = np.random.default_rng(3)
    t = np.arange(n) / SR
    L = np.zeros(n, np.float32)
    R = np.zeros(n, np.float32)

    def add(sig, start, gain=1.0, pan=0.0):
        i = int(start * SR)
        if i >= n:
            return
        sig = sig[: n - i]
        L[i:i + len(sig)] += sig * gain * math.cos((pan + 1) * math.pi / 4) * 1.414
        R[i:i + len(sig)] += sig * gain * math.sin((pan + 1) * math.pi / 4) * 1.414

    def lp(x, f, order=2):
        return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)

    def bp(x, f1, f2):
        return sosfilt(butter(2, [f1, f2], "band", fs=SR, output="sos"), x)

    # scene windows
    win = {}
    for s in SCENES:
        for tag in s["bed"]:
            win.setdefault(tag, []).append((s["start"], s["start"] + s["dur"]))

    def mask(tag, fade=1.5):
        m = np.zeros(n, np.float32)
        for a, b in win.get(tag, []):
            m = np.maximum(m, np.clip(np.minimum((t - a) / fade, (b - t) / fade), 0, 1))
        return m

    # --- music: slow warm pad (D - Bm - G - A), sparse plucks, simple reverb
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[50, 57, 62, 66, 69], [47, 54, 59, 62, 66], [43, 50, 55, 59, 62], [45, 52, 57, 61, 64]]
    pad = np.zeros(n, np.float32)
    clen = 8.0
    for ci in range(int(total / clen) + 2):
        ch = chords[ci % 4]
        a0 = ci * clen - 2.0
        seg = np.arange(int((clen + 4.0) * SR)) / SR
        envp = np.clip(seg / 3.0, 0, 1) * np.clip((clen + 4.0 - seg) / 3.0, 0, 1)
        s = np.zeros_like(seg)
        for m in ch:
            f = mid(m)
            for det in (-0.0015, 0.0015):
                s += np.sin(2 * np.pi * f * (1 + det) * seg) + 0.22 * np.sin(4 * np.pi * f * seg) + 0.06 * np.sin(6 * np.pi * f * seg)
        s = s / (len(ch) * 2) * envp
        i0 = int(max(a0, 0) * SR)
        off = int(max(-a0, 0) * SR)
        e = min(n, i0 + len(s) - off)
        if e > i0:
            pad[i0:e] += s[off:off + e - i0]
    pad = lp(pad, 1800)
    pl = np.zeros(n, np.float32)
    pr = np.zeros(n, np.float32)
    beat = 1.6
    for k in range(int(total / beat)):
        ch = chords[int(k * beat / clen) % 4]
        if rng.random() < 0.55:
            m = ch[rng.integers(2, len(ch))] + 12
            seg = np.arange(int(2.5 * SR)) / SR
            s = np.sin(2 * np.pi * mid(m) * seg) * np.exp(-seg * 2.2) * (1 - np.exp(-seg * 300))
            s += 0.3 * np.sin(4 * np.pi * mid(m) * seg) * np.exp(-seg * 4)
            i = int(k * beat * SR)
            pan = rng.uniform(-0.6, 0.6)
            e = min(n, i + len(s))
            pl[i:e] += s[: e - i] * (1 - pan) * 0.5
            pr[i:e] += s[: e - i] * (1 + pan) * 0.5
    ir_t = np.arange(int(2.6 * SR)) / SR
    ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 2.4)
    ir = lp(ir, 5000) / np.sqrt(np.sum(ir ** 2))

    def reverb(x):
        m = len(x) + len(ir)
        nf = 1 << (m - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[: len(x)]
        return y

    music_l = pad * 0.55 + pl * 0.25
    music_r = pad * 0.55 + pr * 0.25
    music_l = music_l * 0.7 + reverb(music_l) * 0.45
    music_r = music_r * 0.7 + reverb(music_r) * 0.45
    menv = np.clip(t / 4, 0, 1) * np.clip((total - t) / 4, 0, 1)
    music_l *= menv
    music_r *= menv
    rms = np.sqrt(np.mean(music_l ** 2) + 1e-12)
    g = 10 ** (-23 / 20) / rms
    L += (music_l * g).astype(np.float32)
    R += (music_r * g).astype(np.float32)

    # --- nature ambience: soft wind (garden), airy room tone (indoor), soft hum (microscopic)
    wind = lp(rng.normal(0, 1, n), 380) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 7.3) ** 2)
    wind2 = lp(rng.normal(0, 1, n), 380) * (0.6 + 0.4 * np.cos(2 * np.pi * t / 9.1) ** 2)
    garden = mask("garden", 2.0)
    nrm = lambda x, db: x / (np.sqrt(np.mean(x ** 2)) + 1e-12) * 10 ** (db / 20)
    L += nrm(wind, -36) * garden
    R += nrm(wind2, -36) * garden
    micro = mask("micro", 1.5)
    hum = sum(np.sin(2 * np.pi * f * t + p) for f, p in [(110, 0), (165, 1), (220.5, 2)]) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 6))
    air = bp(rng.normal(0, 1, n), 2000, 7000)
    L += (nrm(hum, -38) + nrm(air, -46)) * micro
    R += (nrm(hum, -38) + nrm(air, -46)) * micro
    indoor = mask("indoor")
    room = lp(rng.normal(0, 1, n), 250)
    L += nrm(room, -42) * indoor
    R += nrm(room, -42) * indoor

    # --- water: soft trickle bed + droplets
    for tag, db in (("water_soft", -42), ("water", -37)):
        m = mask(tag)
        if m.any():
            tr = bp(rng.normal(0, 1, n), 500, 2500) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * t * 0.7)))
            L += nrm(tr, db) * m
            R += nrm(tr, db) * m
            for a, b in win[tag]:
                for _ in range(int((b - a) * 2.2)):
                    at = rng.uniform(a + 0.5, b - 0.5)
                    seg = np.arange(int(0.09 * SR)) / SR
                    f = 1400 - 7000 * seg
                    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-seg * 45)
                    add(s, at, 10 ** ((db + 8) / 20), rng.uniform(-0.5, 0.5))

    # --- birds (garden scenes only, very soft)
    for a, b in win.get("birds", []):
        for _ in range(int((b - a) / 2.6)):
            at = rng.uniform(a + 0.8, b - 0.8)
            f0 = rng.uniform(2800, 4200)
            for k in range(rng.integers(2, 5)):
                seg = np.arange(int(0.07 * SR)) / SR
                f = f0 + 1800 * seg / 0.07 * (1 if k % 2 else -0.6)
                s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * seg / 0.07) ** 2
                add(s, at + k * 0.11, 10 ** (-40 / 20), rng.uniform(-0.8, 0.8))

    # --- transitions: gentle whoosh at every scene change
    for s in SCENES[1:]:
        dur = max(s["tin"], 1.0) + 0.6
        seg = np.arange(int(dur * SR)) / SR
        nz = rng.normal(0, 1, len(seg))
        lo = lp(nz, 700)
        hi = bp(nz, 900, 4000)
        x = seg / dur
        s_ = (lo * (1 - x) + hi * x) * np.sin(np.pi * x) ** 2
        add(nrm(s_, -34), s["start"] - 0.3, 1.0, 0)

    # --- event sounds
    def bell(f, d=2.2):
        seg = np.arange(int(d * SR)) / SR
        return (np.sin(2 * np.pi * f * seg) + 0.4 * np.sin(2 * np.pi * f * 2.76 * seg) * np.exp(-seg * 3)) * np.exp(-seg * 2.2) * (1 - np.exp(-seg * 400))

    for s in SCENES:
        for et, kind in s["sfx"]:
            at = s["start"] + et
            if kind == "shimmer":
                for k, m in enumerate([86, 90, 93, 98, 102]):
                    add(bell(mid(m)), at + k * 0.09, 10 ** (-33 / 20), -0.6 + 0.3 * k)
            elif kind == "chime":
                for k, m in enumerate([74, 78, 81]):
                    add(bell(mid(m), 3.0), at + k * 0.18, 10 ** (-31 / 20), -0.3 + 0.3 * k)
            elif kind == "tick":
                add(bell(mid(88), 0.8), at, 10 ** (-36 / 20), 0)
            elif kind == "bubbles":
                for _ in range(10):
                    seg = np.arange(int(0.07 * SR)) / SR
                    f = 380 + 9000 * seg
                    b_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * seg / 0.07)
                    add(b_, at + rng.uniform(0, 3.0), 10 ** (-38 / 20), rng.uniform(-0.6, 0.6))

    out = np.stack([L, R], 1)
    fade = np.clip((total - t) / 2.5, 0, 1)[:, None] * np.clip(t / 1.0, 0, 1)[:, None]
    out *= fade
    peak = np.max(np.abs(out))
    out = out / peak * 10 ** (-7.0 / 20) if peak > 0 else out          # about -20 LUFS: quiet background
    return out[: int(total * SR)]


# ----------------------------------------------------------------------------- outputs
def write_srt(path):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    items = []
    for s in SCENES:
        for a, b, txt in s["texts"]:
            items.append((s["start"] + a, s["start"] + b, txt.replace("_2", "₂").replace(" | ", "\n")))
    items.sort()
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, txt) in enumerate(items, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
    return len(items)


def render(out_mp4, t_from=0.0, t_to=None, audio=True, reuse_video=False):
    t_to = TOTAL if t_to is None else min(t_to, TOTAL)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    tmp_v = out_mp4.with_suffix(".video.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-tune", "film", str(tmp_v)]
    if reuse_video and tmp_v.exists():
        n0 = n1 = 0
        p = None
    else:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n0, n1 = int(round(t_from * FPS)), int(round(t_to * FPS))
    import time
    t_start = time.time()
    for k in range(n0, n1):
        img = frame_at(k / FPS)
        p.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if (k - n0) % 150 == 0:
            el = time.time() - t_start
            print(f"  frame {k}/{n1}  t={k / FPS:6.1f}s  {el:6.0f}s elapsed", flush=True)
    if p:
        p.stdin.close()
        p.wait()
    if not audio:
        tmp_v.rename(out_mp4)
        return
    wav = out_mp4.with_suffix(".wav")
    a = synth_audio(TOTAL)[int(t_from * SR):int(t_to * SR)]
    wavfile.write(wav, SR, (a * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_v), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", str(SR), "-shortest", "-movflags", "+faststart", str(out_mp4)], check=True)
    tmp_v.unlink()
    wav.unlink()


def check_isl_zone():
    """Render one frame every 0.5 s and report any text/label box that enters the ISL zone."""
    bad = set()
    for k in range(0, int(TOTAL * 2)):
        SPRITE_BOXES.clear()
        frame_at(k / 2)
        x0, y0, x1, y1 = ISL_ZONE
        for bx0, by0, bx1, by1, tag in SPRITE_BOXES:
            if bx0 < x1 and bx1 > x0 and by0 < y1 and by1 > y0:
                bad.add(tag)
    return sorted(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", nargs="*", type=float)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--out", default=str(OUTDIR / "FINAL_PHOTOSYNTHESIS_VIDEO.mp4"))
    ap.add_argument("--timeline", action="store_true")
    ap.add_argument("--reuse-video", action="store_true", help="only redo audio + mux")
    ap.add_argument("--check-isl", action="store_true")
    a = ap.parse_args()
    if a.timeline:
        for s in SCENES:
            print(f"{s['start']:7.2f}  {s['start'] + s['dur']:7.2f}  {s['ttype']:10s} {s['name']}")
        print(f"total {TOTAL:.2f} s")
        return
    if a.check_isl:
        print("texts inside ISL zone:", check_isl_zone() or "none")
        return
    if a.stills is not None:
        d = OUTDIR / "stills"
        d.mkdir(parents=True, exist_ok=True)
        for s in a.stills:
            img = frame_at(s)
            cv2.imwrite(str(d / f"still_{s:06.2f}.jpg"), (np.clip(img, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("wrote", len(a.stills), "stills to", d)
        return
    out = Path(a.out)
    render(out, a.t0, a.t1, reuse_video=a.reuse_video)
    if a.t0 == 0 and a.t1 is None:
        print("SRT entries:", write_srt(out.with_suffix(".srt")))
    print("done:", out)


if __name__ == "__main__":
    main()
