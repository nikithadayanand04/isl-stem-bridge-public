"""Signed anatomical joint limits for the hand, applied to bone-local rotations before keyframing.

The old limit (tools/retarget_math.clamp_hand) caps only the *size* of a joint's rotation, so a finger
bent 60 deg backwards passes a 115 deg limit. Here every finger, thumb and wrist rotation is split into
three parts about the bone's own axes (pipeline/config/hinge_axes.json, measured from the rig by
blender/measure_hinge_axes.py):

    twist  = turn about the bone itself (its local Y axis)
    flex   = curl about the hinge axis (positive = towards the palm, checked by render)
    spread = side-to-side about the third axis (Y x hinge)

Each part is limited on its own, with a direction, then the rotation is rebuilt. Pure Python, so the
same code runs in tests, in the data pipeline and inside Blender.

Quaternions are (w, x, y, z), the order Blender uses for rotation_quaternion.
"""

import json
import math
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / 'config' / 'hinge_axes.json'

# Degrees, (min, max). Flex: positive = towards the palm. Spread for the wrist is deviation:
# positive = towards the thumb (radial). Sources: anatomical active range of motion, rounded;
# finger values as asked in the task brief (curl -10..95, MCP spread +-15, no side bend or twist
# at the middle and end joints).
LIMITS = {
    'finger1': {'flex': (-10, 95), 'spread': (-15, 15), 'twist': (0, 0)},
    'finger2': {'flex': (-10, 95), 'spread': (0, 0), 'twist': (0, 0)},
    'finger3': {'flex': (-10, 95), 'spread': (0, 0), 'twist': (0, 0)},
    'thumb1': {'flex': (-30, 50), 'spread': (-40, 40), 'twist': (-25, 25)},
    'thumb2': {'flex': (-10, 60), 'spread': (-10, 10), 'twist': (-10, 10)},
    'thumb3': {'flex': (-15, 80), 'spread': (0, 0), 'twist': (0, 0)},
    # wrist: flexion +-70, deviation 30 ulnar (negative) / 20 radial (positive), forearm twist that
    # this rig puts on the hand bone (no twist bone): +-95
    'wrist': {'flex': (-70, 70), 'spread': (-30, 20), 'twist': (-95, 95)},
}


# ---------------------------------------------------------------- quaternion helpers
def q_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw)


def q_conj(q):
    return (q[0], -q[1], -q[2], -q[3])


def q_norm(q):
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    q = tuple(c / n for c in q)
    return q if q[0] >= 0 else tuple(-c for c in q)


def q_from_rotvec(v):
    """Rotation vector (axis * angle in radians) -> quaternion."""
    a = math.sqrt(sum(c * c for c in v))
    if a < 1e-12:
        return (1.0, 0.0, 0.0, 0.0)
    s = math.sin(a / 2) / a
    return (math.cos(a / 2), v[0] * s, v[1] * s, v[2] * s)


def q_to_rotvec(q):
    q = q_norm(q)
    s = math.sqrt(q[1] ** 2 + q[2] ** 2 + q[3] ** 2)
    if s < 1e-12:
        return (0.0, 0.0, 0.0)
    a = 2 * math.atan2(s, q[0])
    return (q[1] / s * a, q[2] / s * a, q[3] / s * a)


def q_angle_deg(a, b):
    """Angle between two rotations, degrees."""
    d = abs(sum(x * y for x, y in zip(q_norm(a), q_norm(b))))
    return math.degrees(2 * math.acos(min(1.0, d)))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(v):
    n = math.sqrt(_dot(v, v)) or 1.0
    return tuple(c / n for c in v)


# ---------------------------------------------------------------- decomposition
Y = (0.0, 1.0, 0.0)


def axes_for(entry):
    """(flex_axis, spread_axis) unit vectors in bone-local space, both perpendicular to Y."""
    h = _unit(entry['flex_axis'])
    s = _unit(entry['deviation_axis']) if 'deviation_axis' in entry else _unit(_cross(Y, h))
    return h, s


def decompose(q, h, s):
    """q = swing * twist. Returns (flex, spread, twist) in degrees."""
    q = q_norm(q)
    tw = q_norm((q[0], 0.0, q[2], 0.0)) if abs(q[0]) + abs(q[2]) > 1e-12 else (1.0, 0.0, 0.0, 0.0)
    swing = q_mul(q, q_conj(tw))
    v = q_to_rotvec(swing)
    twist = math.degrees(2 * math.atan2(tw[2], tw[0]))
    return math.degrees(_dot(v, h)), math.degrees(_dot(v, s)), twist


def compose(flex, spread, twist, h, s):
    """Inverse of decompose (exact when the swing lies in the h/s plane)."""
    f, p = math.radians(flex), math.radians(spread)
    swing = q_from_rotvec(tuple(f * hc + p * sc for hc, sc in zip(h, s)))
    t = math.radians(twist)
    tw = (math.cos(t / 2), 0.0, math.sin(t / 2), 0.0)
    return q_norm(q_mul(swing, tw))


def clamp(q, entry, limits=None, twist_hint=None):
    """Limit one bone's local rotation. Returns (new_q, list of (part, value, limit) that were cut).

    twist_hint: the previous frame's (unwrapped) twist. A twist read as -170 right after +170 is a
    20 deg turn, not 340: with the hint it is read as +190 and clamped to the same end of the range,
    instead of jumping from +95 to -95 (measured: a 172 deg one-frame flip of computer's left wrist)."""
    return clamp_continuous(q, entry, twist_hint, limits)[:2]


def clamp_continuous(q, entry, twist_hint=None, limits=None):
    """clamp() that also returns the twist to pass as the next frame's twist_hint: the twist after
    clamping, so the hint stays inside the range. (Returning the raw unwrapped twist was measured to trap
    computer's left wrist at -95 deg for the rest of the clip after the tracker turned it from -79 to
    +92: +92 was read as -268. Handshape error in the picture 0.44 -> 2.45.)"""
    lim = (limits or LIMITS)[entry['type']]
    h, s = axes_for(entry)
    parts = dict(zip(('flex', 'spread', 'twist'), decompose(q, h, s)))
    if twist_hint is not None:
        while parts['twist'] - twist_hint > 180:
            parts['twist'] -= 360
        while parts['twist'] - twist_hint < -180:
            parts['twist'] += 360
    cut = []
    for name, value in parts.items():
        lo, hi = lim[name]
        if value < lo - 1e-9 or value > hi + 1e-9:
            cut.append((name, round(value, 1), (lo, hi)))
            parts[name] = min(max(value, lo), hi)
    if not cut:
        return q_norm(q), cut, parts['twist']
    return compose(parts['flex'], parts['spread'], parts['twist'], h, s), cut, parts['twist']


def load_axes(path=CONFIG):
    return json.loads(Path(path).read_text())['bones']


def violations(q, entry, limits=None, tolerance=0.5):
    """Parts of q outside the limits by more than tolerance degrees (for reports)."""
    lim = (limits or LIMITS)[entry['type']]
    h, s = axes_for(entry)
    out = []
    for name, value in zip(('flex', 'spread', 'twist'), decompose(q, h, s)):
        lo, hi = lim[name]
        if value < lo - tolerance or value > hi + tolerance:
            out.append((name, round(value, 1)))
    return out


# ---------------------------------------------------------------- keyframed actions
def _hemi(q, prev):
    """q or -q, whichever is on the same side as prev (keeps linear key interpolation short)."""
    if prev is not None and sum(a * b for a, b in zip(q, prev)) < 0:
        return tuple(-c for c in q)
    return tuple(q)


def clamp_action(action, axes, limits=None):
    """Clamp every rotation_quaternion key of the bones in `axes` in a Blender action, in place.

    Works on anything with Blender's fcurve API (no bpy import). Unclamped keys keep their exact
    values; only their sign may flip so every key stays on the previous key's side. Returns counts.
    """
    stats = {'keys': 0, 'clamped': 0, 'changed_over_1deg': 0, 'changed_over_10deg': 0,
             'flex': 0, 'spread': 0, 'twist': 0, 'max_change_deg': 0.0}
    for bone, entry in axes.items():
        path = f'pose.bones["{bone}"].rotation_quaternion'
        fcs = [action.fcurves.find(path, index=i) for i in range(4)]
        if not all(fcs):
            continue
        n = len(fcs[0].keyframe_points)
        if any(len(fc.keyframe_points) != n for fc in fcs):
            raise ValueError(f'{action.name} {bone}: w/x/y/z have different key counts')
        prev, twist = None, None
        for k in range(n):
            q = tuple(fc.keyframe_points[k].co[1] for fc in fcs)
            new, cut, twist = clamp_continuous(q, entry, twist, limits)
            if not cut:
                new = q
            else:
                stats['clamped'] += 1
                change = q_angle_deg(q, new)
                stats['changed_over_1deg'] += change > 1
                stats['changed_over_10deg'] += change > 10
                stats['max_change_deg'] = max(stats['max_change_deg'], round(change, 2))
                for part, _, _ in cut:
                    stats[part] += 1
            new = _hemi(new, prev)
            for fc, value in zip(fcs, new):
                kp = fc.keyframe_points[k]
                d = value - kp.co[1]
                kp.co[1] = value
                kp.handle_left[1] += d
                kp.handle_right[1] += d
            prev = new
            stats['keys'] += 1
        for fc in fcs:
            fc.update()
    return stats
