"""oldrus — a declarative morphology engine for Old Russian (11th–14th c.).

M0 skeleton: only the UD-aligned feature model, version metadata and a CLI
stub exist. Grammar tables, generation and analysis land in M1 (see
``docs/design.md``).
"""
from __future__ import annotations

from .features import (
    Aspect,
    Case,
    Degree,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    Tense,
    VerbForm,
    Voice,
)

__version__ = "0.0.1"

__all__ = [
    "Aspect",
    "Case",
    "Degree",
    "Gender",
    "Mood",
    "Morph",
    "Number",
    "Person",
    "Tense",
    "VerbForm",
    "Voice",
    "__version__",
]
