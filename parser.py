"""Parse one Bible reference or a comma/newline-separated list."""

from __future__ import annotations

import re
from dataclasses import dataclass

from books import ALIAS_INDEX, ONE_CHAPTER_BOOKS, normalize_alias

HANGUL = re.compile(r"[\uac00-\ud7a3]")
LATIN = re.compile(r"[A-Za-z]")
# Hyphen, en dash, em dash, and tilde all mark a same-chapter range.
RANGE_SPLIT = re.compile(r"\s*[-–—~]\s*")


@dataclass
class ParsedRef:
    raw: str
    book: int
    language: str  # "ko" or "en"
    chapter: int
    verse_start: int
    verse_end: int

    @property
    def is_range(self) -> bool:
        return self.verse_start != self.verse_end


@dataclass
class ParseError:
    raw: str
    reason: str


def split_references(text: str) -> list[str]:
    parts: list[str] = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        for piece in line.split(","):
            item = piece.strip()
            if item:
                parts.append(item)
    return parts


def parse_list(text: str) -> list[ParsedRef | ParseError]:
    return [parse_reference(item) for item in split_references(text)]


def parse_reference(raw: str) -> ParsedRef | ParseError:
    text = " ".join(raw.strip().split())
    if not text:
        return ParseError(raw, "The chapter or verse is missing, or is not a number.")

    if HANGUL.search(text) and LATIN.search(text):
        return ParseError(raw, "The same text mixes a Korean book name with an English one.")

    normalized = normalize_alias(text)
    matched = match_book(normalized)
    if matched is None:
        return ParseError(raw, "The book name is not recognized.")

    book, language, rest = matched
    if not rest:
        return ParseError(raw, "The reference asks for a whole chapter, or for a whole book.")
    return parse_location(raw, book, language, rest)


def match_book(normalized: str) -> tuple[int, str, str] | None:
    """Match the longest alias at the start of a normalized reference."""
    compact = normalized.replace(" ", "")
    for alias, number, language in ALIAS_INDEX:
        spaced_hit = _prefix_rest(normalized, alias)
        if spaced_hit is not None:
            return number, language, spaced_hit
        compact_alias = alias.replace(" ", "")
        compact_hit = _prefix_rest(compact, compact_alias)
        if compact_hit is not None:
            return number, language, compact_hit
    return None


def _prefix_rest(source: str, alias: str) -> str | None:
    if not alias or not source.startswith(alias):
        return None
    rest = source[len(alias) :]
    if rest == "":
        return ""
    # The alias must end at a boundary, so "jud" does not steal "jude"
    # and "요" does not steal a longer name that was not matched first.
    if rest[0].isdigit() or rest[0] in ":~-–—" or rest[0] == " ":
        return rest.strip()
    return None


def parse_location(raw: str, book: int, language: str, rest: str) -> ParsedRef | ParseError:
    rest = rest.replace("–", "-").replace("—", "-").replace("~", "-")
    pieces = [piece.strip() for piece in RANGE_SPLIT.split(rest)]
    if len(pieces) > 2 or any(piece == "" for piece in pieces):
        return ParseError(raw, "The chapter or verse is missing, or is not a number.")

    start = parse_point(pieces[0], book, role="start")
    if isinstance(start, str):
        return ParseError(raw, start)
    start_chapter, start_verse, start_explicit_chapter = start

    if len(pieces) == 1:
        return ParsedRef(raw, book, language, start_chapter, start_verse, start_verse)

    # A multi-chapter book written as "John 1-12" is a chapter span, not a verse range.
    if not start_explicit_chapter and book not in ONE_CHAPTER_BOOKS:
        return ParseError(raw, "The reference asks for a whole chapter, or for a whole book.")

    end = parse_point(pieces[1], book, role="end", default_chapter=start_chapter)
    if isinstance(end, str):
        return ParseError(raw, end)
    end_chapter, end_verse, _end_explicit = end

    if end_chapter != start_chapter:
        return ParseError(raw, "The range crosses a chapter boundary.")
    if end_verse < start_verse:
        return ParseError(raw, "The range ends before it starts.")
    return ParsedRef(raw, book, language, start_chapter, start_verse, end_verse)


def parse_point(
    text: str,
    book: int,
    role: str,
    default_chapter: int | None = None,
) -> tuple[int, int, bool] | str:
    text = text.strip()
    if not text:
        return "The chapter or verse is missing, or is not a number."

    if ":" in text:
        chapter_text, _, verse_text = text.partition(":")
        chapter_text = chapter_text.strip()
        verse_text = verse_text.strip()
        if not chapter_text.isdigit() or not verse_text.isdigit():
            return "The chapter or verse is missing, or is not a number."
        chapter = int(chapter_text)
        verse = int(verse_text)
        if chapter < 1 or verse < 1:
            return "The chapter or verse is missing, or is not a number."
        return chapter, verse, True

    if not text.isdigit():
        return "The chapter or verse is missing, or is not a number."
    number = int(text)
    if number < 1:
        return "The chapter or verse is missing, or is not a number."

    if role == "end" and default_chapter is not None:
        # Bare end verse, including a repeated chapter written without a colon: rare, treat as verse.
        return default_chapter, number, False

    if book in ONE_CHAPTER_BOOKS:
        return 1, number, False

    return "The reference asks for a whole chapter, or for a whole book."
