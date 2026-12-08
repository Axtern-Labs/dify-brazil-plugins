"""Clean text that comes from BrasilAPI before it reaches an LLM.

Fields such as company trade names, e-mails and NCM descriptions are free text controlled
by third parties, so they are a channel for indirect prompt injection. This cannot be
eliminated, only reduced:
- control and invisible format characters are removed (zero-width, bidi overrides and
  Unicode "tag" characters can hide instructions that a human reviewer would not see);
- line breaks and other whitespace runs become a single space, so a value cannot fake
  new prompt sections or chat turns;
- strings are truncated to MAX_TEXT characters.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

MAX_TEXT = 1000
_REMOVED_CATEGORIES = {"Cc", "Cf", "Co", "Cs", "Cn"}  # control, format, private use, surrogate, unassigned
_WHITESPACE = re.compile(r"\s+")


def clean_text(text: str, limit: int = MAX_TEXT) -> str:
    chars = []
    for c in text:
        if c.isspace():
            chars.append(" ")
        elif unicodedata.category(c) not in _REMOVED_CATEGORIES:
            chars.append(c)
    cleaned = _WHITESPACE.sub(" ", "".join(chars)).strip()
    return cleaned if len(cleaned) <= limit else cleaned[:limit].rstrip() + "…"


def clean(value: Any) -> Any:
    """Recursively clean every string in a JSON-like value (dict keys are ours and kept)."""
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value
