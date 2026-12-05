"""Fit each finger to the joint limits instead of clamping it (motion pipeline). Pure Python.

Clamping keeps each joint's allowed part and drops the rest, so the fingertip moves elsewhere. Measured
5 Dec 2026 on computer (WiLoR hands): the same bake scores 0.42/0.42 handshape error unclamped and
0.80/0.61 clamped. Most of the cut was side bend and twist at PIP/DIP, which a real finger cannot do.
A finger can often reach nearly the same joint positions within its limits in another way (e.g. a side
bend the PIP cannot make taken up by the MCP's +-15 deg spread). So per finger and key:

  target   = the middle joint, end joint and tip positions of the unlimited bake, in the hand's frame
  unknowns = every limited component with a range (finger: MCP flex + spread, PIP flex, DIP flex;
             thumb: its own allowed flex/spread/twist)
  fit      = bounded least squares (Levenberg-Marquardt, numeric Jacobian), started from the clamped pose;
             the result is kept only if it is closer to the target than the clamped pose.

The limits themselves are not changed (pipeline/joint_limits.LIMITS): every fitted key is inside them.
"""

import math

import joint_limits as jl

PARTS = ('flex', 'spread', 'twist')
WEIGHTS = (1.0, 1.0, 2.0)        # middle joint, end joint, tip (the tip carries the handshape most)
# Continuity: each key is pulled towards the previous key's fit, so the fit does not switch between equally good
# solutions (e.g. MCP spread vs flex) from frame to frame. Units: squared metres per squared degree.
# Measured 5 Dec 2026: without it, finger jitter p99 rose 5.5 -> 6.5 deg/frame over all 18 signs; on computer
# 1e-8 / 1e-7 / 3e-7 gave finger p99 10.3 / 8.9 / 8.4 (v3 clamp 8.9), handshape 0.61/0.60 -> 0.63/0.60 at 3e-7.
PRIOR_WEIGHT = float(__import__('os').environ.get('ISL_FINGER_FIT_PRIOR', '3e-7'))


def q_rotate(q, v):
    w, x, y, z = q
    p = jl.q_mul(jl.q_mul(q, (0.0, v[0], v[1], v[2])), (w, -x, -y, -z))
    return (p[1], p[2], p[3])


def chain_points(chain, quats):
    """chain: list of joints {'offset_q': rest rotation relative to the parent bone, 'head': head position in
    the parent bone's frame, 'length'}. The first joint's parent is the hand. quats: local pose rotations.
    Returns the positions (hand frame) of joint 2's head, joint 3's head and the tip of joint 3."""
    frame = (1.0, 0.0, 0.0, 0.0)
    origin = (0.0, 0.0, 0.0)
    heads = []
    for joint, q in zip(chain, quats):
        pos = tuple(o + d for o, d in zip(origin, q_rotate(frame, joint['head'])))
        frame = jl.q_norm(jl.q_mul(jl.q_mul(frame, joint['offset_q']), q))
        heads.append(pos)
        origin = pos
    tip = tuple(o + d for o, d in zip(origin, q_rotate(frame, (0.0, chain[-1]['length'], 0.0))))
    return heads[1:] + [tip]


def _free(chain, limits):
    """(joint index, part, lo, hi) for every component that has a range."""
    out = []
    for i, joint in enumerate(chain):
        lim = limits[joint['entry']['type']]
        for part in PARTS:
            lo, hi = lim[part]
            if hi - lo > 1e-9:
                out.append((i, part, lo, hi))
    return out


def _quats(chain, values):
    out = []
    for joint, v in zip(chain, values):
        h, s = jl.axes_for(joint['entry'])
        out.append(jl.compose(v['flex'], v['spread'], v['twist'], h, s))
    return out


def _cost(chain, values, target, prior=None, prior_weight=0.0):
    pts = chain_points(chain, _quats(chain, values))
    c = sum(w * sum((a - b) ** 2 for a, b in zip(p, t)) for w, p, t in zip(WEIGHTS, pts, target))
    if prior is not None and prior_weight:
        c += prior_weight * sum((v[k] - p[k]) ** 2 for v, p in zip(values, prior) for k in PARTS)
    return c


def fit_chain(chain, quats, limits=None, start=None, iterations=30, prior_weight=None):
    """Fit one finger. quats: the unlimited local rotations (they define the target). start: optional
    list of per-joint {'flex','spread','twist'} to try as well (e.g. the previous frame's fit).
    Returns (list of per-joint dicts, fitted cost, clamped cost); costs in squared metres."""
    limits = limits or jl.LIMITS
    pw = PRIOR_WEIGHT if prior_weight is None else prior_weight
    prior = start if (start and pw) else None
    target = chain_points(chain, quats)
    clamped = []
    for joint, q in zip(chain, quats):
        lim = limits[joint['entry']['type']]
        parts = dict(zip(PARTS, jl.decompose(q, *jl.axes_for(joint['entry']))))
        clamped.append({k: min(max(v, lim[k][0]), lim[k][1]) for k, v in parts.items()})
    clamped_cost = _cost(chain, clamped, target)              # data term only (reported)
    clamped_total = _cost(chain, clamped, target, prior, pw)
    free = _free(chain, limits)
    best, best_total = clamped, clamped_total
    for init in ([clamped] + ([start] if start else [])):
        values = [dict(v) for v in init]
        for i, part, lo, hi in free:
            values[i][part] = min(max(values[i][part], lo), hi)
        cost = _cost(chain, values, target, prior, pw)
        lam = 1e-3
        for _ in range(iterations):
            # residual vector and numeric Jacobian (degrees as unknowns)
            def residual(vals):
                pts = chain_points(chain, _quats(chain, vals))
                r = []
                for w, p, t in zip(WEIGHTS, pts, target):
                    r += [math.sqrt(w) * (a - b) for a, b in zip(p, t)]
                if prior is not None:
                    r += [math.sqrt(pw) * (v[k] - q[k]) for v, q in zip(vals, prior) for k in PARTS]
                return r
            r0 = residual(values)
            J = []
            for i, part, lo, hi in free:
                step = 0.5 if values[i][part] + 0.5 <= hi else -0.5
                v2 = [dict(v) for v in values]
                v2[i][part] += step
                J.append([(a - b) / step for a, b in zip(residual(v2), r0)])
            n = len(free)
            A = [[sum(J[a][k] * J[b][k] for k in range(len(r0))) for b in range(n)] for a in range(n)]
            g = [sum(J[a][k] * r0[k] for k in range(len(r0))) for a in range(n)]
            improved = False
            for _try in range(6):
                M = [[A[a][b] + (lam * (A[a][a] + 1e-12) if a == b else 0.0) for b in range(n)] for a in range(n)]
                delta = _solve(M, [-x for x in g])
                if delta is None:
                    lam *= 10
                    continue
                trial = [dict(v) for v in values]
                for (i, part, lo, hi), d in zip(free, delta):
                    trial[i][part] = min(max(trial[i][part] + d, lo), hi)
                c = _cost(chain, trial, target, prior, pw)
                if c < cost - 1e-14:
                    values, cost, lam, improved = trial, c, max(lam / 10, 1e-7), True
                    break
                lam *= 10
            if not improved or cost < 1e-12:
                break
        if cost < best_total:
            best, best_total = values, cost
    return best, _cost(chain, best, target), clamped_cost


def _solve(M, b):
    n = len(b)
    A = [row[:] + [b[i]] for i, row in enumerate(M)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(A[r][c]))
        if abs(A[p][c]) < 1e-15:
            return None
        A[c], A[p] = A[p], A[c]
        for r in range(n):
            if r != c:
                f = A[r][c] / A[c][c]
                for k in range(c, n + 1):
                    A[r][k] -= f * A[c][k]
    return [A[i][n] / A[i][i] for i in range(n)]


def fit_action(action, chains, limits=None):
    """Fit every finger chain of a Blender action in place. chains: {name: [ {'bone', 'entry', 'offset_q',
    'head', 'length'} x3 ]}. Works on anything with Blender's fcurve API. Returns counts."""
    limits = limits or jl.LIMITS
    stats = {'keys': 0, 'fitted_better': 0, 'clamp_mm': [], 'fit_mm': []}
    for name, chain in chains.items():
        fcs = []
        for joint in chain:
            path = f'pose.bones["{joint["bone"]}"].rotation_quaternion'
            f = [action.fcurves.find(path, index=i) for i in range(4)]
            if not all(f):
                break
            fcs.append(f)
        if len(fcs) != len(chain):
            continue
        n = min(len(f[0].keyframe_points) for f in fcs)
        prev_fit, prev_q = None, [None] * len(chain)
        for k in range(n):
            quats = [tuple(fc.keyframe_points[k].co[1] for fc in f) for f in fcs]
            values, cost, ccost = fit_chain(chain, quats, limits, start=prev_fit)
            prev_fit = values
            stats['keys'] += 1
            stats['fitted_better'] += cost < ccost - 1e-12
            stats['clamp_mm'].append(math.sqrt(ccost / sum(WEIGHTS)) * 1000)
            stats['fit_mm'].append(math.sqrt(cost / sum(WEIGHTS)) * 1000)
            for j, (f, q) in enumerate(zip(fcs, _quats(chain, values))):
                if prev_q[j] is not None and sum(a * b for a, b in zip(q, prev_q[j])) < 0:
                    q = tuple(-x for x in q)
                prev_q[j] = q
                for fc, value in zip(f, q):
                    kp = fc.keyframe_points[k]
                    d = value - kp.co[1]
                    kp.co[1] = value
                    kp.handle_left[1] += d
                    kp.handle_right[1] += d
        for f in fcs:
            for fc in f:
                fc.update()
    for key in ('clamp_mm', 'fit_mm'):
        v = sorted(stats[key])
        stats[key] = {'median': round(v[len(v) // 2], 2), 'p90': round(v[int(len(v) * 0.9)], 2)} if v else {}
    return stats


def chains_from_armature(arm, axes, prefix='mixamorig:'):
    """Finger and thumb chains from a Blender armature's rest bones (needs only the bone API, no bpy)."""
    out = {}
    for side in ('Left', 'Right'):
        for finger in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
            names = [f'{prefix}{side}Hand{finger}{j}' for j in (1, 2, 3)]
            if not all(n in arm.data.bones and n in axes for n in names):
                continue
            chain = []
            for n in names:
                b = arm.data.bones[n]
                p = b.parent
                rel = p.matrix_local.inverted() @ b.matrix_local
                head = p.matrix_local.inverted() @ b.head_local
                chain.append({'bone': n, 'entry': axes[n], 'offset_q': tuple(rel.to_quaternion()),
                              'head': tuple(head), 'length': b.length})
            out[f'{side} {finger}'] = chain
    return out
