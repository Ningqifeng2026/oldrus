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

POS_VALUES = frozenset({"NOUN", "ADJ", "PRON", "NUM", "VERB"})
ASPECT_VALUES = frozenset({"Imp", "Perf"})
STEM_NAMES = frozenset({"past", "pres", "lpart"})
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
#: M2 verb tables.  ``verbs.tsv`` is the verb lexicon (one row per verb);
#: ``verb_paradigms/<class>.tsv`` are ending tables (slot, stem, ...);
#: ``verb_forms.tsv`` holds explicit forms of the irregular verbs.
VERB_COLUMNS = (
    "lemma",
    "pos",
    "paradigm",
    "aspect",
    "stem_past",
    "stem_pres",
    "stem_lpart",
    "gloss_en",
    "gloss_zh",
    "source",
    "notes",
)
VERB_PARADIGM_COLUMNS = ("slot", "stem", "ending", "rule", "primary", "source")
VERB_FORM_COLUMNS = ("lemma", "slot", "form", "primary", "source")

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
class VerbParadigmRow:
    """One slot of a verb ending table (``verb_paradigms/<class>.tsv``)."""

    paradigm: str
    slot: str
    features: Morph
    stem: str
    ending: str
    rule: str
    primary: bool
    source: str

@dataclass(frozen=True)
class VerbFormRow:
    """One explicit form of an irregular verb (``verb_forms.tsv``)."""

    lemma: str
    slot: str
    features: Morph
    form: str
    primary: bool
    source: str

@dataclass(frozen=True)
class VerbStems:
    """The three stems of one verb (``verbs.tsv``).

    ``past`` feeds the aorist, imperfect, past participles and (by default)
    the l-participle; ``pres`` feeds the present, imperative, present
    participles and the class II imperfect; ``lpart`` is the l-participle
    stem (it equals ``past`` unless the verb has a special one, e.g.
    вести > велъ, быти > былъ).
    """

    past: str
    pres: str
    lpart: str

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
        self.verb_paradigms: Dict[str, Tuple[VerbParadigmRow, ...]] = {}
        self.verb_stems: Dict[str, VerbStems] = {}
        self.verb_forms: Dict[str, Tuple[VerbFormRow, ...]] = {}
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
        lex._load_verb_paradigms()
        lex._load_lemmas()
        lex._load_pronouns()
        lex._load_verbs()
        lex._load_verb_forms()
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

    def _load_verb_paradigms(self) -> None:
        """Load ``verb_paradigms/*.tsv`` (one ending table per verb class)."""
        directory = self.root / "verb_paradigms"
        if not directory.is_dir():
            raise TableError("verb_paradigms directory not found under %s" % self.root)
        paths = sorted(directory.glob("*.tsv"))
        if not paths:
            raise TableError("verb_paradigms: no *.tsv tables under %s" % directory)
        for path in paths:
            name = path.stem
            rows: List[VerbParadigmRow] = []
            for line, rec in _read_tsv(path, VERB_PARADIGM_COLUMNS):
                where = "verb_paradigms/%s:%d" % (path.name, line)
                slot = rec["slot"].strip()
                feats = _parse_slot(slot, where)
                if feats.verb_form is None:
                    raise TableError("%s: verb slot %r needs a VerbForm feature" % (where, slot))
                stem = rec["stem"].strip()
                if stem not in STEM_NAMES:
                    raise TableError(
                        "%s: stem must be one of %s, got %r"
                        % (where, ", ".join(sorted(STEM_NAMES)), stem)
                    )
                if stem == "lpart" and name != "lpart":
                    raise TableError(
                        "%s: stem 'lpart' may only be used in verb_paradigms/lpart.tsv"
                        % where
                    )
                ending = rec["ending"]
                if ending and not orthography.is_canonical(ending):
                    raise TableError(
                        "%s: ending %r is not in the canonical alphabet" % (where, ending)
                    )
                rule = rec["rule"].strip()
                if rule and rule not in self.alternations:
                    raise TableError("%s: unknown alternation rule %r" % (where, rule))
                rows.append(
                    VerbParadigmRow(
                        paradigm=name,
                        slot=slot,
                        features=feats,
                        stem=stem,
                        ending=ending,
                        rule=rule,
                        primary=_parse_primary(rec["primary"], where),
                        source=_check_source(rec["source"], where),
                    )
                )
            if not rows:
                raise TableError("%s: no rows" % path.name)
            by_slot: Dict[str, List[VerbParadigmRow]] = {}
            for r in rows:
                by_slot.setdefault(r.slot, []).append(r)
            for slot, group in by_slot.items():
                primaries = [r for r in group if r.primary]
                if len(primaries) != 1:
                    raise TableError(
                        "%s: slot %s has %d primary rows (need exactly 1)"
                        % (path.name, slot, len(primaries))
                    )
            self.verb_paradigms[name] = tuple(rows)
        if "lpart" not in self.verb_paradigms:
            raise TableError("verb_paradigms: the shared lpart table is missing")
        for r in self.verb_paradigms["lpart"]:
            if r.stem != "lpart" or r.features.verb_form is None or r.features.verb_form.value != "Part":
                raise TableError(
                    "verb_paradigms/lpart.tsv: every row must use stem 'lpart' "
                    "and VerbForm=Part (got %s / %s)" % (r.stem, r.slot)
                )
            if r.features.gender is None or r.features.number is None:
                raise TableError(
                    "verb_paradigms/lpart.tsv: l-participle slot %s needs Number and Gender"
                    % r.slot
                )

    def _load_verbs(self) -> None:
        """Load ``verbs.tsv`` (verb lexicon + the three stems per verb)."""
        path = self.root / "verbs.tsv"
        if not path.exists():
            raise TableError("verbs.tsv not found under %s" % self.root)
        for line, rec in _read_tsv(path, VERB_COLUMNS):
            where = "verbs.tsv:%d" % line
            lemma = rec["lemma"]
            if not orthography.is_canonical(lemma):
                raise TableError(
                    "%s: lemma %r is not in the canonical alphabet "
                    "(or has stress marks / capitals)" % (where, lemma)
                )
            if lemma in self.entries:
                raise TableError("%s: duplicate lemma %r" % (where, lemma))
            if rec["pos"] != "VERB":
                raise TableError(
                    "%s: verbs.tsv rows must have pos VERB, got %r" % (where, rec["pos"])
                )
            paradigm = rec["paradigm"]
            if paradigm != "irr" and paradigm not in self.verb_paradigms:
                raise TableError("%s: unknown verb paradigm %r" % (where, paradigm))
            aspect = rec["aspect"]
            if aspect not in ASPECT_VALUES:
                raise TableError(
                    "%s: aspect must be one of %s, got %r"
                    % (where, ", ".join(sorted(ASPECT_VALUES)), aspect)
                )
            past = rec["stem_past"].strip()
            pres = rec["stem_pres"].strip()
            lpart = rec["stem_lpart"].strip()
            for label, value in (("stem_past", past), ("stem_pres", pres), ("stem_lpart", lpart)):
                if value and not orthography.is_canonical(value):
                    raise TableError(
                        "%s: %s %r is not in the canonical alphabet" % (where, label, value)
                    )
            if paradigm == "irr":
                if past or pres:
                    raise TableError(
                        "%s: irregular verb %r must leave stem_past and stem_pres empty"
                        % (where, lemma)
                    )
                if not lpart:
                    raise TableError(
                        "%s: irregular verb %r needs stem_lpart (for the l-participle)"
                        % (where, lemma)
                    )
                stems = VerbStems(past="", pres="", lpart=lpart)
            else:
                if not past:
                    raise TableError("%s: %r needs stem_past" % (where, lemma))
                stems = VerbStems(past=past, pres=pres or past, lpart=lpart or past)
            if not rec["gloss_en"] or not rec["gloss_zh"]:
                raise TableError("%s: %r needs both gloss_en and gloss_zh" % (where, lemma))
            self.entries[lemma] = Entry(
                lemma=lemma,
                pos="VERB",
                paradigm=paradigm,
                gender=None,
                aspect=aspect,
                gloss_en=rec["gloss_en"],
                gloss_zh=rec["gloss_zh"],
                source=_check_source(rec["source"], where),
                notes=rec["notes"],
            )
            self.verb_stems[lemma] = stems

    def _load_verb_forms(self) -> None:
        """Load ``verb_forms.tsv`` (explicit forms of the irregular verbs)."""
        path = self.root / "verb_forms.tsv"
        if not path.exists():
            raise TableError("verb_forms.tsv not found under %s" % self.root)
        buckets: Dict[str, List[VerbFormRow]] = {}
        for line, rec in _read_tsv(path, VERB_FORM_COLUMNS):
            where = "verb_forms.tsv:%d" % line
            lemma = rec["lemma"]
            entry = self.entries.get(lemma)
            if entry is None or entry.pos != "VERB":
                raise TableError("%s: %r is not a verb in verbs.tsv" % (where, lemma))
            if entry.paradigm != "irr":
                raise TableError(
                    "%s: %r has regular paradigm %r and must not have rows here"
                    % (where, lemma, entry.paradigm)
                )
            slot = rec["slot"].strip()
            feats = _parse_slot(slot, where)
            if feats.verb_form is None:
                raise TableError("%s: slot %r needs a VerbForm feature" % (where, slot))
            if feats.verb_form.value == "Part" and feats.gender is not None:
                raise TableError(
                    "%s: l-participle forms are generated from stem_lpart, not listed here"
                    % where
                )
            form = rec["form"].strip()
            if not orthography.is_canonical(form):
                raise TableError(
                    "%s: form %r is not in the canonical alphabet" % (where, form)
                )
            buckets.setdefault(lemma, []).append(
                VerbFormRow(
                    lemma=lemma,
                    slot=slot,
                    features=feats,
                    form=form,
                    primary=_parse_primary(rec["primary"], where),
                    source=_check_source(rec["source"], where),
                )
            )
        for lemma, rows in buckets.items():
            by_slot: Dict[str, List[VerbFormRow]] = {}
            for r in rows:
                by_slot.setdefault(r.slot, []).append(r)
            for slot, group in by_slot.items():
                primaries = [r for r in group if r.primary]
                if len(primaries) != 1:
                    raise TableError(
                        "verb_forms.tsv: %s %s has %d primary rows (need exactly 1)"
                        % (lemma, slot, len(primaries))
                    )
            self.verb_forms[lemma] = tuple(rows)

    def _check_entries(self) -> None:
        from . import nominal  # local import: nominal depends on these dataclasses

        for lemma, entry in self.entries.items():
            if entry.pos == "VERB":
                if entry.paradigm == "irr":
                    if lemma not in self.verb_forms:
                        raise TableError(
                            "verbs.tsv: irregular verb %r has no rows in verb_forms.tsv"
                            % lemma
                        )
                elif lemma in self.verb_forms:
                    raise TableError(
                        "verb_forms.tsv: %r has regular paradigm %r but explicit forms"
                        % (lemma, entry.paradigm)
                    )
                continue
            if lemma in self.verb_stems:
                raise TableError("verbs.tsv: %r is not a VERB" % lemma)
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
            raise KeyError("unknown lemma %r (not in the lexicon)" % lemma) from None

    def all_forms(self, lemma: str) -> Tuple[Form, ...]:
        """Every generated form of ``lemma`` (cached)."""
        if lemma not in self._forms:
            entry = self.entry(lemma)
            if entry.pos == "VERB":
                from . import verbal

                self._forms[lemma] = tuple(verbal.build_forms(self, entry))
            else:
                from . import nominal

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
            "verb_paradigms": len(self.verb_paradigms),
            "verb_paradigm_rows": sum(len(rows) for rows in self.verb_paradigms.values()),
            "verb_form_rows": sum(len(rows) for rows in self.verb_forms.values()),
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
