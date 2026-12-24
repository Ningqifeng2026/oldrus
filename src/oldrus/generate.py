"""Generation: dictionary form + morphological features -> surface form."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List, Mapping, Optional, Tuple, Union

from .features import Morph, SlotError
from .lexicon import Entry, Form, Lexicon, load_lexicon
from .phonology import LAYERS, apply_layer

FeatureInput = Union[None, Morph, Mapping[str, Any]]

#: (UD FEATS key, attribute name on Morph), in feature-table order.
_FIELDS: Tuple[Tuple[str, str], ...] = (
    ("Case", "case"),
    ("Number", "number"),
    ("Gender", "gender"),
    ("Definite", "definite"),
    ("Person", "person"),
    ("Tense", "tense"),
    ("Mood", "mood"),
    ("Voice", "voice"),
    ("Aspect", "aspect"),
    ("VerbForm", "verb_form"),
    ("Degree", "degree"),
)
_ATTR_TO_KEY = {attr: key for key, attr in _FIELDS}


class GenerationError(ValueError):
    """The requested form cannot be generated (unknown feature, ambiguity...)."""


def make_query(features: FeatureInput = None, **kwargs: Any) -> Morph:
    """Build a query bundle from a ``Morph``/UD mapping plus keyword features.

    Keywords may be UD keys (``Case="Loc"``) or attribute names (``case=Case.LOC``).
    """
    if features is None:
        query = Morph()
    elif isinstance(features, Morph):
        query = features
    elif isinstance(features, Mapping):
        try:
            query = Morph.from_ud(features)
        except SlotError as exc:
            raise GenerationError(str(exc)) from exc
    else:
        raise TypeError("features must be a Morph, a mapping or None")
    if not kwargs:
        return query
    changes: Dict[str, Any] = {}
    for key, value in kwargs.items():
        if key in _ATTR_TO_KEY:
            attr, ud_key = key, _ATTR_TO_KEY[key]
        elif key in dict(_FIELDS):
            attr, ud_key = dict(_FIELDS)[key], key
        else:
            raise GenerationError("unknown feature %r" % key)
        try:
            changes[attr] = getattr(Morph.from_ud({ud_key: value}), attr)
        except SlotError as exc:
            raise GenerationError(str(exc)) from exc
    return query.with_(**changes)


def _apply(lexicon: Lexicon, entry: Entry, query: Morph) -> Tuple[List[Form], Morph]:
    """Return compatible forms and the effective query.

    A noun's gender is a property of the lemma rather than of the slot, so a
    query ``gender`` for a NOUN is checked against the lemma and then consumed
    from the slot query.
    """
    forms = lexicon.all_forms(entry.lemma)
    changes: Dict[str, Any] = {}
    for ud_key, attr in _FIELDS:
        value = getattr(query, attr)
        if value is None:
            continue
        if attr == "gender" and entry.pos == "NOUN":
            if entry.gender is None or entry.gender != value:
                raise GenerationError(
                    "noun %r is %s, not %s"
                    % (
                        entry.lemma,
                        entry.gender.value if entry.gender else "unmarked",
                        value.value,
                    )
                )
            changes[attr] = None
            continue
        if not any(getattr(form.features, attr) is not None for form in forms):
            raise GenerationError(
                "feature %s is not applicable to %s %r"
                % (ud_key, entry.pos.lower(), entry.lemma)
            )
    effective = query.with_(**changes) if changes else query
    matches = [form for form in forms if _fits(form.features, effective)]
    return matches, effective


def _fits(row: Morph, query: Morph) -> bool:
    """Generation matching: every feature asked for must be present and equal.

    Unlike analysis (where a parsed word can be under-specified), a generation
    query's features must all be realised by the row; a row that does not carry
    the feature (e.g. a Definite-less personal-pronoun row when ``Definite`` was
    asked for) does not match.
    """
    for ud_key, attr in _FIELDS:
        asked = getattr(query, attr)
        if asked is None:
            continue
        have = getattr(row, attr)
        if have is None or have != asked:
            return False
    return True


def _entry(lexicon: Lexicon, lemma: str) -> Entry:
    try:
        return lexicon.entry(lemma)
    except KeyError as exc:
        raise GenerationError(str(exc)) from None


def generate_all(
    lemma: str,
    features: FeatureInput = None,
    *,
    lexicon: Optional[Lexicon] = None,
    layer: str = "early",
    **kwargs: Any,
) -> List[Form]:
    """All forms of ``lemma`` compatible with the query (no ambiguity error).

    Primary rows come first; secondary rows (e.g. the alternative u-stem
    dative in -у next to -ови) follow in a deterministic order.

    ``layer`` selects the phonological layer: ``early`` (default) keeps the
    yers of the tables, ``late`` applies Havlík's law (:func:`phonology.yer_fall`)
    to every returned form (``вълкъ`` Nom.Sg ``вълкъ`` > ``волк``, Gen.Sg
    ``вълка`` > ``влка``).
    """
    if layer not in LAYERS:
        raise ValueError("unknown layer %r (expected one of: %s)" % (layer, ", ".join(LAYERS)))
    lex = lexicon or load_lexicon()
    query = make_query(features, **kwargs)
    entry = _entry(lex, lemma)
    matches, effective = _apply(lex, entry, query)
    if not matches:
        asked = effective.to_slot() if not effective.is_empty() else "(no features)"
        raise GenerationError(
            "no form of %r matches %s; the lexicon has no such form" % (lemma, asked)
        )
    matches.sort(key=lambda f: (not f.primary, f.features.to_slot(), f.form))
    if layer != "early":
        matches = [replace(f, form=apply_layer(f.form, layer)) for f in matches]
    return matches


def generate(
    lemma: str,
    features: FeatureInput = None,
    *,
    lexicon: Optional[Lexicon] = None,
    layer: str = "early",
    **kwargs: Any,
) -> str:
    """Generate the canonical (primary) form of ``lemma``.

    >>> generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))
    'вълцѣ'
    >>> generate("вълкъ", Morph(case=Case.NOM, number=Number.SING), layer="late")
    'волк'

    Raises :class:`GenerationError` when the query is ambiguous (several slots
    fit) or asks for a feature that does not apply / a form that does not exist.
    """
    matches = generate_all(lemma, features, lexicon=lexicon, layer=layer, **kwargs)
    slots: List[str] = []
    by_slot: Dict[str, List[Form]] = {}
    for form in matches:
        slot = form.features.to_slot()
        if slot not in by_slot:
            slots.append(slot)
        by_slot.setdefault(slot, []).append(form)
    if len(slots) > 1:
        query = make_query(features, **kwargs)
        needed = []
        for ud_key, attr in _FIELDS:
            if getattr(query, attr) is not None:
                continue
            if len({getattr(f.features, attr) for f in matches}) > 1:
                needed.append(ud_key)
        hint = ("; add: " + ", ".join(needed)) if needed else ""
        raise GenerationError(
            "ambiguous: %d slots of %r match (%s%s)%s"
            % (
                len(slots),
                lemma,
                ", ".join(slots[:3]),
                " ..." if len(slots) > 3 else "",
                hint,
            )
        )
    slot_forms = by_slot[slots[0]]
    primary = [f for f in slot_forms if f.primary]
    return (primary or slot_forms)[0].form
