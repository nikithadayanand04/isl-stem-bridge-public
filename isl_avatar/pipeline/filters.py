"""Temporal filters for bone rotations (quaternions, (w, x, y, z)). Pure Python.

one_euro_quat: the One Euro filter (Casiez et al. 2012) on a quaternion track. Slow motion gets a low
cutoff (removes tracker jitter); fast motion raises the cutoff (keeps the sign's real movement, little
lag). fps-aware: the smoothing factor comes from the real frame interval. Each frame is blended with the
previous output on the same hemisphere and renormalised (a small-angle slerp).

zero_phase=True runs it forwards and then backwards over the result, so the motion is not delayed
(the clips are offline, so the future frames are known).

Applied in the motion pipeline to the finished keys, after the joint limits; the result is clamped
again, because a blend of two allowed rotations can step slightly outside a swing-twist limit.
"""

import math


def _alpha(cutoff_hz, dt):
    tau = 1.0 / (2 * math.pi * cutoff_hz)
    return 1.0 / (1.0 + tau / dt)


def _align(q, ref):
    return q if sum(a * b for a, b in zip(q, ref)) >= 0 else tuple(-c for c in q)


def _blend(a, b, t):
    """Normalised lerp from a to b (b already on a's hemisphere)."""
    q = tuple(x + (y - x) * t for x, y in zip(a, b))
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return tuple(c / n for c in q)


def _angle(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return 2 * math.acos(min(1.0, d))


def _one_pass(qs, fps, min_cutoff, beta, d_cutoff):
    dt = 1.0 / fps
    out = [tuple(qs[0])]
    speed = 0.0
    for q in qs[1:]:
        prev = out[-1]
        q = _align(tuple(q), prev)
        raw_speed = _angle(prev, q) / dt                         # rad/s
        speed += (raw_speed - speed) * _alpha(d_cutoff, dt)
        cutoff = min_cutoff + beta * speed
        out.append(_blend(prev, q, _alpha(cutoff, dt)))
    return out


def one_euro_quat(qs, fps, min_cutoff=1.5, beta=0.5, d_cutoff=1.0, zero_phase=True):
    """Filtered copy of a list of quaternions sampled at fps. min_cutoff, d_cutoff in Hz; beta in
    Hz per rad/s (how fast the cutoff rises with speed)."""
    if len(qs) < 3:
        return [tuple(q) for q in qs]
    out = _one_pass(qs, fps, min_cutoff, beta, d_cutoff)
    if zero_phase:
        out = _one_pass(out[::-1], fps, min_cutoff, beta, d_cutoff)[::-1]
    return out


def max_step_deg(qs):
    return max((math.degrees(_angle(a, b)) for a, b in zip(qs, qs[1:])), default=0.0)
