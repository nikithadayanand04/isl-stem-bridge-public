"""Compare camera finger bends with the flex-sensor glove (glove_capture/receiver CSV), per finger.

    .venv/bin/python pipeline/glove.py --glove ../glove_capture/receiver/sessions/<file>.csv \\
        --motion motion/<recording>.json --hand right [--video-start <laptop unix time>] --out reports/glove/<name>

Glove: each sensor's calibrated angle, 0 = straight, 90 = fist (firmware glove_wifi.ino, 'ang_*' columns).
Camera: MediaPipe 3D hand points in the motion file; a finger's bend is its MCP + PIP flexion (the joints a
flex sensor along the back of the finger spans), put on the glove's scale by the same rule: 0 = straight,
90 = a fist (MCP + PIP = 190 deg for fingers, MCP + IP = 130 deg for the thumb). That mapping is an
approximation; the report therefore also gives a per-finger straight-line fit and the correlation, which
do not depend on it.

Time: the motion file's frame times start at 0 at the first video frame. With --video-start (the laptop
time of that frame) glove rows are matched directly. Without it the offset is found by cross-correlating
the average bend of the five fingers (searched over +-max_lag seconds) and reported, so it can be checked.

Writes report.json and bends.png (camera vs glove per finger, aligned). Reads the CSV and motion file only
(raw recordings are never modified). Glove CSVs and recordings of people stay out of git.
"""

import argparse
import csv
import json
import math
from pathlib import Path

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
# (base, joint1, joint2, joint3) landmark ids: MCP angle at joint1, PIP (thumb: IP) angle at joint2
CHAINS = {'thumb': (1, 2, 3, 4), 'index': (0, 5, 6, 7), 'middle': (0, 9, 10, 11),
          'ring': (0, 13, 14, 15), 'pinky': (0, 17, 18, 19)}
FIST = {'thumb': 130.0, 'index': 190.0, 'middle': 190.0, 'ring': 190.0, 'pinky': 190.0}


def _bend(a, b, c):
    """180 - inner angle at b (0 = straight)."""
    u = [a[i] - b[i] for i in range(3)]
    v = [c[i] - b[i] for i in range(3)]
    lu, lv = math.sqrt(sum(x * x for x in u)), math.sqrt(sum(x * x for x in v))
    if lu < 1e-12 or lv < 1e-12:
        return None
    return 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(u, v)) / (lu * lv)))))


def camera_bends(points):
    """{finger: bend on the glove scale 0..90} from 21 hand points (x, y, z, ...)."""
    out = {}
    for f, (b0, j1, j2, j3) in CHAINS.items():
        m = _bend(points[b0], points[j1], points[j2])
        p = _bend(points[j1], points[j2], points[j3])
        out[f] = None if m is None or p is None else max(0.0, min(90.0, (m + p) / FIST[f] * 90.0))
    return out


def load_glove(path, hand=None):
    """Rows of the receiver CSV as dicts: time (laptop s), ang {finger: deg or None}."""
    rows = []
    with open(path, newline='') as fh:
        for r in csv.DictReader(fh):
            if hand and r['hand'].strip().upper()[:1] != hand.upper()[:1]:
                continue
            ang = {}
            for f in FINGERS:
                v = float(r[f'ang_{f}'])
                ang[f] = None if v < 0 else v                     # -1 = not calibrated
            rows.append({'time': float(r['laptop_time']), 'ang': ang})
    rows.sort(key=lambda r: r['time'])
    return rows


def load_camera(motion_path, hand):
    m = json.loads(Path(motion_path).read_text())
    out = []
    for fr in m['frames']:
        pts = fr.get(f'{hand}_hand_world')
        if pts:
            out.append({'t': fr['t'], 'bend': camera_bends(pts)})
    return out, m.get('fps')


def glove_at(rows, t):
    """Glove angles at laptop time t, linearly interpolated (None outside the recording or > 0.2 s gap)."""
    lo, hi = 0, len(rows) - 1
    if not rows or t < rows[0]['time'] or t > rows[-1]['time']:
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if rows[mid]['time'] <= t:
            lo = mid
        else:
            hi = mid
    a, b = rows[lo], rows[hi]
    if b['time'] - a['time'] > 0.2:
        return None
    w = 0.0 if b['time'] == a['time'] else (t - a['time']) / (b['time'] - a['time'])
    return {f: None if a['ang'][f] is None or b['ang'][f] is None else a['ang'][f] + (b['ang'][f] - a['ang'][f]) * w
            for f in FINGERS}


def _mean_bend(d):
    v = [x for x in d.values() if x is not None]
    return sum(v) / len(v) if v else None


def _corr(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx < 1e-9 or sy < 1e-9:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def find_offset(camera, rows, max_lag=10.0, step=0.02, start_guess=None):
    """Laptop time of video t=0 that best correlates the camera's and glove's mean bend."""
    base = rows[0]['time'] if start_guess is None else start_guess
    cam = [(c['t'], _mean_bend(c['bend'])) for c in camera if _mean_bend(c['bend']) is not None]
    best = (None, None)
    k = -int(max_lag / step)
    while k <= int(max_lag / step):
        start = base + k * step
        xs, ys = [], []
        for t, v in cam:
            g = glove_at(rows, start + t)
            gv = _mean_bend(g) if g else None
            if gv is not None:
                xs.append(v)
                ys.append(gv)
        if len(xs) >= max(10, len(cam) // 3):
            r = _corr(xs, ys)
            if r is not None and (best[1] is None or r > best[1]):
                best = (start, r)
        k += 1
    return best


def compare(camera, rows, video_start):
    pairs = {f: [] for f in FINGERS}
    for c in camera:
        g = glove_at(rows, video_start + c['t'])
        if not g:
            continue
        for f in FINGERS:
            if c['bend'][f] is not None and g[f] is not None:
                pairs[f].append((c['t'], c['bend'][f], g[f]))
    report = {}
    for f, p in pairs.items():
        if len(p) < 3:
            report[f] = {'n': len(p)}
            continue
        cam, glo = [x[1] for x in p], [x[2] for x in p]
        mae = sum(abs(a - b) for a, b in zip(cam, glo)) / len(p)
        # straight-line fit glove ~ a * camera + b (does not depend on the 0..90 mapping)
        n, mx, my = len(p), sum(cam) / len(p), sum(glo) / len(p)
        sxx = sum((x - mx) ** 2 for x in cam)
        a = sum((x - mx) * (y - my) for x, y in zip(cam, glo)) / sxx if sxx > 1e-9 else 0.0
        b = my - a * mx
        fit_mae = sum(abs(a * x + b - y) for x, y in zip(cam, glo)) / n
        r = _corr(cam, glo)
        report[f] = {'n': n, 'mae_deg': round(mae, 1), 'fit_mae_deg': round(fit_mae, 1),
                     'fit': [round(a, 3), round(b, 1)], 'r': None if r is None else round(r, 3)}
    return report, pairs


def plot(pairs, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(FINGERS), 1, figsize=(9, 9), sharex=True)
    for ax, f in zip(axes, FINGERS):
        p = pairs[f]
        if p:
            ax.plot([x[0] for x in p], [x[2] for x in p], label='glove', color='#1f6f8b')
            ax.plot([x[0] for x in p], [x[1] for x in p], label='camera', color='#d1495b')
        ax.set_ylabel(f'{f}\n(0-90)')
        ax.set_ylim(-5, 95)
    axes[0].legend(loc='upper right')
    axes[-1].set_xlabel('video time (s)')
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--glove', required=True)
    ap.add_argument('--motion', required=True)
    ap.add_argument('--hand', choices=('left', 'right'), required=True,
                    help="the signer's hand (motion files use the signer's left/right)")
    ap.add_argument('--glove-hand', help='hand column value in the CSV (default: same as --hand)')
    ap.add_argument('--video-start', type=float, help='laptop unix time of the first video frame')
    ap.add_argument('--max-lag', type=float, default=10.0)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    rows = load_glove(args.glove, args.glove_hand or args.hand)
    camera, fps = load_camera(args.motion, args.hand)
    if not rows or not camera:
        raise SystemExit(f'nothing to compare: {len(rows)} glove rows, {len(camera)} camera frames with a 3D hand')
    if args.video_start is not None:
        start, r, how = args.video_start, None, 'given'
    else:
        start, r = find_offset(camera, rows, args.max_lag)
        how = 'cross-correlation of the mean bend'
        if start is None:
            raise SystemExit('could not align: the recordings do not overlap within --max-lag')
    report, pairs = compare(camera, rows, start)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {'glove': Path(args.glove).name, 'motion': Path(args.motion).name, 'hand': args.hand,
               'video_start_laptop_time': round(start, 3), 'alignment': how,
               'alignment_r': None if r is None else round(r, 3), 'fingers': report}
    (out / 'report.json').write_text(json.dumps(summary, indent=1))
    plot(pairs, out / 'bends.png')
    for f in FINGERS:
        print(f'{f:7s}', report[f])
    print('aligned:', how, f'(r {summary["alignment_r"]})' if r is not None else '', '->', out)


if __name__ == '__main__':
    main()
