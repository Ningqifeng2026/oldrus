"""Verbal engine (M2): generate all forms of an Old Russian verb.

A verb entry in ``grammar/verbs.tsv`` supplies a paradigm (an ending table in
``grammar/verb_paradigms/``) and three stems: ``past``, ``pres`` and
``lpart``.  Each row of an ending table says which stem it uses, what ending
follows it and which stem-alternation operator applies at the seam.  Regular
verbs are therefore fully table driven; the handful of irregular verbs
(быти, ити, речи, хотѣти, поити) use ``paradigm = irr`` and have every
non-l-participle form listed in ``grammar/verb_forms.tsv``.

The infinitive is the lemma itself (``VerbForm=Inf``); the l-participle is
generated from the shared ``lpart`` table for every verb, regular or not.
Reflexive verbs (lemma ending in ``ся``) receive ``ся`` after every form.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from .features import Morph, VerbForm
from .lexicon import Entry, Form, VerbParadigmRow
from .phonology import resolve

if TYPE_CHECKING:  # pragma: no cover
    from .lexicon import Lexicon

REFLEXIVE = "ся"

#: Features of the infinitive (the lemma itself).
INF_FEATURES = Morph(verb_form=VerbForm.INF)


def _stem_for(row: VerbParadigmRow, stems) -> str:
    if row.stem == "past":
        return stems.past
    if row.stem == "pres":
        return stems.pres
    if row.stem == "lpart":
        return stems.lpart
    raise ValueError("unknown stem %r in verb paradigm %r" % (row.stem, row.paradigm))


def _apply_row(
    row: VerbParadigmRow, stem: str, rule_ops, reflexive: bool
) -> Tuple[str, str]:
    """Return ``(form, applied_rule)`` for one ending-table row."""
    new_stem, new_ending = resolve(row.rule, rule_ops)(stem, row.ending)
    applied = row.rule if (new_stem != stem or new_ending != row.ending) else ""
    form = new_stem + new_ending
    if reflexive:
        form += REFLEXIVE
    return form, applied


def build_forms(lexicon: "Lexicon", entry: Entry) -> List[Form]:
    """Generate every form of the verb ``entry`` (paradigm order)."""
    if entry.pos != "VERB":
        raise ValueError("%r is not a verb" % entry.lemma)
    stems = lexicon.verb_stems[entry.lemma]
    reflexive = entry.lemma.endswith(REFLEXIVE)
    rule_ops = lexicon.rule_ops
    out: List[Form] = [
        Form(
            lemma=entry.lemma,
            pos=entry.pos,
            features=INF_FEATURES,
            form=entry.lemma,
            primary=True,
            paradigm=entry.paradigm,
            source=entry.source,
            rule="",
        )
    ]
    if entry.paradigm == "irr":
        for row in lexicon.verb_forms[entry.lemma]:
            out.append(
                Form(
                    lemma=entry.lemma,
                    pos=entry.pos,
                    features=row.features,
                    form=row.form,
                    primary=row.primary,
                    paradigm=entry.paradigm,
                    source=row.source,
                    rule="",
                )
            )
    else:
        for row in lexicon.verb_paradigms[entry.paradigm]:
            stem = _stem_for(row, stems)
            form, applied = _apply_row(row, stem, rule_ops, reflexive)
            out.append(
                Form(
                    lemma=entry.lemma,
                    pos=entry.pos,
                    features=row.features,
                    form=form,
                    primary=row.primary,
                    paradigm=entry.paradigm,
                    source=row.source,
                    rule=applied,
                )
            )
    for row in lexicon.verb_paradigms["lpart"]:
        form, applied = _apply_row(row, stems.lpart, rule_ops, reflexive)
        out.append(
            Form(
                lemma=entry.lemma,
                pos=entry.pos,
                features=row.features,
                form=form,
                primary=row.primary,
                paradigm=entry.paradigm,
                source=row.source,
                rule=applied,
            )
        )
    return out


def periphrastic(
    lemma: str,
    tense: str,
    person: int,
    number: str,
    gender: str,
    *,
    lexicon: "Lexicon" = None,
) -> str:
    """Analytic perfect / pluperfect of ``lemma``.

    Perfect = l-participle of the verb (agreeing in gender and number with
    the subject) + present indicative of ``быти``; pluperfect = the same
    l-participle + imperfect (primary 3pl variant excluded) of ``быти``.
    ``tense`` is ``"Perf"`` or ``"Plup"``; ``person`` 1/2/3; ``number``
    ``"Sing"``/``"Dual"``/``"Plur"``; ``gender`` ``"Masc"``/``"Fem"``/
    ``"Neut"``.  Example: ``periphrastic("нести", "Perf", 1, "Sing",
    "Masc")`` -> ``"неслъ есмь"``.
    """
    from .generate import generate

    if lexicon is None:
        from .lexicon import load_lexicon

        lexicon = load_lexicon()
    if tense not in ("Perf", "Plup"):
        raise ValueError("analytic tense must be 'Perf' or 'Plup', got %r" % tense)
    entry = lexicon.entry(lemma)
    if entry.pos != "VERB":
        raise ValueError("%r is not a verb" % lemma)
    lpart = generate(
        lemma,
        features={
            "VerbForm": "Part",
            "Tense": "Past",
            "Voice": "Act",
            "Number": number,
            "Gender": gender,
        },
        lexicon=lexicon,
    )
    aux_tense = "Pres" if tense == "Perf" else "Impf"
    aux = generate(
        "быти",
        features={
            "VerbForm": "Fin",
            "Mood": "Ind",
            "Tense": aux_tense,
            "Person": person,
            "Number": number,
        },
        lexicon=lexicon,
    )
    return "%s %s" % (lpart, aux)
