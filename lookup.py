"""Read-only verse lookup against the KRV and ESV SQLite files."""

from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path

from books import BOOKS, BY_NUMBER
from markup import clean_esv
from parser import ParseError, ParsedRef, parse_list

DEFAULT_KRV = "/Users/dannykim/Projects/gobible/KRV.SQLite3"
DEFAULT_ESV = "/Users/dannykim/Projects/gobible/ESV.SQLite3"

TRANSLATION_LABEL = {"ko": "개역개정", "en": "ESV"}


def db_paths() -> tuple[Path, Path]:
    krv = Path(os.environ.get("KRV_PATH", DEFAULT_KRV))
    esv = Path(os.environ.get("ESV_PATH", DEFAULT_ESV))
    return krv, esv


def connect_readonly(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise FileNotFoundError(f"Bible database not found: {path}")
    uri = path.resolve().as_uri() + "?mode=ro"
    # The HTTP server handles requests on worker threads. Access is serialized below.
    connection = sqlite3.connect(uri, uri=True, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def verify_database(connection: sqlite3.Connection, label: str) -> None:
    books = connection.execute("SELECT COUNT(DISTINCT book) FROM bible").fetchone()[0]
    if books != 66:
        raise RuntimeError(f"{label} does not contain 66 books (found {books}).")


class BibleStore:
    def __init__(self, krv_path: Path | None = None, esv_path: Path | None = None) -> None:
        default_krv, default_esv = db_paths()
        self.krv_path = krv_path or default_krv
        self.esv_path = esv_path or default_esv
        self.krv = connect_readonly(self.krv_path)
        self.esv = connect_readonly(self.esv_path)
        verify_database(self.krv, "KRV")
        verify_database(self.esv, "ESV")
        self._lock = threading.Lock()

    def close(self) -> None:
        self.krv.close()
        self.esv.close()

    def connection_for(self, language: str) -> sqlite3.Connection:
        return self.krv if language == "ko" else self.esv

    def chapter_exists(self, language: str, book: int, chapter: int) -> bool:
        with self._lock:
            row = self.connection_for(language).execute(
                "SELECT 1 FROM bible WHERE book = ? AND chapter = ? LIMIT 1",
                (book, chapter),
            ).fetchone()
        return row is not None

    def chapter_verse_counts(self, language: str) -> dict[int, list[int]]:
        with self._lock:
            rows = self.connection_for(language).execute(
                """
                SELECT book, chapter, MAX(verse)
                FROM bible
                GROUP BY book, chapter
                ORDER BY book, chapter
                """
            ).fetchall()
        counts: dict[int, list[int]] = {}
        for row in rows:
            book = int(row[0])
            chapter = int(row[1])
            last_verse = int(row[2])
            chapters = counts.setdefault(book, [])
            if chapter != len(chapters) + 1:
                raise RuntimeError(
                    f"{language} book {book} is missing chapter {len(chapters) + 1}."
                )
            chapters.append(last_verse)
        return counts

    def fetch_verses(
        self, language: str, book: int, chapter: int, start: int, end: int
    ) -> list[sqlite3.Row]:
        with self._lock:
            return self.connection_for(language).execute(
                """
                SELECT verse, content FROM bible
                WHERE book = ? AND chapter = ? AND verse BETWEEN ? AND ?
                ORDER BY verse
                """,
                (book, chapter, start, end),
            ).fetchall()


def citation(parsed: ParsedRef) -> str:
    names = BY_NUMBER[parsed.book]
    name = names["ko"] if parsed.language == "ko" else names["en"]
    if parsed.is_range:
        return f"{name} {parsed.chapter}:{parsed.verse_start}-{parsed.verse_end}"
    return f"{name} {parsed.chapter}:{parsed.verse_start}"


def format_result(parsed: ParsedRef, verses: list[tuple[int, str]]) -> str:
    if not parsed.is_range:
        text = verses[0][1]
        return f"{text} ({citation(parsed)})"
    parts = [f"({number}) {text}" for number, text in verses]
    return f"{' '.join(parts)} ({citation(parsed)})"


def catalog(store: BibleStore) -> dict:
    """Book names plus chapter verse counts for the dropdown picker."""
    payload = {}
    for language, name_index in (("ko", 1), ("en", 2)):
        counts = store.chapter_verse_counts(language)
        books = []
        for entry in BOOKS:
            number = entry[0]
            chapters = counts.get(number)
            if not chapters:
                raise RuntimeError(f"{language} is missing book {number}.")
            books.append(
                {
                    "number": number,
                    "name": entry[name_index],
                    "chapters": chapters,
                }
            )
        payload[language] = books
    return payload


def lookup_text(store: BibleStore, text: str) -> dict:
    results = []
    languages: list[str] = []
    for item in parse_list(text):
        if isinstance(item, ParseError):
            results.append(
                {
                    "ok": False,
                    "input": item.raw,
                    "error": item.reason,
                    "line": f"{item.raw} — {item.reason}",
                }
            )
            continue
        resolved = resolve_reference(store, item)
        results.append(resolved)
        if resolved["ok"]:
            languages.append(item.language)

    unique = []
    for language in languages:
        label = TRANSLATION_LABEL[language]
        if label not in unique:
            unique.append(label)

    mixed = len(unique) > 1
    return {
        "results": results,
        "translations": unique,
        "mixed": mixed,
        "markdown": build_markdown(results, unique),
    }


def resolve_reference(store: BibleStore, parsed: ParsedRef) -> dict:
    if not store.chapter_exists(parsed.language, parsed.book, parsed.chapter):
        reason = "The chapter does not exist in that translation."
        return _error(parsed.raw, reason)

    rows = store.fetch_verses(
        parsed.language, parsed.book, parsed.chapter, parsed.verse_start, parsed.verse_end
    )
    found = {int(row["verse"]): row["content"] for row in rows}
    expected = list(range(parsed.verse_start, parsed.verse_end + 1))
    if any(number not in found for number in expected):
        reason = "The verse does not exist in that translation."
        return _error(parsed.raw, reason)

    cleaned: list[tuple[int, str]] = []
    for number in expected:
        content = found[number]
        if parsed.language == "en":
            content = clean_esv(content)
        cleaned.append((number, content))

    line = format_result(parsed, cleaned)
    return {
        "ok": True,
        "input": parsed.raw,
        "language": parsed.language,
        "translation": TRANSLATION_LABEL[parsed.language],
        "citation": citation(parsed),
        "text": line,
        "line": line,
    }


def _error(raw: str, reason: str) -> dict:
    return {
        "ok": False,
        "input": raw,
        "error": reason,
        "line": f"{raw} — {reason}",
    }


def build_markdown(results: list[dict], translations: list[str]) -> str:
    paragraphs = [item["line"] for item in results]
    if translations:
        paragraphs.append(", ".join(translations))
    elif results:
        paragraphs.append("")
    return "\n\n".join(paragraphs).rstrip() + ("\n" if paragraphs else "")
