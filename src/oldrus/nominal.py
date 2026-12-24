"""Nominal inflection: stems, endings, and the full form inventory.

The M1 engine is stem + ending. ``lemmas.tsv`` stores the dictionary form;
the stem is recovered from the paradigm's primary Nominative singular base
row (after applying that row's alternation rule, if any). Every paradigm row
is then ``operator(stem, ending)`` where the operator is named by the row's
``rule`` column (see :mod:`oldrus.phonology` and ``grammar/alternations.tsv``).

Pronouns and numerals are closed-class and are stored form by form in
``grammar/pronouns.tsv``; :func:`build_forms` returns those rows directly.
"""
from __future__ import annotations

from typing import List, TYPE_CHECKING

from .features import Case, Definite, Gender, Number
from .lexicon import Entry, Form, ParadigmRow, TableError
from .phonology import resolve

if TYPE_CHECKING:  # pragma: no cover
    from .lexicon import Lexicon


def base_row(lexicon: "Lexicon", entry: Entry) -> ParadigmRow:
    """The primary Nominative singular row used to recover the stem."""
    for row in lexicon.paradigms[entry.paradigm]:
        f = row.features
        if not row.primary or f.case is not Case.NOM or f.number is not Number.SING:
            continue
        if f.gender is not None and f.gender is not Gender.MASC:
            continue
        if f.definite is not None and f.definite is not Definite.IND:
            continue
        return row
    raise TableError(
        "paradigm %s has no primary base row for %s %r"
        % (entry.paradigm, entry.pos, entry.lemma)
    )


def stem_of(lexicon: "Lexicon", entry: Entry) -> str:
    """Recover the stem of a noun/adjective from its dictionary form.

    Tries the base ending as written (``вълкъ`` - ``ъ``) and, if the base row
    has an alternation rule that rewrites the final stem consonant or ending
    letter (ja-stem ``свѣча`` : Nom.Sg ``свѣч + я -> свѣча``), falls back to
    removing the last character. The row must regenerate the dictionary form
    exactly, otherwise the lexicon row is inconsistent.
    """
    row = base_row(lexicon, entry)
    operator = resolve(row.rule, lexicon.rule_ops)
    lemma = entry.lemma
    cuts: List[int] = []
    if row.ending and lemma.endswith(row.ending):
        cuts.append(len(row.ending))
    if 1 not in cuts:
        cuts.append(1)
    for cut in cuts:
        if cut <= 0 or len(lemma) <= cut:
            continue
        stem = lemma[:-cut]
        new_stem, new_ending = operator(stem, row.ending)
        if new_stem == stem and stem + new_ending == lemma:
            return stem
    raise ValueError(
        "lemma does not agree with the base slot %s: %r + %r (rule %r) "
        "cannot be produced from %r"
        % (row.slot, "<stem>", row.ending, row.rule or "none", lemma)
    )


def build_forms(lexicon: "Lexicon", entry: Entry) -> List[Form]:
    """Generate every form of ``entry`` (all rows, primary and secondary)."""
    if entry.paradigm == "pron":
        return [
            Form(
                lemma=entry.lemma,
                pos=entry.pos,
                features=row.features,
                form=row.form,
                primary=row.primary,
                paradigm="pron",
                source=row.source,
            )
            for row in lexicon.pronoun_rows[entry.lemma]
        ]
    stem = stem_of(lexicon, entry)
    forms: List[Form] = []
    for row in lexicon.paradigms[entry.paradigm]:
        operator = resolve(row.rule, lexicon.rule_ops)
        new_stem, new_ending = operator(stem, row.ending)
        applied = row.rule if (new_stem != stem or new_ending != row.ending) else ""
        forms.append(
            Form(
                lemma=entry.lemma,
                pos=entry.pos,
                features=row.features,
                form=new_stem + new_ending,
                primary=row.primary,
                paradigm=entry.paradigm,
                source=row.source,
                rule=applied,
            )
        )
    return forms
