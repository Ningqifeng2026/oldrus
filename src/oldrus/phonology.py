"""Stem-alternation operators referenced by ``grammar/alternations.tsv``.

Each operator takes ``(stem, ending)`` and returns ``(new_stem, new_ending)``.
The grammar tables name the operator per slot (``rule`` column); this module
implements the operators and documents the historical process behind each.

The operators were induced from the declension templates of English Wiktionary
(``Template:orv-decl-*``, source key ``WIKT-ORV``, CC BY-SA 4.0); the processes
are the standard ones described in the historical grammars (see
``docs/references.md``). The templates are only the data source: the engine
itself never accesses the network.
"""
from __future__ import annotations

from typing import Callable, Dict, Tuple

# First palatalisation / jotation outcomes found at the end of a stem before a
# front-vowel ending. ``ц > ч`` and ``з > ж`` are the jotation-style outcomes of
# the same set of templates (e.g. отьць : Voc.Sg отьче, князь : Voc.Sg княже).
VELAR1 = {"к": "ч", "г": "ж", "х": "ш", "ц": "ч", "з": "ж"}

# Second palatalisation before front vowels (и, ѣ) in case endings.
VELAR2 = {"к": "ц", "г": "з", "х": "ш"}

# Finals after which jotated vowel letters are written as plain а/у
# (spelling rule after hush consonants, ц and з).
HUSH = frozenset("жшчщцз")

# Soft-stem finals that keep ю in the jo-stem vocative singular.
JO_VOC_KEEP = frozenset("лнр")


def identity(stem: str, ending: str) -> Tuple[str, str]:
    """No alternation."""
    return stem, ending


def velar1(stem: str, ending: str) -> Tuple[str, str]:
    """First palatalisation of stem-final velars (and ц, з).

    Applies before front vowels: the o-stem vocative singular in -е
    (вълкъ > вълче, другъ > друже) and the jo-stem vocative singular
    (отьць > отьче, князь > княже). Source: ``WIKT-ORV`` templates
    ``orv-decl-noun-m-o`` / ``orv-decl-noun-m-jo``; process per the historical
    grammars (``docs/references.md``).
    """
    if stem and stem[-1] in VELAR1:
        return stem[:-1] + VELAR1[stem[-1]], ending
    return stem, ending


def velar2(stem: str, ending: str) -> Tuple[str, str]:
    """Second palatalisation of stem-final velars before и/ѣ.

    Nom.Pl ``вълци``, Loc.Sg ``вълцѣ``, Loc.Pl ``вълцѣхъ``; a-stem Dat/Loc
    singular and dual ``рукѣ > руцѣ``, ``нозѣ > нозѣ``. Source: ``WIKT-ORV``
    templates ``orv-decl-noun-m-o``, ``orv-decl-noun-f-a``,
    ``orv-decl-adj-hard``.
    """
    if stem and stem[-1] in VELAR2:
        return stem[:-1] + VELAR2[stem[-1]], ending
    return stem, ending


def jo_other(stem: str, ending: str) -> Tuple[str, str]:
    """jo-stems with a non-soft final write а/у for я/ю in endings.

    After finals other than л, н, р (i.e. after hush consonants, ц and з) the
    spelling rule replaces ``я > а`` and ``ю > у``: конь Gen.Sg коня, but
    отьць Dat.Sg отьцу, мужь Nom.Pl мужи. Source: ``WIKT-ORV``
    ``orv-decl-noun-m-jo``.
    """
    if stem and stem[-1] not in JO_VOC_KEEP:
        ending = ending.replace("я", "а").replace("ю", "у")
    return stem, ending


def jo_voc(stem: str, ending: str) -> Tuple[str, str]:
    """Vocative singular of jo-stems.

    Stem finals л, н, р keep ``-ю`` (коню, кораблю); hush consonants and
    non-palatalising finals take ``-у`` (мужу); ц > ч + е (отьче),
    з > ж + е (княже), к/г/х > ч/ж/ш + е. Source: ``WIKT-ORV``
    ``orv-decl-noun-m-jo``. The slot's stored ending is ignored.
    """
    final = stem[-1] if stem else ""
    if final in JO_VOC_KEEP:
        return stem, "ю"
    if final in "жшчщц":
        if final == "ц":
            return stem[:-1] + "ч", "е"
        return stem, "у"
    if final == "з":
        return stem[:-1] + "ж", "е"
    if final in "кгх":
        return stem[:-1] + {"к": "ч", "г": "ж", "х": "ш"}[final], "е"
    return stem, "у"


def ja_hush(stem: str, ending: str) -> Tuple[str, str]:
    """ja-stems: after hush consonants and ц write а/у for я/ю.

    свѣча Gen.Sg свѣчя > свѣча? — the spelled ending is ``-а`` (душа : душу);
    туча Dat.Sg тучи, but Gen.Sg туча (not туча); the rule mirrors
    :func:`jo_other` for the ja-declension (``WIKT-ORV``
    ``orv-decl-noun-f-ja``).
    """
    if stem and stem[-1] in HUSH:
        ending = ending.replace("я", "а").replace("ю", "у")
    return stem, ending


Operator = Callable[[str, str], Tuple[str, str]]

#: Registry used to resolve the ``operator`` column of alternations.tsv.
OPERATORS: Dict[str, Operator] = {
    "identity": identity,
    "velar1": velar1,
    "velar2": velar2,
    "jo_other": jo_other,
    "jo_voc": jo_voc,
    "ja_hush": ja_hush,
}


def resolve(rule_id: str, rule_ops: Dict[str, str]) -> Operator:
    """Return the operator for a paradigm row's ``rule`` id.

    ``rule_ops`` maps rule ids from alternations.tsv to operator names;
    the empty id means "no alternation".
    """
    if not rule_id:
        return identity
    if rule_id not in rule_ops:
        raise KeyError("unknown alternation rule %r" % rule_id)
    name = rule_ops[rule_id]
    if name not in OPERATORS:
        raise KeyError("unknown alternation operator %r" % name)
    return OPERATORS[name]
