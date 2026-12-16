"""Side-by-side sheet of the same views from two render folders. Run with the project venv:
isl_avatar/.venv/bin/python ISL_Educator/scripts/compare_sheet.py <before_dir> <after_dir> <out.jpg> [views...]"""
import sys

import cv2
import numpy as np

before, after, out = sys.argv[1:4]
views = sys.argv[4:] or ["face", "front_full", "hand_right"]
rows = []
for v in views:
    a, b = cv2.imread(f"{before}/{v}.png"), cv2.imread(f"{after}/{v}.png")
    h = 420
    a = cv2.resize(a, (int(a.shape[1] * h / a.shape[0]), h))
    b = cv2.resize(b, (int(b.shape[1] * h / b.shape[0]), h))
    cv2.putText(a, "before", (8, 24), 0, 0.7, (255, 255, 255), 2)
    cv2.putText(b, "after", (8, 24), 0, 0.7, (255, 255, 255), 2)
    rows.append(np.hstack([a, b]))
w = max(r.shape[1] for r in rows)
rows = [np.hstack([r, np.zeros((r.shape[0], w - r.shape[1], 3), np.uint8)]) for r in rows]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
