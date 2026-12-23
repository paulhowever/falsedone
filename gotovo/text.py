"""Words of a Russian text: normal form, and whether a text names a thing."""

from __future__ import annotations

import re
from collections.abc import Iterable

_WORD_RE = re.compile(r"\w+")


def norm(text: str) -> str:
    """Lower case, «ё» as «е», every character at its old position (so spans in both texts agree)."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in text).replace("ё", "е")


def words(text: str) -> list[str]:
    return _WORD_RE.findall(norm(text))


def has_key(text: str, key: str) -> bool:
    """A key is the beginning of a word («лаб» finds «лабу», «лабораторная»); a number is a whole word."""
    if key.isdigit():
        return key in words(text)
    return any(w.startswith(key) for w in words(text))


def names_any(text: str, keys: Iterable[str]) -> bool:
    return any(has_key(text, k) for k in keys)


def names_all(text: str, keys: Iterable[str]) -> bool:
    return all(has_key(text, k) for k in keys)
