"""Compare visual loop check results (tools/visual_loop_check.py) of two or more avatar versions.

    python3 pipeline/compare_visual.py reports/motion/visual_before reports/motion/visual_v3 [...]

Prints, per sign and hand, the handshape error median (fingertip layout in the picture, hand lengths;
limit 0.30) and wrist error median (shoulder widths; limit 0.15), and the pass/fail verdict.
"""
import json
import sys
from pathlib import Path

dirs = [Path(d) for d in sys.argv[1:]]
signs = sorted({p.parent.name for d in dirs for p in d.glob('*/report.json')})
print(f'{"sign":24s}{"hand":7s}' + ''.join(f'{d.name[:22]:>24s}' for d in dirs))
for s in signs:
    reps = [json.loads((d / s / 'report.json').read_text()) if (d / s / 'report.json').exists() else None for d in dirs]
    for hand in ('left', 'right'):
        cells = []
        for r in reps:
            h = (r or {}).get(hand) or {}
            hs, w = h.get('handshape_error', {}).get('median'), h.get('wrist_error', {}).get('median')
            cells.append(f'shape {hs if hs is not None else "-":>5} wr {w if w is not None else "-":>5}')
        print(f'{s:24s}{hand:7s}' + ''.join(f'{c:>24s}' for c in cells))
    print(f'{"":24s}{"result":7s}' + ''.join(f'{(r or {}).get("visual_check", {}).get("result", "-"):>24s}' for r in reps))
