"""Lambda Function URL handler for the verse lookup page and API."""

from __future__ import annotations

import base64
import json
from pathlib import Path

from bootstrap import download_bible_files
from lookup import BibleStore, catalog, lookup_text

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

STORE: BibleStore | None = None

STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


def get_store() -> BibleStore:
    global STORE
    if STORE is None:
        download_bible_files()
        STORE = BibleStore()
    return STORE


def handler(event: dict, _context: object | None = None) -> dict:
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET").upper()
    path = event.get("rawPath") or event.get("requestContext", {}).get("http", {}).get("path") or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    if method == "GET" and path == "/health":
        return _json(200, {"ok": True})
    if method == "GET" and path == "/api/structure":
        return _json(200, catalog(get_store()))
    if method == "GET" and path in STATIC_FILES:
        filename, content_type = STATIC_FILES[path]
        return _file(STATIC / filename, content_type)
    if method == "POST" and path == "/api/lookup":
        return _lookup(event)
    if method == "OPTIONS":
        return _response(204, "", {"content-type": "text/plain"})
    return _json(404, {"error": "Not found."})


def _lookup(event: dict) -> dict:
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return _json(400, {"error": "Request body must be JSON."})
    text = str(payload.get("text", ""))
    if not text.strip():
        return _json(400, {"error": "Enter a Bible reference."})
    return _json(200, lookup_text(get_store(), text))


def _file(path: Path, content_type: str) -> dict:
    if not path.is_file():
        return _json(404, {"error": "Not found."})
    return _response(200, path.read_text(encoding="utf-8"), {"content-type": content_type, "cache-control": "no-store"})


def _json(status: int, payload: dict) -> dict:
    return _response(
        status,
        json.dumps(payload, ensure_ascii=False),
        {"content-type": "application/json; charset=utf-8"},
    )


def _response(status: int, body: str, headers: dict) -> dict:
    return {
        "statusCode": status,
        "headers": headers,
        "body": body,
        "isBase64Encoded": False,
    }
