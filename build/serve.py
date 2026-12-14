#!/usr/bin/env python3
"""Lokaler Testserver für _site/, der Adressen wie GitHub Pages auflöst.

    python3 build/serve.py [--port 8000] [--dir _site]

Wie bei GitHub Pages (getestet mit urltest/, Dezember 2026):
  /KB-E/013      -> KB-E/013.html (ohne Umleitung)
  /KB-E          -> KB-E.html, auch wenn es den Ordner KB-E/ gibt
  /ordner        -> 301 auf /ordner/, wenn es nur ordner/index.html gibt
  /KB-E/013/     -> 404
  sonst          -> 404.html mit Status 404
"""

import argparse
import http.server
from pathlib import Path
from urllib.parse import unquote, urlsplit


def make_handler(root):
    root = Path(root).resolve()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(root), **kw)

        def resolve(self, path):
            rel = unquote(path).lstrip("/")
            p = (root / rel).resolve()
            if root not in p.parents and p != root:
                return None, None
            if path.endswith("/"):
                idx = p / "index.html"
                return ("file", idx) if idx.is_file() else (None, None)
            if p.is_file():
                return "file", p
            if p.with_name(p.name + ".html").is_file():
                return "file", p.with_name(p.name + ".html")
            if (p / "index.html").is_file():
                return "redirect", path + "/"
            return None, None

        def send_file(self, f, status=200, head_only=False):
            ctype = self.guess_type(str(f))
            data = f.read_bytes()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if not head_only:
                self.wfile.write(data)

        def handle_get(self, head_only):
            path = urlsplit(self.path).path
            kind, target = self.resolve(path)
            if kind == "file":
                return self.send_file(target, head_only=head_only)
            if kind == "redirect":
                self.send_response(301)
                self.send_header("Location", target)
                self.end_headers()
                return
            self.send_file(root / "404.html", 404, head_only)

        def do_GET(self):
            self.handle_get(False)

        def do_HEAD(self):
            self.handle_get(True)

        def log_message(self, *a):
            pass

    return Handler


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parent.parent / "_site"))
    a = ap.parse_args()
    print(f"http://localhost:{a.port}/  ({a.dir})")
    http.server.ThreadingHTTPServer(("", a.port), make_handler(a.dir)).serve_forever()
