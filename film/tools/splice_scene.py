"""Re-render part of the film (e.g. one scene after a drawing change) and splice it into the finished
video; every other frame and the sound are taken from the existing file.

    isl_avatar/.venv/bin/python film/tools/splice_scene.py 76.4 91.4      # scene 10, the diagram

Checked 17 Dec 2026: frames re-rendered outside the changed scene differ from the film by < 2/255
(encoding noise), so the splice is seamless.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FILM = ROOT / 'film/output/FINAL_PHOTOSYNTHESIS_VIDEO.mp4'
W, H, FPS = 1920, 1080, 30


def main():
    t0, t1 = float(sys.argv[1]), float(sys.argv[2])
    sys.argv = sys.argv[:1]
    spec = importlib.util.spec_from_file_location('eff', ROOT / 'film/tools/edit_flow_film.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tmp = FILM.with_name('_splice_tmp.mp4')
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', str(FILM), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-i', str(FILM), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
                            '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
                            '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
    n = done = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        if round(t0 * FPS) <= n < round(t1 * FPS):
            buf = (np.clip(m.frame_at(n / FPS), 0, 1) * 255).astype(np.uint8).tobytes()
            done += 1
        enc.stdin.write(buf)
        n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    tmp.replace(FILM)
    print(f'{n} frames, {done} re-rendered ({t0}-{t1} s) -> {FILM}')


if __name__ == '__main__':
    main()
