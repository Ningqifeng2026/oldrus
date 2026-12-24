"""Orthography helpers: normalisation folds, stress marks, canonical alphabet.

Grammar tables store surface forms in the early Old Russian orthography used
throughout this project (``docs/design.md`` §3): yers ``ъ``/``ь``, jat ``ѣ``,
and the historical vowel letters already transcribed to their conventional
East Slavic equivalents (``ѧ > я``, ``ѫ > у``, ``ꙑ > ы``). Analysis accepts typed
input and applies a small set of documented, lossy *folds* so that a user who
types ``оу`` (the digraph spelling of ``у``), ``ꙗ``, ``і`` or puts an acute
accent on a vowel still finds the form. Every applied fold is reported.

Nothing here is a historical claim by itself; it is input convenience.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import List, Optional, Tuple

#: Combining acute accent used to mark stress in learner-facing input.
STRESS_MARKS = ("\u0301", "\u0341")

#: Ordered normalisation folds: (from, to, label). ``оу`` is handled first so
#: that the digraph is folded as a unit.
FOLDS: Tuple[Tuple[str, str, str], ...] = (
    ("оу", "у", "оу -> у (digraph spelling of у)"),
    ("ꙗ", "я", "ꙗ -> я"),
    ("ѧ", "я", "ѧ -> я"),
    ("ѩ", "я", "ѩ -> я"),
    ("ѭ", "ю", "ѭ -> ю"),
    ("ѫ", "у", "ѫ -> у"),
    ("ꙑ", "ы", "ꙑ -> ы"),
    ("і", "и", "і -> и"),
    ("ї", "и", "ї -> и"),
    ("ѥ", "е", "ѥ -> е"),
)

#: The canonical lowercase alphabet of the grammar tables (early orthography,
#: no stress marks, no variant letters).
ALPHABET = frozenset("абвгдежзиклмнопрстуфхцчшщъыьѣюя")

VOWELS = frozenset("аеиоуыѣюя")


@dataclass(frozen=True)
class Normalized:
    """Result of :func:`normalize`: the folded form and what was done."""

    form: str
    folds: Tuple[str, ...] = ()

    @property
    def changed(self) -> bool:
        return bool(self.folds)


def strip_stress(text: str) -> str:
    """Remove combining stress marks (the base letters stay)."""
    text = unicodedata.normalize("NFC", text)
    return "".join(ch for ch in text if ch not in STRESS_MARKS)


def normalize(text: str) -> Normalized:
    """Fold user input to the table spelling and report the folds applied.

    Steps: NFC, strip stress marks, strip surrounding whitespace, lowercase,
    then apply :data:`FOLDS` in order.
    """
    folds: List[str] = []
    form = unicodedata.normalize("NFC", text)
    stripped = strip_stress(form)
    if stripped != form:
        folds.append("stress mark removed")
        form = stripped
    stripped = form.strip()
    if stripped != form:
        folds.append("whitespace trimmed")
        form = stripped
    lowered = form.lower()
    if lowered != form:
        folds.append("lowercased")
        form = lowered
    for old, new, label in FOLDS:
        if old in form:
            form = form.replace(old, new)
            folds.append(label)
    return Normalized(form, tuple(folds))


def stress_index(text: str) -> Optional[int]:
    """1-based index of the stressed vowel, or ``None`` if no stress mark.

    ``text`` is NFC-normalised first; a stress mark combines with the vowel
    before it. The index counts base characters only (combining marks are not
    counted), matching the 1-based ``stress`` convention used by the author's
    Russian learner tools.
    """
    text = unicodedata.normalize("NFC", text)
    position = 0
    index = 0
    while position < len(text):
        ch = text[position]
        if unicodedata.combining(ch):
            position += 1
            continue
        index += 1
        nxt = text[position + 1] if position + 1 < len(text) else ""
        if ch in VOWELS and nxt in STRESS_MARKS:
            return index
        position += 1
    return None


def is_canonical(form: str) -> bool:
    """True if ``form`` uses only the canonical table alphabet."""
    return bool(form) and all(ch in ALPHABET for ch in form)
