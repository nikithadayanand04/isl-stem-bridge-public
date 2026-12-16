"""Timeline for the photosynthesis film: Abhigna's picture shot, then Divya's sign card(s) for that chapter.

Sign timing comes from the baked clips (isl_avatar/avatar/avatar.glb) and the trimmed sign spans in
isl_avatar/player/clip_timing.json: a card is the sign from 0.35 s before its start to 0.55 s after its end
(clamped to the clip), played at real speed, then its last frame held 1.0 s so the word can be read.
Prints a Markdown table (and the totals). Run: python3 film/tools/photosynthesis_timeline.py
"""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOLD, PRE, POST = 1.0, 0.35, 0.55

glb = (ROOT / "isl_avatar/avatar/avatar.glb").read_bytes()
n = struct.unpack("<I", glb[12:16])[0]
gj = json.loads(glb[20:20 + n])
clip_len = {a["name"]: max(gj["accessors"][s["input"]]["max"][0] for s in a["samplers"]) for a in gj["animations"]}
spans = json.loads((ROOT / "isl_avatar/player/clip_timing.json").read_text())

# (shot file, chapter, shot seconds, [signs], note for missing signs). Every shot is 8 s: Google Flow makes
# about 8 s clips (16 Dec 2026), so the picture shots are planned at that length.
CHAPTERS = [
    ("shot01_opening", "What is photosynthesis?", 8, ["photosynthesis"], ""),
    ("shot02_plant", "The plant", 8, [], "no ISLRTC 'plant' sign yet"),
    ("shot03_sun", "The Sun", 8, ["sun", "energy"], ""),
    ("shot04_soil", "Soil", 8, ["soil"], ""),
    ("shot05_water", "Water travels up", 8, ["water"], ""),
    ("shot06_leaf", "The leaf", 8, ["leaf"], ""),
    ("shot07_chlorophyll", "Chlorophyll", 8, [], "ISLRTC 'chlorophyll' not baked yet"),
    ("shot08_co2", "Carbon dioxide enters", 8, ["carbon_dioxide_sign_2"], "'stomata' not baked yet"),
    ("shot09_making_food", "Making food", 8, ["make", "food", "sugar"], ""),
    ("shot10_oxygen", "Oxygen goes out", 8, ["oxygen_sign_2", "breathe"], ""),
    ("shot11_growing", "Growing", 8, ["grow_plants"], ""),
    ("shot12_experiment", "Experiment: light or dark", 8, [], "no ISLRTC 'light'/'dark' signs yet"),
    ("shot13_recap", "Recap", 8, ["sun", "water", "carbon_dioxide_sign_2", "sugar", "oxygen_sign_2"], ""),
]


def card(sign):
    L = clip_len[sign]
    sp = spans.get(sign)
    a, b = (max(0.0, sp["start"] - PRE), min(L, sp["end"] + POST)) if sp else (0.0, L)
    return round(a, 2), round(b, 2), round(b - a + HOLD, 2)


def mmss(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


t = 0.0
rows = ["| Starts | What | File | Length | Trim the render (s) |", "| --- | --- | --- | --- | --- |"]
for shot, title, secs, signs, note in CHAPTERS:
    rows.append(f"| {mmss(t)} | **{title}**: picture | `{shot}.mp4` (Abhigna) | {secs:.1f} s | |")
    t += secs
    for s in signs:
        a, b, d = card(s)
        rows.append(f"| {mmss(t)} | sign **{s}** | `sign_{s}.mp4` (Divya) | {d:.2f} s | {a:.2f} to {b:.2f}, then hold 1 s |")
        t += d
    if note:
        rows.append(f"| | *{note}: English label only, no sign* | | | |")
print("\n".join(rows))
print(f"\nTotal: {mmss(t)} ({t:.1f} s)")
print("\nRender lengths (frames at 30 fps):")
for s in sorted({s for c in CHAPTERS for s in c[3]}):
    print(f"  {s}: clip {clip_len[s]:.2f} s -> --frames {int(clip_len[s] * 30 + 0.999)}")
