"""Camera landmarks -> avatar targets for the live demo (fusion_server5.py -> index4.html).

All vectors are in the avatar's world frame: +X = the person's own left, +Y = up, +Z = toward the camera.
Mapping is anatomical (your right arm drives the avatar's right arm); the server flips the image for mirror mode.

Measured on ISLRTC dictionary videos (11 Dec 2026) before this was written:
- elbow or wrist visibility < 0.5 in 22-34% of frames: those arms were MediaPipe guesses, so arms are now
  driven only when the camera sees them (VIS_MIN) and otherwise ease to a relaxed pose on the page;
- Holistic's hand labels match the pose wrists (0 of 164 hands on the wrong side), so no left/right swap;
- the face model's eyeBlinkRight is the person's own right eye (same naming as the avatar's face shapes).
"""

import math

import numpy as np

VIS_MIN = 0.5            # pose landmark visibility needed to drive a joint
FINGER_MIN_DEG, FINGER_MAX_DEG = 0.0, 95.0   # finger flexion range (project limits: -10..95)
THUMB_MAX_DEG = 80.0

# MediaPipe pose indices
L_SH, R_SH, L_EL, R_EL, L_WR, R_WR, L_HIP, R_HIP = 11, 12, 13, 14, 15, 16, 23, 24

FINGERS = {  # MediaPipe hand landmark chains (base .. tip)
    "Thumb": (1, 2, 3, 4),
    "Index": (5, 6, 7, 8),
    "Middle": (9, 10, 11, 12),
    "Ring": (13, 14, 15, 16),
    "Pinky": (17, 18, 19, 20),
}


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v * 0.0


def to_avatar(p, width=1.0, height=1.0):
    """MediaPipe point (x right, y down, z away from the camera) -> avatar frame, aspect-corrected."""
    return np.array([p[0] * width, -p[1] * height, -p[2] * width], float)


def angle_deg(a, b):
    a, b = unit(a), unit(b)
    return math.degrees(math.acos(float(np.clip(a @ b, -1.0, 1.0))))


def hybrid_direction(img_a, img_b, world_a, world_b, width, height):
    """Bone direction: in-image direction from the image landmarks (pixels), depth from the 3D world landmarks.

    The image landmarks give the screen direction more reliably than the world model (median 3-5 deg against
    4-5 deg, 90th percentile 11-16 against 11-22 on the sign videos); only the world landmarks know depth.
    """
    d2 = to_avatar(img_b, width, height)[:2] - to_avatar(img_a, width, height)[:2]
    dw = unit(to_avatar(world_b) - to_avatar(world_a))
    if np.linalg.norm(d2) < 1e-9:
        return dw
    sin_phi = float(np.clip(dw[2], -1.0, 1.0))
    cos_phi = math.sqrt(max(0.0, 1.0 - sin_phi * sin_phi))
    u2 = unit(d2)
    return unit(np.array([u2[0] * cos_phi, u2[1] * cos_phi, sin_phi]))


def arm_targets(img, world, vis, width, height):
    """Upper-arm and forearm directions per side; None for a side the camera doesn't see."""
    out = {}
    for side, (sh, el, wr) in (("Left", (L_SH, L_EL, L_WR)), ("Right", (R_SH, R_EL, R_WR))):
        if min(vis[sh], vis[el]) < VIS_MIN:
            out[side] = None
            continue
        upper = hybrid_direction(img[sh], img[el], world[sh], world[el], width, height)
        fore = None
        if vis[wr] >= VIS_MIN:
            fore = hybrid_direction(img[el], img[wr], world[el], world[wr], width, height)
        out[side] = {"upper": upper.tolist(), "fore": None if fore is None else fore.tolist()}
    return out


def reach_targets(img, vis, width, height):
    """Wrist position relative to the shoulder midpoint, in shoulder widths, screen axes (x = image right, y = up).

    Matching angles alone left the hand 0.31 shoulder widths off at the 90th percentile on the Food sign video
    (hand-to-mouth): the avatar's proportions differ from the person's. The page places the wrist from this.
    """
    out = {"Left": None, "Right": None}
    if min(vis[L_SH], vis[R_SH]) < VIS_MIN:
        return out
    ls, rs = to_avatar(img[L_SH], width, height)[:2], to_avatar(img[R_SH], width, height)[:2]
    shw = float(np.linalg.norm(ls - rs))
    if shw < 1e-6:
        return out
    mid = (ls + rs) / 2
    for side, wr in (("Left", L_WR), ("Right", R_WR)):
        if vis[wr] >= VIS_MIN:
            out[side] = ((to_avatar(img[wr], width, height)[:2] - mid) / shw).tolist()
    return out


def torso_targets(world, vis):
    """Shoulder line (+X, the person's right -> left shoulder), hip line and spine-up vector when visible."""
    out = {"shoulders": None, "hips": None, "up": None}
    if min(vis[L_SH], vis[R_SH]) >= VIS_MIN:
        out["shoulders"] = unit(to_avatar(world[L_SH]) - to_avatar(world[R_SH])).tolist()
        if min(vis[L_HIP], vis[R_HIP]) >= VIS_MIN:
            hips = unit(to_avatar(world[L_HIP]) - to_avatar(world[R_HIP]))
            mid_sh = (to_avatar(world[L_SH]) + to_avatar(world[R_SH])) / 2
            mid_hip = (to_avatar(world[L_HIP]) + to_avatar(world[R_HIP])) / 2
            out["hips"] = hips.tolist()
            out["up"] = unit(mid_sh - mid_hip).tolist()
    return out


def head_basis(face_pts):
    """Head axes from face landmarks already in avatar frame (pixels): x = right -> left eye corner, y = chin -> forehead."""
    x = unit(face_pts[263] - face_pts[33])
    y = face_pts[10] - face_pts[152]
    y = unit(y - (y @ x) * x)
    return {"x": x.tolist(), "y": y.tolist()}


def _flex(prev_seg, seg, across):
    """Flexion of seg against prev_seg, measured in the plane across the knuckles (sideways spread removed)."""
    a = prev_seg - (prev_seg @ across) * across
    b = seg - (seg @ across) * across
    return angle_deg(a, b)


def hand_targets(pts):
    """Palm axes and per-joint finger flexion (degrees) from 21 hand landmarks in avatar frame (pixels)."""
    wrist = pts[0]
    along = unit(pts[9] - wrist)                    # wrist -> middle knuckle
    across = pts[5] - pts[17]                       # little-finger knuckle -> index knuckle
    across = unit(across - (across @ along) * along)
    fingers = {}
    for name, chain in FINGERS.items():
        p = [pts[i] for i in chain]
        if name == "Thumb":
            segs = [p[0] - wrist, p[1] - p[0], p[2] - p[1], p[3] - p[2]]
            angs = [angle_deg(segs[i], segs[i + 1]) for i in range(3)]
            fingers[name] = [float(np.clip(a, 0.0, THUMB_MAX_DEG)) for a in angs]
        else:
            segs = [along, p[1] - p[0], p[2] - p[1], p[3] - p[2]]
            angs = [_flex(segs[i], segs[i + 1], across) for i in range(3)]
            fingers[name] = [float(np.clip(a, FINGER_MIN_DEG, FINGER_MAX_DEG)) for a in angs]
    return {"along": along.tolist(), "across": across.tolist(), "fingers": fingers}


class OneEuro:
    """One Euro filter (Casiez et al. 2012) for a vector or scalar: smooth when still, quick when moving."""

    def __init__(self, min_cutoff=1.0, beta=0.3, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x = self.dx = self.t = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        x = np.asarray(x, float)
        if self.x is None or self.x.shape != x.shape or t <= self.t:
            self.x, self.dx, self.t = x, np.zeros_like(x), t
            return x
        dt = t - self.t
        dx = (x - self.x) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        self.dx = a_d * dx + (1 - a_d) * self.dx
        cutoff = self.min_cutoff + self.beta * float(np.linalg.norm(self.dx))
        a = self._alpha(cutoff, dt)
        self.x = a * x + (1 - a) * self.x
        self.t = t
        return self.x

    def reset(self):
        self.x = self.dx = self.t = None


class Filters:
    """Named One Euro filters; a name not updated in a frame is reset so a reappearing joint doesn't slide in."""

    def __init__(self, **params):
        self.params, self.f, self.seen = params, {}, set()

    def __call__(self, name, x, t, **override):
        if x is None:
            return None
        if name not in self.f:
            self.f[name] = OneEuro(**{**self.params, **override})
        self.seen.add(name)
        y = self.f[name](x, t)
        return y.tolist() if isinstance(y, np.ndarray) and y.ndim else float(y)

    def end_frame(self):
        for name, f in self.f.items():
            if name not in self.seen:
                f.reset()
        self.seen = set()
