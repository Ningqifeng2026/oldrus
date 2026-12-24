"""Evaluation against the UD Old East Slavic (Birchbark) treebank.

The evaluation is intentionally a *diagnostic*, not a leaderboard: the core
lexicon is small (a few hundred lemmas) while the treebank has thousands, so
the interesting numbers are coverage, analysis recall on covered tokens and
generation accuracy on covered tokens, plus a breakdown of *why* the rest is
missed.

Protocol (see ``docs/eval-birchbark.md``)
-----------------------------------------
1. Data.  ``eval_data/UD_Old_East_Slavic-Birchbark`` is downloaded by
   ``scripts/fetch_eval.py`` (pinned commit, SHA-256 in ``MANIFEST.json``);
   nothing is bundled with the package.
2. Tokens.  Multi-word ranges and empty nodes are skipped.  Only content
   parts of speech are scored (``SCORED_UPOS``); tokens flagged ``Fragment`` or
   ``Typo`` and tokens whose FORM contains anything but letters (brackets,
   ellipses, digits) are excluded and counted.
3. Normalisation.  Gold FORM and LEMMA go through :func:`eval_normalize`, a
   superset of :func:`oldrus.orthography.normalize` that also folds the
   birchbark letters (``ѹ``/``ꙋ`` -> ``у``, ``ѡ``/``ѻ`` -> ``о``, ``ѿ`` -> ``от``,
   ``ѳ`` -> ``ф``, ``ѕ``/``ꙅ`` -> ``з``, ``ӏ`` -> ``и``) and drops combining
   marks.  The *same* normalisation is applied to generated forms, so the
   comparison is insensitive to those spelling variants and to nothing else.
4. Lemma mapping.  A gold lemma is *covered* when it maps onto a core-lexicon
   lemma: exact after normalisation, or (for adjectives, whose gold lemma is
   the long form) after stripping ``-ыи/-ии/-ои`` and restoring the short
   ending ``-ъ/-ь``.
5. UD -> engine feature mapping (:func:`gold_slot`).  Only features the engine
   models are compared; the documented conversions are ``Tense=Imp`` ->
   ``Impf``, ``Tense=Pqp`` -> ``Plup``, ``VerbForm=PartRes`` -> the
   l-participle slot (``VerbForm=Part|Tense=Past|Voice=Act`` with Gender and
   Number), ``Variant=Short`` -> ``Definite=Ind`` and the absence of
   ``Variant`` on an adjective -> ``Definite=Def``.  ``Number=Count``,
   ``Mood=Cnd``, ``Tense=Fut``, ``Voice=Mid`` on finite verbs, participle
   agreement (oblique cases) and ``VerbForm=Conv`` are *not* modelled and are
   reported as such instead of being scored.
6. Metrics (all over covered tokens unless stated otherwise):
   - ``coverage``  share of scored tokens whose gold lemma is in the lexicon;
   - ``analysis``  share of tokens whose gold (lemma, slot) is among the
     analyses of the gold FORM (recall@all), and the share of the candidate
     set that agrees with the gold (ranking-independent precision);
   - ``generation``  share of tokens whose gold FORM equals a form the engine
     generates for the gold (lemma, slot) pair;
   - ``features``  micro P/R/F1 of ``Feature=Value`` pairs, comparing the gold
     slot with the best candidate (``f1``) and with the first candidate
     (``top1_f1``).
7. Strata: period (century from ``# date_created``), part of speech, case,
   number, declension class and document.  Find-site is not annotated in the
   treebank, so it cannot be stratified on; this is stated in the report.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

from .analyze import analyze
from .features import (
    Case,
    Definite,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    Tense,
    VerbForm,
    Voice,
)
from .lexicon import Form, Lexicon, load_lexicon
from .orthography import normalize

__all__ = [
    "SCORED_UPOS",
    "TREEBANK_FILES",
    "GoldToken",
    "read_conllu",
    "load_treebank",
    "eval_normalize",
    "canonical_lemma",
    "gold_slot",
    "period_of",
    "evaluate",
    "format_report",
]

#: Parts of speech that are scored.  Proper names are scored but reported
#: separately as well, because the lexicon does not target them.
SCORED_UPOS: Tuple[str, ...] = (
    "NOUN",
    "ADJ",
    "PRON",
    "DET",
    "NUM",
    "VERB",
    "AUX",
    "PROPN",
)

#: File names of the three splits in the UD Old East Slavic (Birchbark) release.
TREEBANK_FILES: Dict[str, str] = {
    "train": "orv_birchbark-ud-train.conllu",
    "dev": "orv_birchbark-ud-dev.conllu",
    "test": "orv_birchbark-ud-test.conllu",
}

#: Folds applied on top of :func:`oldrus.orthography.normalize` for the
#: birchbark spelling.  ``оу -> у`` and ``ѣ`` (kept) are handled there.
_BIRCHBARK_FOLDS: Tuple[Tuple[str, str], ...] = (
    ("ѹ", "у"),
    ("ꙋ", "у"),
    ("ѡ", "о"),
    ("ѻ", "о"),
    ("ѿ", "от"),
    ("ѳ", "ф"),
    ("ѕ", "з"),
    ("ꙅ", "з"),
    ("ꙃ", "з"),
    ("ӏ", "и"),
    ("ѵ", "и"),
    ("ѯ", "кс"),
    ("ѱ", "пс"),
)

#: Stronger folds used only to classify a generation error as orthographic.
_ORTHOGRAPHIC_FOLDS: Tuple[Tuple[str, str], ...] = (
    ("ѣ", "е"),
    ("ъ", ""),
    ("ь", ""),
)

_ADJ_LONG_ENDINGS: Tuple[str, ...] = ("ыи", "ии", "ои", "еи", "аи")

_TENSE_MAP: Dict[str, str] = {
    "Pres": "Pres",
    "Past": "Past",
    "Aor": "Aor",
    "Impf": "Impf",
    "Imp": "Impf",
    "Perf": "Perf",
    "Plup": "Plup",
    "Pqp": "Plup",
}
_MOOD_MAP: Dict[str, str] = {"Ind": "Ind", "Imp": "Imp"}
_VOICE_MAP: Dict[str, str] = {"Act": "Act", "Pass": "Pass"}


# --------------------------------------------------------------------------
# Treebank reading
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class GoldToken:
    """One treebank token (a CoNLL-U row) with its document metadata."""

    form: str
    lemma: str
    upos: str
    feats: Dict[str, str]
    misc: Dict[str, str]
    deprel: str
    doc: str
    date: str
    sent_id: str
    split: str = ""


def _parse_feats(raw: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not raw or raw == "_":
        return out
    for part in raw.split("|"):
        if "=" in part:
            key, value = part.split("=", 1)
            out[key.strip()] = value.strip()
    return out


def _parse_misc(raw: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not raw or raw == "_":
        return out
    for part in raw.split("|"):
        if "=" in part:
            key, value = part.split("=", 1)
            out[key.strip()] = value.strip()
    return out


def read_conllu(path: Path, split: str = "") -> Iterator[GoldToken]:
    """Yield the tokens of one CoNLL-U file (ranges and empty nodes skipped)."""
    doc = date = sent_id = ""
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line:
                continue
            if line.startswith("#"):
                key, _, value = line[1:].partition("=")
                key = key.strip()
                value = value.strip()
                if key == "newdoc id":
                    doc = value
                elif key == "sent_id":
                    sent_id = value
                elif key == "date_created":
                    date = value
                continue
            cols = line.split("\t")
            if len(cols) < 10:
                continue
            if "-" in cols[0] or "." in cols[0]:
                continue
            yield GoldToken(
                form=cols[1],
                lemma=cols[2],
                upos=cols[3],
                feats=_parse_feats(cols[5]),
                misc=_parse_misc(cols[9]),
                deprel=cols[7],
                doc=doc,
                date=date,
                sent_id=sent_id,
                split=split,
            )


def load_treebank(
    data_dir: Path | str, splits: Sequence[str] = ("train", "dev", "test")
) -> List[GoldToken]:
    """Read the requested splits of the treebank from ``data_dir``."""
    data_dir = Path(data_dir)
    tokens: List[GoldToken] = []
    for split in splits:
        name = TREEBANK_FILES.get(split)
        if name is None:
            raise ValueError("unknown split %r (choose from %s)" % (split, ", ".join(TREEBANK_FILES)))
        path = data_dir / name
        if not path.exists():
            raise FileNotFoundError(
                "%s is missing; run scripts/fetch_eval.py first" % path
            )
        tokens.extend(read_conllu(path, split))
    return tokens


def read_manifest(data_dir: Path | str) -> Dict[str, Any]:
    """Return ``MANIFEST.json`` of the fetched treebank, or ``{}``."""
    path = Path(data_dir) / "MANIFEST.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# --------------------------------------------------------------------------
# Normalisation and mapping
# --------------------------------------------------------------------------
_TAG_RE = re.compile(r"<[^>]*>")


def eval_normalize(text: str) -> str:
    """Evaluation-side normalisation: letters only, folded, lowercase.

    Applies :func:`oldrus.orthography.normalize` and then the birchbark folds.
    The same function is applied to gold forms and to generated forms.
    """
    text = unicodedata.normalize("NFC", text)
    text = _TAG_RE.sub("", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = "".join(ch for ch in text if unicodedata.category(ch).startswith("L"))
    text = normalize(text).form
    for old, new in _BIRCHBARK_FOLDS:
        text = text.replace(old, new)
    return text


def _orthographic_fold(text: str) -> str:
    """Stronger fold used to recognise orthographic-only differences."""
    text = eval_normalize(text)
    for old, new in _ORTHOGRAPHIC_FOLDS:
        text = text.replace(old, new)
    return text


#: Editorial markup that may surround letters inside a token: reconstructed
#: letters are bracketed, word separators are stripped.
_MARKUP = frozenset("[](){}·:¦⟦⟧")


#: Combining marks that signal an abbreviation (titlo).
_TITLO = frozenset("\u0483\ua66f\ufe2d")


def _has_abbreviation_mark(form: str) -> bool:
    """True when the FORM carries a titlo.

    Such tokens are abbreviations (nomina sacra like ``сн҃ъ`` for ``сынъ``)
    and cannot be analysed without an abbreviation dictionary, so they are
    excluded and counted.
    """
    return any(ch in _TITLO for ch in _TAG_RE.sub("", form))


def _clean_form(form: str) -> Optional[str]:
    """Return the letters of a token FORM after removing editorial markup.

    ``<lbr/>`` tags, brackets, parentheses, braces, dots, colons and
    combining marks (diaeresis, palatalisation) are removed.  ``None`` is
    returned when anything else is left (hyphens, ellipses, digits,
    private-use glyphs), because such a token is a lacuna rather than a word.
    """
    text = _TAG_RE.sub("", form)
    text = "".join(
        ch
        for ch in text
        if ch not in _MARKUP
        and unicodedata.category(ch) != "Mn"
        and not unicodedata.combining(ch)
    )
    if text and all(unicodedata.category(ch).startswith("L") for ch in text):
        return text
    return None


def canonical_lemma(
    lemma: str, upos: str, lexicon: Lexicon
) -> Tuple[Optional[str], str]:
    """Map a gold lemma onto a core-lexicon lemma.

    Returns ``(lexicon_lemma, how)`` with ``how`` in ``{"exact", "adj-long",
    "yer", "missing"}``.
    """
    key = eval_normalize(lemma)
    if not key:
        return None, "missing"
    if key in lexicon.entries:
        return key, "exact"
    if upos in ("ADJ", "DET"):
        allowed = ("ADJ",) if upos == "ADJ" else ("ADJ", "PRON")
        for ending in _ADJ_LONG_ENDINGS:
            if key.endswith(ending):
                stem = key[: -len(ending)]
                for tail in ("ъ", "ь", "ии", "ыи"):
                    candidate = stem + tail
                    if candidate in lexicon.entries and lexicon.entry(candidate).pos in allowed:
                        return candidate, "adj-long"
                break
    if key[-1] in "ъь":
        other = key[:-1] + ("ь" if key[-1] == "ъ" else "ъ")
        if other in lexicon.entries:
            return other, "yer"
    return None, "missing"


def gold_slot(upos: str, feats: Dict[str, str]) -> Tuple[Optional[Morph], Optional[str]]:
    """Map UD gold FEATS onto the engine's feature bundle.

    Returns ``(morph, None)`` when the bundle is representable, or
    ``(None, reason)`` when the treebank annotates something the engine does
    not model (the reason is counted in the report).
    """
    for key, value in feats.items():
        if "," in value:
            return None, "ambiguous %s" % key
    if upos in ("VERB", "AUX"):
        verb_form = feats.get("VerbForm")
        inferred_fin = False
        # Present-tense forms of быти and imperatives are annotated without
        # VerbForm / Tense in the treebank; both are finite forms.
        if verb_form is None and ("Person" in feats or "Mood" in feats):
            verb_form = "Fin"
            inferred_fin = True
        if verb_form == "Fin":
            mood_raw = feats.get("Mood")
            if mood_raw is None and inferred_fin:
                mood_raw = "Ind"
            mood = _MOOD_MAP.get(mood_raw or "")
            person = feats.get("Person")
            number = feats.get("Number")
            if mood is None:
                return None, "Mood=%s" % feats.get("Mood", "?")
            if person is None or number is None:
                return None, "missing Person/Number"
            if mood == "Imp":
                # The imperative slot carries no tense.
                return (
                    Morph(
                        person=Person(person),
                        number=Number(number),
                        mood=Mood(mood),
                        verb_form=VerbForm.FIN,
                    ),
                    None,
                )
            tense = _TENSE_MAP.get(feats.get("Tense", ""))
            if tense is None:
                return None, "Tense=%s" % feats.get("Tense", "?")
            return (
                Morph(
                    person=Person(person),
                    number=Number(number),
                    tense=Tense(tense),
                    mood=Mood(mood),
                    verb_form=VerbForm.FIN,
                ),
                None,
            )
        if verb_form == "Inf":
            return Morph(verb_form=VerbForm.INF), None
        if verb_form == "PartRes":
            gender = feats.get("Gender")
            number = feats.get("Number")
            if gender is None or number is None:
                return None, "PartRes missing Gender/Number"
            return (
                Morph(
                    gender=Gender(gender),
                    number=Number(number),
                    tense=Tense.PAST,
                    voice=Voice.ACT,
                    verb_form=VerbForm.PART,
                ),
                None,
            )
        if verb_form == "Part":
            tense = feats.get("Tense")
            voice = feats.get("Voice")
            if tense not in ("Pres", "Past"):
                return None, "Part Tense=%s" % tense
            if voice not in _VOICE_MAP:
                return None, "Part Voice=%s" % voice
            case = feats.get("Case")
            if case is None or (
                case == "Nom"
                and feats.get("Gender") == "Masc"
                and feats.get("Number") == "Sing"
            ):
                return (
                    Morph(
                        tense=Tense(tense),
                        voice=Voice(_VOICE_MAP[voice]),
                        verb_form=VerbForm.PART,
                    ),
                    None,
                )
            return None, "participle agreement"
        if verb_form == "Conv":
            return None, "VerbForm=Conv"
        return None, "VerbForm=%s" % verb_form
    if upos in ("NOUN", "PROPN"):
        number = feats.get("Number")
        case = feats.get("Case")
        if number == "Count":
            return None, "Number=Count"
        if case is None or number is None:
            return None, "missing Case/Number"
        return Morph(case=Case(case), number=Number(number)), None
    if upos == "ADJ":
        degree = feats.get("Degree")
        if degree not in (None, "Pos"):
            return None, "Degree=%s" % degree
        case = feats.get("Case")
        number = feats.get("Number")
        gender = feats.get("Gender")
        if case is None or number is None or gender is None:
            return None, "missing Case/Number/Gender"
        definite = Definite.IND if feats.get("Variant") == "Short" else Definite.DEF
        return (
            Morph(
                case=Case(case),
                number=Number(number),
                gender=Gender(gender),
                definite=definite,
            ),
            None,
        )
    if upos in ("PRON", "DET", "NUM"):
        if feats.get("Number") == "Count":
            return None, "Number=Count"
        kwargs: Dict[str, Any] = {}
        if feats.get("Case"):
            kwargs["case"] = Case(feats["Case"])
        if feats.get("Number"):
            kwargs["number"] = Number(feats["Number"])
        if feats.get("Gender"):
            kwargs["gender"] = Gender(feats["Gender"])
        if feats.get("Person"):
            kwargs["person"] = Person(feats["Person"])
        if not kwargs:
            return None, "no nominal features"
        return Morph(**kwargs), None
    return None, "pos=%s" % upos


def period_of(date: str) -> str:
    """Century label (``"12th c."``) from a ``date_created`` value."""
    years = [int(y) for y in re.findall(r"\d{3,4}", date or "")]
    if not years:
        return "unknown"
    midpoint = sum(years) / len(years)
    century = int(midpoint // 100) + 1
    return "%dth c." % century if century not in (11, 12, 13) else "%dth c." % century


def _period_coarse(period: str) -> str:
    try:
        century = int(period.split("th")[0])
    except ValueError:
        return "unknown"
    if century <= 12:
        return "11th-12th c."
    if century <= 14:
        return "13th-14th c."
    return "15th c.+"


def _exclusion_reason(token: GoldToken) -> Optional[str]:
    if token.upos not in SCORED_UPOS:
        return "pos:%s" % token.upos
    if token.misc.get("Fragment") == "Yes":
        return "fragment"
    if token.misc.get("Typo") == "Yes":
        return "typo"
    if not token.lemma or token.lemma == "_":
        return "no-lemma"
    if _has_abbreviation_mark(token.form):
        return "abbreviation"
    if _clean_form(token.form) is None:
        return "non-alphabetic"
    return None


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------
def _rate(hit: int, total: int) -> Optional[float]:
    return round(hit / total, 4) if total else None


def _pairs(morph: Morph) -> set:
    return set(morph.to_ud().items())


def _feature_f1(gold: set, pred: set) -> Tuple[int, int, int]:
    """Return (tp, fp, fn) over the feature keys the treebank annotates.

    Candidate features whose key the gold token does not annotate (e.g.
    ``Definite`` on a pronoun) are ignored rather than counted as errors.
    """
    keys = {key for key, _ in gold}
    filtered = {(key, value) for key, value in pred if key in keys}
    tp = len(gold & filtered)
    fp = len(filtered - gold)
    fn = len(gold - filtered)
    return tp, fp, fn


def _common_prefix(a: str, b: str) -> int:
    n = 0
    for left, right in zip(a, b):
        if left != right:
            break
        n += 1
    return n


@dataclass
class _Outcome:
    token: GoldToken
    how: str
    lex_lemma: Optional[str]
    morph: Optional[Morph]
    reason: Optional[str]
    slot: Optional[str]
    slot_exists: bool
    covered: bool
    candidates: int
    candidates_gold_lemma: int
    candidates_gold: int
    analysed: bool
    generated: Optional[str]
    generation_ok: bool
    generation_error: Optional[str]
    feat_tp: int = 0
    feat_fp: int = 0
    feat_fn: int = 0
    top1_tp: int = 0
    top1_fp: int = 0
    top1_fn: int = 0


@lru_cache(maxsize=None)
def _slot_pairs(slot: str) -> frozenset:
    out = set()
    for part in slot.split("|"):
        if "=" in part:
            key, value = part.split("=", 1)
            out.add((key, value))
    return frozenset(out)


class _Slots:
    """Lazy slot -> forms index per lemma, with partial-feature matching."""

    def __init__(self, lexicon: Lexicon) -> None:
        self.lexicon = lexicon
        self._cache: Dict[str, Dict[str, List[Form]]] = {}

    def of(self, lemma: str) -> Dict[str, List[Form]]:
        table = self._cache.get(lemma)
        if table is None:
            table = defaultdict(list)
            for form in self.lexicon.all_forms(lemma):
                table[form.features.to_slot()].append(form)
            table = dict(table)
            self._cache[lemma] = table
        return table

    def matching(self, lemma: str, morph: Morph) -> Dict[str, List[Form]]:
        """Slots of ``lemma`` compatible with ``morph``.

        Features set on ``morph`` must agree with the slot; features the
        treebank leaves unannotated are unspecified and do not filter.
        """
        wanted = set(morph.to_ud().items())
        out: Dict[str, List[Form]] = {}
        for slot, forms in self.of(lemma).items():
            if wanted <= _slot_pairs(slot):
                out[slot] = forms
        return out


def _generation_error(
    gold: str, generated: str, slot_exists: bool
) -> Optional[str]:
    if not slot_exists:
        return "slot_not_generated"
    if gold == generated:
        return None
    if _orthographic_fold(gold) == _orthographic_fold(generated):
        return "orthographic_variant"
    prefix = _common_prefix(gold, generated)
    if prefix >= min(len(gold), len(generated)) - 2 and prefix >= 3:
        return "ending"
    return "stem_alternation"


def _closest(gold: str, surfaces: Iterable[str]) -> Optional[str]:
    """The surface sharing the longest prefix with ``gold`` (for error display)."""
    best: Optional[str] = None
    best_len = -1
    for surface in surfaces:
        length = _common_prefix(gold, surface)
        if length > best_len:
            best_len = length
            best = surface
    return best


def _evaluate_token(
    token: GoldToken,
    lexicon: Lexicon,
    slots: _Slots,
) -> _Outcome:
    gold = eval_normalize(_clean_form(token.form) or token.form)
    lex_lemma, how = canonical_lemma(token.lemma, token.upos, lexicon)
    try:
        morph, reason = gold_slot(token.upos, token.feats)
    except ValueError:
        morph, reason = None, "invalid feature value"
    slot = morph.to_slot() if morph is not None else None
    covered = lex_lemma is not None
    slot_exists = False
    generated: Optional[str] = None
    generation_ok = False
    generation_error: Optional[str] = None
    candidates = 0
    candidates_gold_lemma = 0
    candidates_gold = 0
    analysed = False
    feat_tp = feat_fp = feat_fn = 0
    top1_tp = top1_fp = top1_fn = 0

    if covered and morph is not None:
        matching = slots.matching(lex_lemma, morph)  # type: ignore[arg-type]
        if matching:
            slot_exists = True
            forms = [f for slot_forms in matching.values() for f in slot_forms]
            surfaces = {gold}
            if lex_lemma.endswith("ся") and not gold.endswith("ся"):  # type: ignore[union-attr]
                surfaces.add(gold + "ся")
            generated_surfaces = {eval_normalize(f.form) for f in forms}
            hits = surfaces & generated_surfaces
            generation_ok = bool(hits)
            generated = _closest(gold, hits or generated_surfaces)
            generation_error = (
                None if generation_ok else _generation_error(gold, generated or "", True)
            )
        else:
            generation_error = "slot_not_generated"

    analyses: List[Form] = analyze(gold, lexicon=lexicon) if gold else []
    candidates = len(analyses)
    if covered:
        candidates_gold_lemma = sum(1 for f in analyses if f.lemma == lex_lemma)
        if morph is not None:
            wanted = set(morph.to_ud().items())
            candidates_gold = sum(
                1
                for f in analyses
                if f.lemma == lex_lemma and wanted <= _pairs(f.features)
            )
            analysed = candidates_gold > 0
            gold_pairs = _pairs(morph)
            best: Optional[Tuple[int, int, int]] = None
            best_score = -1.0
            for form in analyses:
                pred = _pairs(form.features)
                tp, fp, fn = _feature_f1(gold_pairs, pred)
                score = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
                if score > best_score:
                    best_score = score
                    best = (tp, fp, fn)
            if best is not None:
                feat_tp, feat_fp, feat_fn = best
            if analyses:
                top1_tp, top1_fp, top1_fn = _feature_f1(
                    gold_pairs, _pairs(analyses[0].features)
                )

    return _Outcome(
        token=token,
        how=how,
        lex_lemma=lex_lemma,
        morph=morph,
        reason=reason,
        slot=slot,
        slot_exists=slot_exists,
        covered=covered,
        candidates=candidates,
        candidates_gold_lemma=candidates_gold_lemma,
        candidates_gold=candidates_gold,
        analysed=analysed,
        generated=generated,
        generation_ok=generation_ok,
        generation_error=generation_error,
        feat_tp=feat_tp,
        feat_fp=feat_fp,
        feat_fn=feat_fn,
        top1_tp=top1_tp,
        top1_fp=top1_fp,
        top1_fn=top1_fn,
    )


def evaluate(
    data_dir: Path | str,
    *,
    lexicon: Optional[Lexicon] = None,
    splits: Sequence[str] = ("train", "dev", "test"),
    examples: int = 5,
) -> Dict[str, Any]:
    """Run the evaluation and return a JSON-serialisable report."""
    lex = lexicon or load_lexicon()
    tokens = load_treebank(data_dir, splits)
    manifest = read_manifest(data_dir)

    excluded: Counter = Counter()
    scored: List[GoldToken] = []
    for token in tokens:
        reason = _exclusion_reason(token)
        if reason is None:
            scored.append(token)
        else:
            excluded[reason] += 1

    slots = _Slots(lex)
    outcomes = [_evaluate_token(token, lex, slots) for token in scored]

    # ---- coverage -------------------------------------------------------
    scored_by_upos: Counter = Counter()
    covered_by_upos: Counter = Counter()
    how_counts: Counter = Counter()
    for outcome in outcomes:
        upos = outcome.token.upos
        scored_by_upos[upos] += 1
        how_counts[outcome.how] += 1
        if outcome.covered:
            covered_by_upos[upos] += 1

    covered = sum(1 for o in outcomes if o.covered)
    non_propn_scored = sum(v for k, v in scored_by_upos.items() if k != "PROPN")
    non_propn_covered = sum(v for k, v in covered_by_upos.items() if k != "PROPN")

    coverage = {
        "scored": len(outcomes),
        "covered": covered,
        "rate": _rate(covered, len(outcomes)),
        "excluding_proper_nouns": {
            "scored": non_propn_scored,
            "covered": non_propn_covered,
            "rate": _rate(non_propn_covered, non_propn_scored),
        },
        "by_upos": {
            upos: {
                "scored": scored_by_upos[upos],
                "covered": covered_by_upos[upos],
                "rate": _rate(covered_by_upos[upos], scored_by_upos[upos]),
            }
            for upos in SCORED_UPOS
            if scored_by_upos[upos]
        },
        "by_mapping": dict(how_counts),
    }

    # ---- analysis / generation / features on covered tokens --------------
    covered_pool = [o for o in outcomes if o.covered]
    modelled_pool = [o for o in outcomes if o.covered and o.slot is not None]
    generated_slot_pool = [o for o in modelled_pool if o.slot_exists]

    analysed = sum(1 for o in modelled_pool if o.analysed)
    analysed_generated = sum(1 for o in generated_slot_pool if o.analysed)
    cand_total = sum(o.candidates for o in modelled_pool)
    cand_gold = sum(o.candidates_gold for o in modelled_pool)
    cand_gold_lemma = sum(o.candidates_gold_lemma for o in modelled_pool)
    no_candidates = sum(1 for o in modelled_pool if o.candidates == 0)

    analysis = {
        "tokens": len(modelled_pool),
        "correct": analysed,
        "recall": _rate(analysed, len(modelled_pool)),
        "tokens_generated_slot": len(generated_slot_pool),
        "correct_generated_slot": analysed_generated,
        "recall_generated_slot": _rate(analysed_generated, len(generated_slot_pool)),
        "precision": _rate(cand_gold, cand_total),
        "lemma_precision": _rate(cand_gold_lemma, cand_total),
        "candidates": cand_total,
        "candidates_gold": cand_gold,
        "no_candidates": no_candidates,
    }

    gen_ok = sum(1 for o in modelled_pool if o.generation_ok)
    generation = {
        "tokens": len(modelled_pool),
        "correct": gen_ok,
        "accuracy": _rate(gen_ok, len(modelled_pool)),
        "by_upos": _generation_by(modelled_pool, lambda o: o.token.upos),
        "by_case": _generation_by(
            [o for o in modelled_pool if o.morph is not None and o.morph.case is not None],
            lambda o: o.morph.case.value,  # type: ignore[union-attr]
        ),
        "by_number": _generation_by(
            [o for o in modelled_pool if o.morph is not None and o.morph.number is not None],
            lambda o: o.morph.number.value,  # type: ignore[union-attr]
        ),
        "by_class": _generation_by(
            modelled_pool, lambda o: lex.entry(o.lex_lemma).paradigm  # type: ignore[arg-type]
        ),
    }

    feat_tp = sum(o.feat_tp for o in modelled_pool)
    feat_fp = sum(o.feat_fp for o in modelled_pool)
    feat_fn = sum(o.feat_fn for o in modelled_pool)
    top1_tp = sum(o.top1_tp for o in modelled_pool)
    top1_fp = sum(o.top1_fp for o in modelled_pool)
    top1_fn = sum(o.top1_fn for o in modelled_pool)
    features = {
        "tokens": len(modelled_pool),
        "precision": _rate(feat_tp, feat_tp + feat_fp),
        "recall": _rate(feat_tp, feat_tp + feat_fn),
        "f1": _f1(feat_tp, feat_fp, feat_fn),
        "top1_precision": _rate(top1_tp, top1_tp + top1_fp),
        "top1_recall": _rate(top1_tp, top1_tp + top1_fn),
        "top1_f1": _f1(top1_tp, top1_fp, top1_fn),
    }

    # ---- strata ----------------------------------------------------------
    strata_period: Dict[str, List[_Outcome]] = defaultdict(list)
    strata_coarse: Dict[str, List[_Outcome]] = defaultdict(list)
    strata_doc: Dict[str, List[_Outcome]] = defaultdict(list)
    for outcome in outcomes:
        period = period_of(outcome.token.date)
        strata_period[period].append(outcome)
        strata_coarse[_period_coarse(period)].append(outcome)
        strata_doc[outcome.token.doc].append(outcome)

    def _stratum(pool: List[_Outcome]) -> Dict[str, Any]:
        cov = sum(1 for o in pool if o.covered)
        modelled = [o for o in pool if o.covered and o.slot is not None]
        gen_ok_ = sum(1 for o in modelled if o.generation_ok)
        an_ok = sum(1 for o in modelled if o.analysed)
        return {
            "tokens": len(pool),
            "covered": cov,
            "coverage": _rate(cov, len(pool)),
            "analysis_recall": _rate(an_ok, len(modelled)),
            "generation_accuracy": _rate(gen_ok_, len(modelled)),
        }

    doc_rows = [
        (_doc, _stratum(pool), len(pool))
        for _doc, pool in strata_doc.items()
        if len(pool) >= 20
    ]
    doc_rows.sort(key=lambda row: (row[1]["generation_accuracy"] or 0.0, row[0]))
    documents = {
        "documents": len(strata_doc),
        "documents_with_20_tokens": len(doc_rows),
        "median_tokens": _median([row[2] for row in doc_rows]),
        "worst": [
            {
                "doc": doc,
                "tokens": row["tokens"],
                "coverage": row["coverage"],
                "generation_accuracy": row["generation_accuracy"],
            }
            for doc, row, _ in doc_rows[:10]
        ],
    }

    strata = {
        "period": {k: _stratum(v) for k, v in sorted(strata_period.items())},
        "period_coarse": {k: _stratum(v) for k, v in sorted(strata_coarse.items())},
        "document": documents,
    }

    # ---- error analysis --------------------------------------------------
    gen_categories: Counter = Counter()
    gen_examples: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for outcome in modelled_pool:
        if outcome.generation_ok:
            continue
        category = outcome.generation_error or "other"
        gen_categories[category] += 1
        if len(gen_examples[category]) < examples:
            gen_examples[category].append(
                {
                    "form": outcome.token.form,
                    "lemma": outcome.token.lemma,
                    "lexicon_lemma": outcome.lex_lemma or "",
                    "slot": outcome.slot or "",
                    "generated": outcome.generated or "",
                    "doc": outcome.token.doc,
                }
            )

    slot_reasons: Counter = Counter()
    for outcome in covered_pool:
        if outcome.reason is not None:
            slot_reasons[outcome.reason] += 1

    miss_categories: Counter = Counter()
    missing_lemmas: Counter = Counter()
    folded_lexicon = {_orthographic_fold(lemma) for lemma in lex.entries}
    for outcome in outcomes:
        if outcome.covered:
            continue
        lemma_key = eval_normalize(outcome.token.lemma)
        if outcome.token.upos == "PROPN":
            miss_categories["proper_name"] += 1
        elif _orthographic_fold(outcome.token.lemma) in folded_lexicon:
            miss_categories["orthographic_variant"] += 1
        else:
            miss_categories["lexicon_gap"] += 1
            missing_lemmas[(lemma_key, outcome.token.upos)] += 1

    errors = {
        "generation_categories": dict(gen_categories),
        "generation_examples": dict(gen_examples),
        "unmodelled_features": dict(slot_reasons),
        "coverage_misses": dict(miss_categories),
        "top_missing_lemmas": [
            {"lemma": lemma, "upos": upos, "tokens": count}
            for (lemma, upos), count in missing_lemmas.most_common(30)
        ],
    }

    dataset = {
        "directory": str(data_dir),
        "repo": manifest.get("repo", ""),
        "commit": manifest.get("commit", ""),
        "commit_date": manifest.get("commit_date", ""),
        "splits": dict(sorted(Counter(token.split for token in tokens).items())),
        "documents": len(strata_doc),
        "tokens": len(tokens),
        "scored": len(outcomes),
        "excluded": dict(excluded),
        "scored_by_upos": dict(scored_by_upos),
    }

    return {
        "dataset": dataset,
        "coverage": coverage,
        "analysis": analysis,
        "generation": generation,
        "features": features,
        "strata": strata,
        "errors": errors,
        "lexicon": {"lemmas": len(lex.entries)},
    }


def _generation_by(pool: List[_Outcome], key) -> Dict[str, Dict[str, Any]]:
    buckets: Dict[str, List[_Outcome]] = defaultdict(list)
    for outcome in pool:
        buckets[key(outcome)].append(outcome)
    return {
        name: {
            "tokens": len(items),
            "correct": sum(1 for o in items if o.generation_ok),
            "accuracy": _rate(sum(1 for o in items if o.generation_ok), len(items)),
        }
        for name, items in sorted(buckets.items())
    }


def _f1(tp: int, fp: int, fn: int) -> Optional[float]:
    if tp == 0 and fp == 0 and fn == 0:
        return None
    denom = 2 * tp + fp + fn
    return round(2 * tp / denom, 4) if denom else None


def _median(values: List[int]) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return round((ordered[middle - 1] + ordered[middle]) / 2, 1)


# --------------------------------------------------------------------------
# Human-readable report
# --------------------------------------------------------------------------
def _pct(value: Optional[float]) -> str:
    return "n/a" if value is None else "%.1f%%" % (100 * value)


def format_report(report: Dict[str, Any]) -> str:
    """Render :func:`evaluate`'s dict as a short human-readable report."""
    ds = report["dataset"]
    cov = report["coverage"]
    ana = report["analysis"]
    gen = report["generation"]
    feats = report["features"]
    lines: List[str] = []
    add = lines.append

    add("Dataset : %s @ %s" % (ds.get("repo") or ds.get("directory"), (ds.get("commit") or "?")[:12]))
    add("          splits %s; %d tokens, %d scored, %d documents"
        % (", ".join("%s=%d" % item for item in ds["splits"].items()),
           ds["tokens"], ds["scored"], ds["documents"]))
    add("Excluded: " + ", ".join("%s=%d" % item for item in sorted(ds["excluded"].items())))
    add("")
    add("Coverage (gold lemma in the core lexicon)")
    add("  overall            %s (%d/%d)" % (_pct(cov["rate"]), cov["covered"], cov["scored"]))
    excl = cov["excluding_proper_nouns"]
    add("  without proper n.  %s (%d/%d)" % (_pct(excl["rate"]), excl["covered"], excl["scored"]))
    for upos, row in cov["by_upos"].items():
        add("  %-8s %s (%d/%d)" % (upos, _pct(row["rate"]), row["covered"], row["scored"]))
    add("  mapping: " + ", ".join("%s=%d" % item for item in sorted(cov["by_mapping"].items())))
    add("")
    add("Analysis (covered tokens with a modelled gold slot)")
    add("  recall@all         %s (%d/%d)" % (_pct(ana["recall"]), ana["correct"], ana["tokens"]))
    add("  recall (slot in paradigm) %s (%d/%d)" % (_pct(ana["recall_generated_slot"]), ana["correct_generated_slot"], ana["tokens_generated_slot"]))
    add("  candidate precision %s (%d/%d)" % (_pct(ana["precision"]), ana["candidates_gold"], ana["candidates"]))
    add("  lemma precision     %s" % _pct(ana["lemma_precision"]))
    add("")
    add("Generation on gold (lemma, FEATS)")
    add("  accuracy           %s (%d/%d)" % (_pct(gen["accuracy"]), gen["correct"], gen["tokens"]))
    for label in ("by_upos", "by_case", "by_number", "by_class"):
        add("  %s:" % label)
        for name, row in gen[label].items():
            add("    %-14s %s (%d/%d)" % (name, _pct(row["accuracy"]), row["correct"], row["tokens"]))
    add("")
    add("Features (micro, covered tokens)")
    add("  best candidate     P %s  R %s  F1 %s" % (_pct(feats["precision"]), _pct(feats["recall"]), _pct(feats["f1"])))
    add("  first candidate    P %s  R %s  F1 %s" % (_pct(feats["top1_precision"]), _pct(feats["top1_recall"]), _pct(feats["top1_f1"])))
    add("")
    add("By period (coarse)")
    for name, row in report["strata"]["period_coarse"].items():
        add("  %-14s tokens %d  coverage %s  analysis %s  generation %s"
            % (name, row["tokens"], _pct(row["coverage"]), _pct(row["analysis_recall"]), _pct(row["generation_accuracy"])))
    add("")
    add("Generation error categories: " + ", ".join(
        "%s=%d" % item for item in sorted(report["errors"]["generation_categories"].items())))
    add("Unmodelled gold features: " + ", ".join(
        "%s=%d" % item for item in sorted(report["errors"]["unmodelled_features"].items(), key=lambda x: -x[1])[:10]))
    add("Coverage misses: " + ", ".join(
        "%s=%d" % item for item in sorted(report["errors"]["coverage_misses"].items())))
    add("Top missing lemmas: " + ", ".join(
        "%s (%s, %d)" % (row["lemma"], row["upos"], row["tokens"])
        for row in report["errors"]["top_missing_lemmas"][:12]))
    return "\n".join(lines)
