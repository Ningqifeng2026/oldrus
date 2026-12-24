"""Loading and structural validation of the declarative grammar tables.

The source of truth for M1 is the ``grammar/`` directory at the repository
root:

* ``lemmas.tsv``      one row per lexeme (nominal M1: NOUN, ADJ, PRON, NUM);
* ``paradigms/*.tsv`` ending paradigms, one file per class (``o-m.tsv`` ...);
* ``pronouns.tsv``    explicit pronoun / numeral forms (table lookup);
* ``alternations.tsv`` the stem-alternation rule ids used by paradigms.

Every row carries a ``source`` key naming an entry in ``docs/references.md``;
this is enforced here against :data:`SOURCE_KEYS` (a test additionally checks
that every key really is documented). The engine never touches the network.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from . import orthography, phonology
from .features import (
    Definite,
    Gender,
    Morph,
    SlotError,
    feature_table,
)

#: Reference keys that grammar rows may cite (must exist in docs/references.md).
SOURCE_KEYS = frozenset({"WIKT-ORV", "IVANOV-1990", "ZALIZNYAK-2004"})

POS_VALUES = frozenset({"NOUN", "ADJ", "PRON", "NUM"})
GENDER_VALUES = frozenset(member.value for member in Gender)

LEMMA_COLUMNS = (
    "lemma",
    "pos",
    "paradigm",
    "gender",
    "aspect",
    "gloss_en",
    "gloss_zh",
    "source",
    "notes",
)
PARADIGM_COLUMNS = ("slot", "ending", "rule", "primary", "source")
PRONOUN_COLUMNS = ("lemma", "pos", "slot", "form", "primary", "source")
ALTERNATION_COLUMNS = ("rule_id", "operator", "pattern", "description", "source")

_PRIMARY = {"0": False, "1": True}

#: Feature keys a paradigm may carry, by lexical category.
_NOUN_KEYS = frozenset({"Case", "Number"})
_ADJ_KEYS = frozenset({"Case", "Number", "Gender", "Definite"})


class TableError(ValueError):
    """A grammar table is malformed or internally inconsistent."""


@dataclass(frozen=True)
class Entry:
    """One lexeme from ``lemmas.tsv``."""

    lemma: str
    pos: str
    paradigm: str
    gender: Optional[Gender]
    aspect: str
    gloss_en: str
    gloss_zh: str
    source: str
    notes: str


@dataclass(frozen=True)
class ParadigmRow:
    """One slot of an ending paradigm (``paradigms/<id>.tsv``)."""

    paradigm: str
    slot: str
    features: Morph
    ending: str
    rule: str
    primary: bool
    source: str


@dataclass(frozen=True)
class PronRow:
    """One explicit form of a pronoun/numeral (``pronouns.tsv``)."""

    lemma: str
    pos: str
    slot: str
    features: Morph
    form: str
    primary: bool
    source: str


@dataclass(frozen=True)
class Alternation:
    """One stem-alternation rule id (``alternations.tsv``)."""

    rule_id: str
    operator: str
    pattern: str
    description: str
    source: str


@dataclass(frozen=True)
class Form:
    """A generated (or analysed) surface form with provenance."""

    lemma: str
    pos: str
    features: Morph
    form: str
    primary: bool
    paradigm: str
    source: str
    rule: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "lemma": self.lemma,
            "pos": self.pos,
            "features": self.features.to_ud(),
            "form": self.form,
            "primary": self.primary,
            "paradigm": self.paradigm,
            "rule": self.rule,
            "source": self.source,
        }


def find_grammar_dir() -> Path:
    """Locate the ``grammar/`` directory.

    Order: ``$OLDRUS_GRAMMAR``; ``<repo>/grammar`` next to the ``src`` layout
    (works for editable installs and source checkouts); ``share/oldrus/grammar``
    under the active prefix (wheel installs install the tables there).
    """
    candidates: List[Path] = []
    env = os.environ.get("OLDRUS_GRAMMAR")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve()
    candidates.append(here.parents[2] / "grammar")
    candidates.append(Path(sys.prefix) / "share" / "oldrus" / "grammar")
    for candidate in candidates:
        if (candidate / "lemmas.tsv").is_file():
            return candidate
    raise TableError(
        "cannot find the grammar tables (looked in: %s); set OLDRUS_GRAMMAR"
        % ", ".join(str(c) for c in candidates)
    )


def _read_tsv(path: Path, columns: Sequence[str]) -> List[Tuple[int, Dict[str, str]]]:
    """Read a tab-separated table and check its header and column counts."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise TableError("missing grammar table: %s" % path) from exc
    lines = [line for line in text.splitlines() if line.strip() != ""]
    if not lines:
        raise TableError("%s: empty file" % path.name)
    header = lines[0].split("\t")
    if tuple(header) != tuple(columns):
        raise TableError(
            "%s: header is %r, expected %r" % (path.name, header, list(columns))
        )
    rows: List[Tuple[int, Dict[str, str]]] = []
    for number, line in enumerate(lines[1:], start=2):
        parts = line.split("\t")
        if len(parts) != len(columns):
            raise TableError(
                "%s:%d: expected %d columns, got %d"
                % (path.name, number, len(columns), len(parts))
            )
        rows.append((number, dict(zip(columns, parts))))
    return rows


def _check_source(source: str, where: str) -> str:
    if not source:
        raise TableError("%s: empty source key" % where)
    if source not in SOURCE_KEYS:
        raise TableError(
            "%s: unknown source key %r (allowed: %s)"
            % (where, source, ", ".join(sorted(SOURCE_KEYS)))
        )
    return source


def _parse_primary(raw: str, where: str) -> bool:
    if raw not in _PRIMARY:
        raise TableError("%s: primary must be 0 or 1, got %r" % (where, raw))
    return _PRIMARY[raw]


def _parse_slot(slot: str, where: str) -> Morph:
    try:
        return Morph.from_slot(slot)
    except SlotError as exc:
        raise TableError("%s: %s" % (where, exc)) from exc


class Lexicon:
    """The complete M1 grammar: entries, paradigms, pronoun table, rules."""

    def __init__(
        self,
        root: Path,
        entries: Dict[str, Entry],
        paradigms: Dict[str, Tuple[ParadigmRow, ...]],
        pronoun_rows: Dict[str, Tuple[PronRow, ...]],
        alternations: Dict[str, Alternation],
    ) -> None:
        self.root = root
        self.entries = entries
        self.paradigms = paradigms
        self.pronoun_rows = pronoun_rows
        self.alternations = alternations
        self._forms: Dict[str, Tuple[Form, ...]] = {}
        self._index: Optional[Dict[str, Tuple[Form, ...]]] = None

    @property
    def rule_ops(self) -> Dict[str, str]:
        """Rule id -> operator name mapping from ``alternations.tsv``."""
        return {rule_id: rule.operator for rule_id, rule in self.alternations.items()}

    # ------------------------------------------------------------------ load
    @classmethod
    def load(cls, grammar_dir: Optional[Path] = None) -> "Lexicon":
        root = Path(grammar_dir) if grammar_dir is not None else find_grammar_dir()
        lex = cls(root, {}, {}, {}, {})
        lex._load_alternations()
        lex._load_paradigms()
        lex._load_lemmas()
        lex._load_pronouns()
        lex._check_entries()
        return lex

    def _load_alternations(self) -> None:
        for line, row in _read_tsv(self.root / "alternations.tsv", ALTERNATION_COLUMNS):
            rule_id = row["rule_id"]
            where = "alternations.tsv:%d" % line
            if not rule_id:
                raise TableError("%s: empty rule_id" % where)
            if rule_id in self.alternations:
                raise TableError("%s: duplicate rule_id %r" % (where, rule_id))
            if row["operator"] not in phonology.OPERATORS:
                raise TableError(
                    "%s: unknown operator %r (known: %s)"
                    % (where, row["operator"], ", ".join(sorted(phonology.OPERATORS)))
                )
            self.alternations[rule_id] = Alternation(
                rule_id=rule_id,
                operator=row["operator"],
                pattern=row["pattern"],
                description=row["description"],
                source=_check_source(row["source"], where),
            )

    def _load_paradigms(self) -> None:
        directory = self.root / "paradigms"
        paths = sorted(directory.glob("*.tsv")) if directory.is_dir() else []
        if not paths:
            raise TableError("no paradigm tables under %s" % directory)
        for path in paths:
            paradigm = path.stem
            rows: List[ParadigmRow] = []
            for line, row in _read_tsv(path, PARADIGM_COLUMNS):
                where = "paradigms/%s:%d" % (path.name, line)
                features = _parse_slot(row["slot"], where)
                rule = row["rule"]
                if rule and rule not in self.alternations:
                    raise TableError(
                        "%s: unknown alternation rule %r (not in alternations.tsv)"
                        % (where, rule)
                    )
                rows.append(
                    ParadigmRow(
                        paradigm=paradigm,
                        slot=row["slot"],
                        features=features,
                        ending=row["ending"],
                        rule=rule,
                        primary=_parse_primary(row["primary"], where),
                        source=_check_source(row["source"], where),
                    )
                )
            by_slot: Dict[str, List[ParadigmRow]] = {}
            for r in rows:
                by_slot.setdefault(r.slot, []).append(r)
            for slot, group in by_slot.items():
                primaries = [r for r in group if r.primary]
                if len(primaries) != 1:
                    raise TableError(
                        "paradigm %s: slot %s has %d primary rows (need exactly 1)"
                        % (paradigm, slot, len(primaries))
                    )
            keysets = {frozenset(r.features.to_ud()) for r in rows}
            if len(keysets) != 1:
                raise TableError(
                    "paradigm %s: slots disagree on feature keys: %s"
                    % (paradigm, sorted(sorted(k) for k in keysets))
                )
            if not any(
                r.features.case is not None
                and r.features.case.value == "Nom"
                and r.features.number is not None
                and r.features.number.value == "Sing"
                and r.primary
                for r in rows
            ):
                raise TableError(
                    "paradigm %s: no primary Nom.Sg base row" % paradigm
                )
            self.paradigms[paradigm] = tuple(rows)

    def _load_lemmas(self) -> None:
        for line, row in _read_tsv(self.root / "lemmas.tsv", LEMMA_COLUMNS):
            where = "lemmas.tsv:%d" % line
            lemma = row["lemma"]
            if not orthography.is_canonical(lemma):
                raise TableError(
                    "%s: lemma %r is not in the canonical alphabet "
                    "(or has stress marks / capitals)" % (where, lemma)
                )
            if lemma in self.entries:
                raise TableError("%s: duplicate lemma %r" % (where, lemma))
            pos = row["pos"]
            if pos not in POS_VALUES:
                raise TableError(
                    "%s: pos must be one of %s, got %r"
                    % (where, ", ".join(sorted(POS_VALUES)), pos)
                )
            paradigm = row["paradigm"]
            if paradigm != "pron" and paradigm not in self.paradigms:
                raise TableError("%s: unknown paradigm %r" % (where, paradigm))
            if pos in ("NOUN", "ADJ") and paradigm == "pron":
                raise TableError(
                    "%s: %s lemma %r cannot use paradigm 'pron'" % (where, pos, lemma)
                )
            if pos == "PRON" and paradigm != "pron":
                raise TableError(
                    "%s: PRON lemma %r must use paradigm 'pron'" % (where, lemma)
                )
            if paradigm != "pron":
                keys = frozenset(
                    {key for row_ in self.paradigms[paradigm] for key in row_.features.to_ud()}
                )
                if pos == "NOUN" and keys != _NOUN_KEYS:
                    raise TableError(
                        "%s: NOUN paradigm %s must carry exactly Case+Number, has %s"
                        % (where, paradigm, ", ".join(sorted(keys)))
                    )
                if pos == "ADJ" and keys != _ADJ_KEYS:
                    raise TableError(
                        "%s: ADJ paradigm %s must carry exactly Case+Number+Gender+"
                        "Definite, has %s" % (where, paradigm, ", ".join(sorted(keys)))
                    )
                if pos == "NUM" and keys != _ADJ_KEYS:
                    raise TableError(
                        "%s: NUM lemma %r outside 'pron' must decline adjectivally "
                        "(Case+Number+Gender+Definite)" % (where, lemma)
                    )
            gender_raw = row["gender"]
            gender: Optional[Gender] = None
            if gender_raw:
                if gender_raw not in GENDER_VALUES:
                    raise TableError(
                        "%s: gender must be empty or one of %s, got %r"
                        % (where, ", ".join(sorted(GENDER_VALUES)), gender_raw)
                    )
                gender = Gender(gender_raw)
            if pos == "NOUN" and gender is None:
                raise TableError("%s: NOUN lemma %r needs a gender" % (where, lemma))
            if pos != "NOUN" and gender is not None:
                raise TableError(
                    "%s: %s lemma %r must leave the gender column empty "
                    "(gender of these forms is in the slot)" % (where, pos, lemma)
                )
            if not row["gloss_en"] or not row["gloss_zh"]:
                raise TableError("%s: %r needs both gloss_en and gloss_zh" % (where, lemma))
            self.entries[lemma] = Entry(
                lemma=lemma,
                pos=pos,
                paradigm=paradigm,
                gender=gender,
                aspect=row["aspect"],
                gloss_en=row["gloss_en"],
                gloss_zh=row["gloss_zh"],
                source=_check_source(row["source"], where),
                notes=row["notes"],
            )

    def _load_pronouns(self) -> None:
        buckets: Dict[str, List[PronRow]] = {}
        for line, row in _read_tsv(self.root / "pronouns.tsv", PRONOUN_COLUMNS):
            where = "pronouns.tsv:%d" % line
            lemma = row["lemma"]
            entry = self.entries.get(lemma)
            if entry is None:
                raise TableError("%s: lemma %r is not listed in lemmas.tsv" % (where, lemma))
            if entry.paradigm != "pron":
                raise TableError(
                    "%s: lemma %r uses paradigm %r, not 'pron'"
                    % (where, lemma, entry.paradigm)
                )
            if row["pos"] != entry.pos:
                raise TableError(
                    "%s: pos %r disagrees with lemmas.tsv (%r)"
                    % (where, row["pos"], entry.pos)
                )
            if not row["form"] or not orthography.is_canonical(row["form"].lower()):
                raise TableError("%s: form %r is not in the canonical alphabet" % (where, row["form"]))
            features = _parse_slot(row["slot"], where)
            buckets.setdefault(lemma, []).append(
                PronRow(
                    lemma=lemma,
                    pos=row["pos"],
                    slot=row["slot"],
                    features=features,
                    form=row["form"],
                    primary=_parse_primary(row["primary"], where),
                    source=_check_source(row["source"], where),
                )
            )
        for lemma, rows in buckets.items():
            by_slot: Dict[str, List[PronRow]] = {}
            for r in rows:
                by_slot.setdefault(r.slot, []).append(r)
            for slot, group in by_slot.items():
                primaries = [r for r in group if r.primary]
                if len(primaries) != 1:
                    raise TableError(
                        "pronouns.tsv: %s %s has %d primary rows (need exactly 1)"
                        % (lemma, slot, len(primaries))
                    )
            self.pronoun_rows[lemma] = tuple(rows)

    def _check_entries(self) -> None:
        from . import nominal  # local import: nominal depends on these dataclasses

        for lemma, entry in self.entries.items():
            if entry.paradigm == "pron":
                if lemma not in self.pronoun_rows:
                    raise TableError(
                        "lemmas.tsv: %r uses paradigm 'pron' but has no rows in "
                        "pronouns.tsv" % lemma
                    )
                continue
            if lemma in self.pronoun_rows:
                raise TableError("pronouns.tsv: %r has rows but is not a pron entry" % lemma)
            try:
                nominal.stem_of(self, entry)
            except ValueError as exc:
                raise TableError("lemmas.tsv: %r: %s" % (lemma, exc)) from exc

    # -------------------------------------------------------------- accessors
    def __len__(self) -> int:
        return len(self.entries)

    def __contains__(self, lemma: object) -> bool:
        return lemma in self.entries

    def entry(self, lemma: str) -> Entry:
        try:
            return self.entries[lemma]
        except KeyError:
            raise KeyError("unknown lemma %r (not in the M1 lexicon)" % lemma) from None

    def all_forms(self, lemma: str) -> Tuple[Form, ...]:
        """Every generated form of ``lemma`` (cached)."""
        if lemma not in self._forms:
            from . import nominal

            entry = self.entry(lemma)
            self._forms[lemma] = tuple(nominal.build_forms(self, entry))
        return self._forms[lemma]

    def index(self) -> Dict[str, Tuple[Form, ...]]:
        """Surface form -> all analyses, deterministic order, built once."""
        if self._index is None:
            index: Dict[str, List[Form]] = {}
            for lemma in self.entries:
                for form in self.all_forms(lemma):
                    index.setdefault(form.form, []).append(form)
            self._index = {
                key: tuple(
                    sorted(
                        value,
                        key=lambda f: (
                            not f.primary,
                            f.lemma,
                            f.features.to_slot(),
                            f.form,
                        ),
                    )
                )
                for key, value in index.items()
            }
        return self._index

    def stats(self) -> Dict[str, object]:
        """Counts used by ``oldrus lexicon --stats`` and the README."""
        by_pos: Dict[str, int] = {}
        by_paradigm: Dict[str, int] = {}
        for entry in self.entries.values():
            by_pos[entry.pos] = by_pos.get(entry.pos, 0) + 1
            by_paradigm[entry.paradigm] = by_paradigm.get(entry.paradigm, 0) + 1
        forms = sum(len(self.all_forms(lemma)) for lemma in self.entries)
        sources: Dict[str, int] = {}
        for entry in self.entries.values():
            sources[entry.source] = sources.get(entry.source, 0) + 1
        return {
            "lemmas": len(self.entries),
            "by_pos": dict(sorted(by_pos.items())),
            "by_paradigm": dict(sorted(by_paradigm.items())),
            "paradigms": len(self.paradigms),
            "paradigm_rows": sum(len(rows) for rows in self.paradigms.values()),
            "pronoun_rows": sum(len(rows) for rows in self.pronoun_rows.values()),
            "alternations": len(self.alternations),
            "forms": forms,
            "surface_forms": len(self.index()),
            "lemma_sources": dict(sorted(sources.items())),
        }


_DEFAULT: Optional[Lexicon] = None


def load_lexicon(grammar_dir: Optional[Path] = None) -> Lexicon:
    """Load the grammar tables; the default location is cached per process."""
    global _DEFAULT
    if grammar_dir is not None:
        return Lexicon.load(Path(grammar_dir))
    if _DEFAULT is None:
        _DEFAULT = Lexicon.load()
    return _DEFAULT
