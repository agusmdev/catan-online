"""Which names players may not choose. The words are in ``names.txt``.

``app.user.profile`` asks for every name, whichever way it is set.

A name is compared letter by letter, so that the usual tricks do not help: look-alike
characters, repeated letters, and separators or capitals in between. Most entries count
only as whole words, because "Diputado", "Vergara" and "Calculo" are fine.
"""

import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from app.core.config import settings

Refusal = Literal["offensive", "reserved"]

_WORDS_FILE = Path(__file__).with_name("names.txt")
_SECTIONS = ("offensive", "reserved", "allowed")

_WORD = r"[a-zñ]{2,}|\*[a-zñ]{2,}\*"
_ENTRY = {
    "offensive": _WORD,
    "reserved": _WORD,
    "allowed": r"[a-zñ]{2,}(?: [a-zñ]{2,})*",
}

_NO_ACCENTS = str.maketrans("áéíóúü", "aeiouu")
# What players write in place of a letter. The alphabet of names is small
# (``app.user.profile``), so only digits and other plain letters are left.
_LOOK_ALIKES = {
    "a": "a4",
    "b": "b8",
    "c": "ck",
    "e": "e3",
    "g": "g69",
    "i": "i1",
    "l": "l1i",
    "o": "o0",
    "s": "s5",
    "t": "t7",
    "u": "uv",
    "z": "z2",
}
_BETWEEN = "[ _-]*"
_LETTER = "[a-zñ]"
# Before the capital of "LaPuta".
_NEW_WORD = re.compile(r"(?<=[a-zñáéíóúü])(?=[A-ZÑÁÉÍÓÚÜ])")


def refusal_of(name: str) -> Refusal | None:
    """Say why nobody may have this name, or None if it is fine."""
    offensive, reserved, allowed = _patterns()
    folded = allowed.sub(".", _fold(_NEW_WORD.sub(" ", name)))
    if _finds(offensive, folded):
        return "offensive"
    if _finds(reserved, folded) or _is_app(folded):
        return "reserved"
    return None


def _finds(words: re.Pattern[str], folded: str) -> bool:
    """A number is no word: "807" can be read as "bot", but nobody means it so."""
    return any(re.search(_LETTER, found[0]) for found in words.finditer(folded))


def _fold(text: str) -> str:
    return text.lower().translate(_NO_ACCENTS)


def _tricked(word: str) -> str:
    """A pattern for the word and the ways to disguise it."""
    letters = (f"[{_LOOK_ALIKES.get(c, re.escape(c))}]+" for c in word)
    return _BETWEEN.join(letters)


def _any_of(entries: list[str]) -> re.Pattern[str]:
    whole = [_tricked(e) for e in entries if not e.startswith("*")]
    inside = [_tricked(e.strip("*")) for e in entries if e.startswith("*")]
    # "xXputaXx" is a decorated word.
    parts = [f"(?<!{_LETTER})x*(?:{'|'.join(whole)})x*(?!{_LETTER})"] if whole else []
    return re.compile("|".join(parts + inside) or r"(?!)")


@lru_cache
def _patterns() -> tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    words = _read(_WORDS_FILE.read_text(encoding="utf-8"))
    allowed = "|".join(map(re.escape, words["allowed"])) or r"(?!)"
    return (
        _any_of(words["offensive"]),
        _any_of(words["reserved"]),
        re.compile(rf"(?<![a-zñ\d])(?:{allowed})(?![a-zñ\d])"),
    )


def _read(text: str) -> dict[str, list[str]]:
    """Raise on a line that is no entry: a typing mistake must not open the filter."""
    words: dict[str, list[str]] = {section: [] for section in _SECTIONS}
    section = None
    for number, line in enumerate(text.splitlines(), 1):
        entry = _fold(line.strip())
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("["):
            section = entry.strip("[]")
        elif section in words and re.fullmatch(_ENTRY[section], entry):
            words[section].append(entry)
            continue
        if section not in words:
            raise ValueError(f"{_WORDS_FILE.name}, line {number}: unknown section")
        if not entry.startswith("["):
            raise ValueError(f"{_WORDS_FILE.name}, line {number}: not a word")
    return words


def _is_app(folded: str) -> bool:
    """The whole name is that of the app, or of its team. "Rey de Catan" is fine."""
    app = "".join(re.findall(r"[a-zñ\d]", _fold(settings.APP_NAME)))
    team = f"(?:(?:equipo|team|cuenta){_BETWEEN}(?:de{_BETWEEN})?)?"
    edge = r"[ _\d-]*"
    return bool(app) and bool(
        re.fullmatch(f"{edge}{team}{_tricked(app)}{edge}", folded)
    )


# A broken file stops the server at the start, and not the first player who comes.
_patterns()
