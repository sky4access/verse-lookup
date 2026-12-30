"""Clean ESV markup for display and export. KRV text is returned unchanged."""

from __future__ import annotations

import re

OMITTED_ESV = "[This verse is omitted in the ESV.]"

_FOOTNOTE = re.compile(r"<f>.*?</f>", re.DOTALL)
_PAGE_BREAK = re.compile(r"</?pb\s*/?>")
_KEEP_INNER = re.compile(r"</?(?:t|J|i|e|n)>")
_SPACE = re.compile(r"\s+")


def clean_esv(content: str) -> str:
    if content is None or content.strip() == "":
        return OMITTED_ESV
    text = _FOOTNOTE.sub("", content)
    text = _PAGE_BREAK.sub(" ", text)
    text = _KEEP_INNER.sub("", text)
    text = _SPACE.sub(" ", text).strip()
    return text
