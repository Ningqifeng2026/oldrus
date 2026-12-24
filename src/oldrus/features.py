"""UD-aligned morphological feature model for Old Russian.

Feature names and values follow the Universal Dependencies (UD) FEATS
inventory wherever a counterpart exists, so that engine output can be compared
with gold annotations of the UD Old East Slavic treebanks (see
``docs/design.md`` §4). Features are intentionally language-specific only
where Old Russian requires it; everything here is plain ``str`` enum so that
``Morph.to_ud()`` yields UD-compatible key/value strings.

``Definite=Ind|Def`` (short vs long adjectival inflection) is the only feature
beyond the M0 list; it is part of the UD FEATS inventory and is needed for the
nominal paradigms (M1).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple


class Case(str, Enum):
    NOM = "Nom"
    ACC = "Acc"
    GEN = "Gen"
    DAT = "Dat"
    INS = "Ins"
    LOC = "Loc"
    VOC = "Voc"


class Number(str, Enum):
    SING = "Sing"
    DUAL = "Dual"
    PLUR = "Plur"


class Gender(str, Enum):
    MASC = "Masc"
    FEM = "Fem"
    NEUT = "Neut"


class Definite(str, Enum):
    IND = "Ind"
    DEF = "Def"


class Person(str, Enum):
    FIRST = "1"
    SECOND = "2"
    THIRD = "3"


class Tense(str, Enum):
    PRES = "Pres"
    PAST = "Past"
    AOR = "Aor"
    IMPF = "Impf"
    PERF = "Perf"
    PLUP = "Plup"


class Mood(str, Enum):
    IND = "Ind"
    IMP = "Imp"


class Voice(str, Enum):
    ACT = "Act"
    PASS = "Pass"


class Aspect(str, Enum):
    IMP = "Imp"
    PERF = "Perf"


class VerbForm(str, Enum):
    FIN = "Fin"
    INF = "Inf"
    PART = "Part"
    CONV = "Conv"


class Degree(str, Enum):
    POS = "Pos"
    CMP = "Cmp"
    SUP = "Sup"


FeatureType = type


# (attribute name on Morph, UD FEATS key, enum type)
# The order is also the canonical order used when a bundle is serialised into
# a grammar-table ``slot`` string (``Case=Nom|Number=Sing``).
_FIELDS: Tuple[Tuple[str, str, FeatureType], ...] = (
    ("case", "Case", Case),
    ("number", "Number", Number),
    ("gender", "Gender", Gender),
    ("definite", "Definite", Definite),
    ("person", "Person", Person),
    ("tense", "Tense", Tense),
    ("mood", "Mood", Mood),
    ("voice", "Voice", Voice),
    ("aspect", "Aspect", Aspect),
    ("verb_form", "VerbForm", VerbForm),
    ("degree", "Degree", Degree),
)

_KEY_TO_ATTR: Dict[str, str] = {key: attr for attr, key, _ in _FIELDS}
_ENUM_BY_VALUE: Dict[str, Dict[str, FeatureType]] = {
    key: {member.value: member for member in enum} for _, key, enum in _FIELDS
}


class SlotError(ValueError):
    """Raised for a malformed slot / UD feature value."""


def _coerce(key: str, value: Any) -> Optional[Any]:
    """Turn a string or enum member into the enum member for ``key``."""
    if value is None:
        return None
    enum = _ENUM_BY_VALUE[key]
    raw = value.value if isinstance(value, Enum) else str(value)
    if raw in ("", "-"):
        return None
    if raw not in enum:
        raise SlotError(
            "unknown value %r for %s (allowed: %s)" % (raw, key, ", ".join(enum))
        )
    return enum[raw]


@dataclass(frozen=True)
class Morph:
    """An underspecified bundle of morphological features.

    Unset features are omitted from :meth:`to_ud`. Keeping the bundle frozen
    and hashable lets it be used as a cache/dict key in grammar tables.
    """

    case: Optional[Case] = None
    number: Optional[Number] = None
    gender: Optional[Gender] = None
    definite: Optional[Definite] = None
    person: Optional[Person] = None
    tense: Optional[Tense] = None
    mood: Optional[Mood] = None
    voice: Optional[Voice] = None
    aspect: Optional[Aspect] = None
    verb_form: Optional[VerbForm] = None
    degree: Optional[Degree] = None

    def to_ud(self) -> Dict[str, str]:
        """Return a UD-FEATS-shaped mapping (only the features that are set)."""
        out: Dict[str, str] = {}
        for attr, key, _ in _FIELDS:
            value = getattr(self, attr)
            if value is not None:
                out[key] = value.value
        return out

    def is_empty(self) -> bool:
        return not self.to_ud()

    # ------------------------------------------------------------ serialisation
    def to_slot(self) -> str:
        """Canonical grammar-table slot string, e.g. ``Case=Nom|Number=Sing``."""
        return "|".join("%s=%s" % item for item in self.to_ud().items())

    @classmethod
    def from_slot(cls, slot: str) -> "Morph":
        """Parse ``Case=Nom|Number=Sing`` into a bundle."""
        out: Dict[str, Any] = {}
        text = slot.strip()
        if not text:
            return cls()
        for part in text.split("|"):
            if "=" not in part:
                raise SlotError("malformed slot component %r" % part)
            key, raw = part.split("=", 1)
            key, raw = key.strip(), raw.strip()
            attr = _KEY_TO_ATTR.get(key)
            if attr is None:
                raise SlotError("unknown feature %r in slot %r" % (key, slot))
            out[attr] = _coerce(key, raw)
        return cls(**out)

    @classmethod
    def from_ud(cls, mapping: Mapping[str, Any]) -> "Morph":
        """Build a bundle from a UD-style mapping; unknown keys are an error."""
        out: Dict[str, Any] = {}
        for key, raw in mapping.items():
            attr = _KEY_TO_ATTR.get(key)
            if attr is None:
                raise SlotError("unknown feature %r" % key)
            out[attr] = _coerce(key, raw)
        return cls(**out)

    # -------------------------------------------------------------- operations
    def with_(self, **changes: Any) -> "Morph":
        """Return a copy with some features replaced (``None`` unsets)."""
        coerced = {}
        for attr, value in changes.items():
            if attr not in _KEY_TO_ATTR.values():
                raise SlotError("unknown feature attribute %r" % attr)
            key = next(k for a, k, _ in _FIELDS if a == attr)
            coerced[attr] = _coerce(key, value) if value is not None else None
        return replace(self, **coerced)

    def matches(self, query: "Morph") -> bool:
        """True if this (candidate) bundle is compatible with ``query``.

        Every feature that is set on the *candidate* and on the *query* must
        agree; features left unset on the query are don't-cares.
        """
        for attr, _, _ in _FIELDS:
            mine = getattr(self, attr)
            theirs = getattr(query, attr)
            if mine is not None and theirs is not None and mine != theirs:
                return False
        return True


def set_feature_names(bundle: Morph) -> Tuple[str, ...]:
    """Attribute names of the features that are set on ``bundle``."""
    return tuple(attr for attr, _, _ in _FIELDS if getattr(bundle, attr) is not None)


def feature_table() -> List[Tuple[str, List[str]]]:
    """``(UD key, [allowed values])`` pairs, in declaration order."""
    return [(key, [member.value for member in enum]) for _, key, enum in _FIELDS]
