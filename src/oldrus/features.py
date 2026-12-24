"""UD-aligned morphological feature model for Old Russian.

Feature names and values follow the Universal Dependencies (UD) FEATS
inventory wherever a counterpart exists, so that engine output can be compared
with gold annotations of the UD Old East Slavic treebanks (see
``docs/design.md`` §4). Features are intentionally language-specific only
where Old Russian requires it; everything here is plain ``str`` enum so that
``Morph.to_ud()`` yields UD-compatible key/value strings.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple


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
_FIELDS: Tuple[Tuple[str, str, FeatureType], ...] = (
    ("case", "Case", Case),
    ("number", "Number", Number),
    ("gender", "Gender", Gender),
    ("person", "Person", Person),
    ("tense", "Tense", Tense),
    ("mood", "Mood", Mood),
    ("voice", "Voice", Voice),
    ("aspect", "Aspect", Aspect),
    ("verb_form", "VerbForm", VerbForm),
    ("degree", "Degree", Degree),
)


@dataclass(frozen=True)
class Morph:
    """An underspecified bundle of morphological features.

    Unset features are omitted from :meth:`to_ud`. Keeping the bundle frozen
    and hashable lets it be used as a cache/dict key in grammar tables.
    """

    case: Optional[Case] = None
    number: Optional[Number] = None
    gender: Optional[Gender] = None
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


def feature_table() -> List[Tuple[str, List[str]]]:
    """``(UD key, [allowed values])`` pairs, in declaration order."""
    return [(key, [member.value for member in enum]) for _, key, enum in _FIELDS]
