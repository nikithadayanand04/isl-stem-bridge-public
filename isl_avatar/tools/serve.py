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
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    handler = functools.partial(FreshHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('', PORT), handler) as httpd:
        print(f'Serving {ROOT} at http://localhost:{PORT}/player/  (Ctrl+C to stop)', flush=True)
        httpd.serve_forever()


if __name__ == '__main__':
    main()
