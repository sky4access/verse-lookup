#!/usr/bin/env python3
"""Verse lookup server. Local runs bind to localhost. The container sets HOST."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from bootstrap import download_bible_files
from lookup import BibleStore, catalog, lookup_text

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8765"))

STORE: BibleStore | None = None


class Handler(BaseHTTPRequestHandler):
    server_version = "VerseLookup/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print("%s - %s" % (self.address_string(), fmt % args))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._json(200, {"ok": True})
            return
        if parsed.path == "/api/structure":
            assert STORE is not None
            self._json(200, catalog(STORE))
            return
        if parsed.path in ("/", "/index.html"):
            self._send_file(STATIC / "index.html", "text/html; charset=utf-8")
            return
        if parsed.path == "/app.js":
            self._send_file(STATIC / "app.js", "text/javascript; charset=utf-8")
            return
        if parsed.path == "/style.css":
            self._send_file(STATIC / "style.css", "text/css; charset=utf-8")
            return
        self._json(404, {"error": "Not found."})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode() or "{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "Request body must be JSON."})
            return

        if parsed.path == "/api/lookup":
            text = str(payload.get("text", ""))
            if not text.strip():
                self._json(400, {"error": "Enter a Bible reference."})
                return
            assert STORE is not None
            self._json(200, lookup_text(STORE, text))
            return

        self._json(404, {"error": "Not found."})

    def _send_file(self, path: Path, content_type: str) -> None:
        if not path.is_file():
            self._json(404, {"error": "Not found."})
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def load_store() -> BibleStore:
    download_bible_files()
    return BibleStore()


def main() -> None:
    global STORE
    try:
        STORE = load_store()
    except Exception as exc:
        print(f"Refusing to serve: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Verse lookup: http://{HOST}:{PORT}")
    if HOST in ("127.0.0.1", "localhost"):
        print("Listening on localhost only.")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
