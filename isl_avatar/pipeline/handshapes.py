"""Handshape library, classifier with hysteresis, and snapping weights (motion pipeline phase 4). Pure Python.

OFF BY DEFAULT (`--fingers raw`). In ISL the handshape carries meaning, so a wrong pick shows a different sign.
Snapping is only allowed for signs an ISL interpreter has labelled in handshapes/labels.json; for every other
sign this module is used for reports only ("which shape would the classifier pick, how sure").

Features: the curl (flex) of 15 joints, in degrees, as pipeline/joint_limits.decompose reads them from the
avatar's keys: thumb 1-3, then index, middle, ring, pinky (MCP, PIP, DIP).

classify_sequence: nearest template per frame (mean absolute difference, degrees), then hysteresis: the shape
changes only when another template is better by `margin` deg for `hold` frames in a row. confidence =
how much closer the chosen template is than the next best, mapped to 0..1.

snap_weights: per frame weight (0..1) of the template vs the tracked fingers: `strength` x confidence, eased
over `ease` frames at every change of shape, so a snapped hand never jumps.
"""

import json
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent.parent / 'handshapes'
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def load_library(folder=LIBRARY):
    out = {}
    for p in sorted(Path(folder).glob('*.json')):
        if p.name == 'labels.json':
            continue
        d = json.loads(p.read_text())
        out[d['name']] = [float(v) for f in FINGERS for v in d['flex_deg'][f]]
    return out


def load_labels(folder=LIBRARY):
    return json.loads((Path(folder) / 'labels.json').read_text()).get('signs', {})


def distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def nearest(features, library):
    ranked = sorted((distance(features, t), name) for name, t in library.items())
    return ranked


def classify_sequence(seq, library, margin=4.0, hold=4, allowed=None):
    """seq: list of 15-value feature lists (None = no hand). allowed: restrict to these shape names
    (an interpreter's labels). Returns list of (shape or None, confidence 0..1, distance deg)."""
    lib = {k: v for k, v in library.items() if not allowed or k in allowed}
    out, current, challenger, count = [], None, None, 0
    for feat in seq:
        if feat is None:
            out.append((None, 0.0, None))
            current, challenger, count = None, None, 0
            continue
        ranked = nearest(feat, lib)
        best_d, best = ranked[0]
        second_d = ranked[1][0] if len(ranked) > 1 else best_d + 30.0
        if current is None:
            current = best
        elif best != current:
            cur_d = distance(feat, lib[current])
            if cur_d - best_d > margin:
                if challenger == best:
                    count += 1
                else:
                    challenger, count = best, 1
                if count >= hold:
                    current, challenger, count = best, None, 0
            else:
                challenger, count = None, 0
        else:
            challenger, count = None, 0
        d = distance(feat, lib[current])
        gap = (second_d - best_d) if current == best else 0.0
        conf = max(0.0, min(1.0, gap / 15.0))
        out.append((current, round(conf, 3), round(d, 2)))
    return out


def snap_weights(labels, strength=0.7, ease=6):
    """labels: classify_sequence output. Weight of the template per frame, eased in after each change."""
    w, since, prev = [], ease, None
    for shape, conf, _ in labels:
        if shape != prev:
            since = 0
            prev = shape
        ramp = min(1.0, since / ease) if ease else 1.0
        ramp = ramp * ramp * (3 - 2 * ramp)
        w.append(0.0 if shape is None else round(strength * conf * ramp, 4))
        since += 1
    return w
