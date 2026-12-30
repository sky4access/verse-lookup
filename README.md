# Verse lookup

A page for looking up Korean (개역개정) and English (ESV) verses. Results can be downloaded as Markdown.

## Bible databases

`KRV.SQLite3` and `ESV.SQLite3` must be supplied locally. They are not in this repository.

The app opens them read-only. Set the paths before starting the server:

```bash
export KRV_PATH=/path/to/KRV.SQLite3
export ESV_PATH=/path/to/ESV.SQLite3
```

## Run

```bash
python3 server.py
```

Open http://127.0.0.1:8765

The server listens on localhost only. After a lookup, Download Markdown saves `verses.md`.

## Tests

```bash
python3 -m unittest tests/test_lookup.py
```

The lookup tests need the two SQLite files at the paths above, or at the default local paths used by the app.
