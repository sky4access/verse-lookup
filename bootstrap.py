"""Download Bible SQLite files from private S3 before the server starts."""

from __future__ import annotations

import os
from pathlib import Path

OBJECTS = (
    ("bible/KRV.SQLite3", "KRV_PATH", "KRV.SQLite3"),
    ("bible/ESV.SQLite3", "ESV_PATH", "ESV.SQLite3"),
)


def download_bible_files() -> None:
    """Fetch both SQLite objects when BIBLE_BUCKET is set. Local runs skip this."""
    bucket = os.environ.get("BIBLE_BUCKET", "").strip()
    if not bucket:
        return

    import boto3

    dest_dir = Path(os.environ.get("BIBLE_DIR", "/data"))
    dest_dir.mkdir(parents=True, exist_ok=True)
    client = boto3.client("s3")
    for key, env_name, filename in OBJECTS:
        dest = dest_dir / filename
        client.download_file(bucket, key, str(dest))
        dest.chmod(0o444)
        os.environ[env_name] = str(dest)
