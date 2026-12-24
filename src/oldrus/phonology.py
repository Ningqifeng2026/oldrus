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


# ---------------------------------------------------------------------------
# Verbal operators (added in M2).  Verb paradigms are tables of
# (slot, stem, ending, rule): the stem is one of ``past``, ``pres`` or
# ``lpart`` and the rule below says what happens at the stem/ending seam.
# ---------------------------------------------------------------------------

#: First palatalisation restricted to the three velars, as it appears before
#: the front-vowel verbal endings (2sg -еши, 3sg -еть, the participle -енъ,
#: the aorist 2/3sg -е): несеши, речеши, печенъ, рече. Unlike :data:`VELAR1`
#: this leaves ц and з alone (везеши, везенъ).
VELAR1_V = {"к": "ч", "г": "ж", "х": "ш"}

#: Jotation of a consonant-final stem before a j-vowel in the j-present
#: (class III) conjugation: писати > пишѫ, плакати > плачѫ, казати > кажѫ,
#: глаголати > глаголѭ (final л and other non-palatalising consonants stay),
#: купати > куплѭ (labials insert л).
JOT = {"т": "ч", "к": "ч", "д": "ж", "г": "ж", "з": "ж", "х": "ш", "с": "ш"}
JOT_LABIALS = frozenset("мпбв")
HUSH_FINALS = frozenset("чжшщц")

#: Jotation of the stem in the i-conjugation (class IV) 1sg: ходити > хожѫ,
#: носити > ношѫ, любити > люблѭ, хвалити > хвалѭ. The following vowel is
#: written у after palatalised/hush consonants and ю elsewhere.
IV_MAP = {"т": "ч", "к": "ч", "д": "ж", "г": "ж", "х": "ш", "с": "ш", "з": "ж"}
LABIALS = frozenset("мпбв")


def velar1_v(stem: str, ending: str) -> Tuple[str, str]:
    """First palatalisation of к, г, х only (before front vowels in verbs)."""
    if stem and stem[-1] in VELAR1_V:
        return stem[:-1] + VELAR1_V[stem[-1]], ending
    return stem, ending


def ja_velar(stem: str, ending: str) -> Tuple[str, str]:
    """Velars before the imperfect ``-яхъ`` become hushing consonants.

    рещи : Imperfect речахъ, печи : печахъ, мощи : можахъ; non-velar stems
    are unchanged (нести : несяхъ).  The ``я`` of the ending is written ``а``
    after the resulting hushing consonant.
    """
    if stem and stem[-1] in VELAR1_V:
        stem = stem[:-1] + {"к": "ч", "г": "ж", "х": "ш"}[stem[-1]]
        if ending.startswith("я"):
            ending = "а" + ending[1:]
    return stem, ending


def jot(stem: str, ending: str) -> Tuple[str, str]:
    """Jotation at the stem seam of the j-present (class III) forms.

    Applies to the stem-final consonant of consonant-stem verbs; vowel-final
    stems are unchanged.  A leading ``ю`` of the ending is written ``у``
    after the resulting hushing consonant.
    """
    if not stem:
        return stem, ending
    final = stem[-1]
    if final in JOT:
        stem = stem[:-1] + JOT[final]
    elif final in JOT_LABIALS:
        stem = stem + "л"
    if stem[-1] in HUSH_FINALS:
        if ending.startswith("ю"):
            ending = "у" + ending[1:]
        elif ending.startswith("я"):
            ending = "а" + ending[1:]
    return stem, ending


def iv_1(stem: str, ending: str) -> Tuple[str, str]:
    """i-conjugation (class IV) 1sg and 3pl: drop -и-, jotate the consonant.

    ходити > хожѫ, просити > прошѫ, любити > люблѭ, хвалити > хвалѭ,
    волочити > волочѫ.  For endings ``ю``/``ють`` the vowel is written у
    after palatalised or hushing consonants (but never after the l inserted
    from a labial: люблѭ, куплѭ).
    """
    if not stem.endswith("и") or len(stem) < 2:
        return stem, ending
    head, final = stem[:-2], stem[-2]
    if final in IV_MAP:
        return head + IV_MAP[final], "у" + ending[1:] if ending.startswith("ю") else ending
    if final in LABIALS:
        return head + final + "л", ending
    if final in HUSH_FINALS:
        return head + final, "у" + ending[1:] if ending.startswith("ю") else ending
    return head + final, ending


def iv_3(stem: str, ending: str) -> Tuple[str, str]:
    """i-conjugation 3pl -ять and present active participle -я.

    The final -и- is simply dropped; the consonant is not palatalised:
    ходити > ходять, ходя; любити > любять, любя; красити > красять,
    крася.  After a hushing consonant the vowel is written ``а``:
    учити > учать, уча.
    """
    if not stem.endswith("и"):
        return stem, ending
    base = stem[:-1]
    if base and base[-1] in HUSH_FINALS and ending.startswith("я"):
        ending = "а" + ending[1:]
    return base, ending

def iv_impf(stem: str, ending: str) -> Tuple[str, str]:
    """i-conjugation imperfect stem: drop -и-, jotate, write -ах- after hushings.

    Old Russian imperfect is built from the present stem: ходити > хожахъ,
    хожаше; носити > ношаше; любити > любляше; правити > правляше;
    учити > учаше; хвалити > хваляше.
    """
    if not stem.endswith("и") or len(stem) < 2:
        return stem, ending
    head, final = stem[:-2], stem[-2]
    if final in IV_MAP:
        base = head + IV_MAP[final]
    elif final in LABIALS:
        base = head + final + "л"
    else:
        base = head + final
    vowel = "а" if base and base[-1] in HUSH_FINALS else "я"
    return base + vowel, ending

def yat_impf(stem: str, ending: str) -> Tuple[str, str]:
    """Old Russian imperfect of -ѣти verbs: stem-final ѣ merges into -я-.

    имѣти > имяхъ, имяху; умѣти > умяху; видѣти > видяше.  Stems in -а
    are unchanged because the final а already absorbs the suffix (знахъ,
    дѣлахъ, вѣровахъ).
    """
    if stem.endswith("ѣ"):
        return stem[:-1] + "я", ending
    return stem, ending

def nu_ppp(stem: str, ending: str) -> Tuple[str, str]:
    """Past passive participle of -ну- verbs: drop -н- and palatalise velars.

    The class II present stem ends in -н- (двигн-); before -енъ the -н- is
    lost and a final velar undergoes first palatalisation:
    двигнути > движенъ, достигнути > достиженъ, съхнути > съшенъ,
    гыбнути > гыбенъ.
    """
    if stem.endswith("н") and len(stem) >= 3 and stem[-2] not in "аеиоуыѣѧѫѭюя":
        base = stem[:-1]
        if base[-1] in VELAR1_V:
            base = base[:-1] + VELAR1_V[base[-1]]
        return base, ending
    return stem, ending


def iv_ppp(stem: str, ending: str) -> Tuple[str, str]:
    """i-conjugation past passive participle stem + -енъ.

    ходити > хоженъ, просити > прошенъ, любити > любленъ, съставити >
    съставленъ, учити > ученъ, вередити > вереженъ.
    """
    if not stem.endswith("и") or len(stem) < 2:
        return stem, ending
    head, final = stem[:-2], stem[-2]
    if final in IV_MAP:
        return head + IV_MAP[final], ending
    if final in LABIALS:
        return head + final + "л", ending
    return head + final, ending


Operator = Callable[[str, str], Tuple[str, str]]

#: Registry used to resolve the ``operator`` column of alternations.tsv.
OPERATORS: Dict[str, Operator] = {
    "identity": identity,
    "velar1": velar1,
    "velar2": velar2,
    "jo_other": jo_other,
    "jo_voc": jo_voc,
    "ja_hush": ja_hush,
    "velar1_v": velar1_v,
    "ja_velar": ja_velar,
    "jot": jot,
    "iv_1": iv_1,
    "iv_3": iv_3,
    "iv_impf": iv_impf,
    "iv_ppp": iv_ppp,
    "yat_impf": yat_impf,
    "nu_ppp": nu_ppp,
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


# ---------------------------------------------------------------------------
# Phonological layers (added in M4): Havlík's law
# ---------------------------------------------------------------------------
#
# The ``early`` layer is the citation orthography of the tables (yers written
# as in early manuscripts).  The ``late`` layer applies Havlík's law: weak
# yers are dropped, strong yers vocalise (ъ > о, ь > е).  The rule is
# formalised in Lean 4 in ``lean/OldRus/Havlik.lean``; the implementation
# below mirrors the Lean definition step for step (a right-to-left pass over
# the word carrying one boolean: "is the next vowel to the right a weak
# yer?").  The two implementations are compared on a golden vector set by
# ``tests/test_havlik.py``.

#: The two yers of the early alphabet.
YERS = frozenset("ъь")

#: Full vowels of the early alphabet (ѣ stays ѣ in the late layer: the layer
#: models only the fall of the yers, not the later merger ѣ > е).
FULL_VOWELS = frozenset("аеиоуыѣюяѧѫѭ")

#: Vocalisation of a strong yer.
STRONG_YER = {"ъ": "о", "ь": "е"}

#: Layer names accepted by :func:`apply_layer`.
LAYERS = ("early", "late")


def yer_fall(word: str) -> str:
    """Apply Havlík's law to a word written in the early layer.

    A yer is **weak** when the next vowel to its right is a full vowel or
    there is no vowel to its right; it is **strong** when the next vowel to
    its right is a weak yer.  Weak yers are dropped, strong yers vocalise
    (``ъ > о``, ``ь > е``).  Every other character is copied unchanged.

    >>> yer_fall("вълкъ"), yer_fall("дьнь"), yer_fall("отьць")
    ('волк', 'ден', 'отец')
    >>> yer_fall("съна"), yer_fall("пьсати")
    ('сна', 'псати')

    Words with no yers are returned unchanged.  The golden vectors in
    ``lean/havlik_vectors.json`` are produced by the Lean 4 model
    (``lean/OldRus/Havlik.lean``) and checked against this function by
    ``tests/test_havlik.py``.
    """
    out: list[str] = []
    next_is_weak = False  # no vowel to the right of the last character yet
    for ch in reversed(word):
        if ch in YERS:
            strong = next_is_weak
            next_is_weak = not strong
            if strong:
                out.append(STRONG_YER[ch])
        elif ch in FULL_VOWELS:
            next_is_weak = False
            out.append(ch)
        else:
            out.append(ch)
    out.reverse()
    return "".join(out)


def apply_layer(text: str, layer: str = "early") -> str:
    """Project ``text`` into a phonological layer (``early`` or ``late``).

    ``early`` returns the text unchanged; ``late`` applies :func:`yer_fall`.
    Unknown layer names raise :class:`ValueError`.
    """
    if layer == "early":
        return text
    if layer == "late":
        return yer_fall(text)
    raise ValueError("unknown layer %r (expected one of: %s)" % (layer, ", ".join(LAYERS)))
