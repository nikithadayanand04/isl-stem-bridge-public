"""Serve the lesson page locally, always fresh.

    python3 tools/serve.py            # then open http://localhost:8811/player/

Python's plain `http.server` lets browsers keep old copies of the page, so after an update a browser
could show the new page with an old stylesheet (20 Nov 2026: the avatar panel disappeared that way).
This server tells the browser not to keep copies, so every reload shows the current files.
"""

import functools
import http.server
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8811


class FreshHandler(http.server.SimpleHTTPRequestHandler):
    """No caching, plus byte ranges (Range: bytes=a-b) so browsers can seek in videos
    (17 Dec 2026: the film tab could not jump to a scene without them)."""

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()

    def send_head(self):
        rng = self.headers.get('Range', '')
        path = Path(self.translate_path(self.path))
        if not rng.startswith('bytes=') or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        first, _, last = rng[6:].split(',')[0].strip().partition('-')
        try:
            if first == '':                                   # bytes=-N: the last N bytes
                start, end = max(0, size - int(last)), size - 1
            else:
                start, end = int(first), min(size - 1, int(last) if last else size - 1)
        except ValueError:
            return super().send_head()
        if start >= size or start > end:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.end_headers()
            return None
        f = open(path, 'rb')
        f.seek(start)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(str(path)))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()
        self._range_left = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, '_range_left', None)
        if left is None:
            return super().copyfile(source, outputfile)
        self._range_left = None
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk:
                break
            outputfile.write(chunk)
            left -= len(chunk)


def main():
    handler = functools.partial(FreshHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('', PORT), handler) as httpd:
        print(f'Serving {ROOT} at http://localhost:{PORT}/player/  (Ctrl+C to stop)', flush=True)
        httpd.serve_forever()


if __name__ == '__main__':
    main()
