"""Tests for the UD-aligned feature model (M0 + M1 additions)."""
import re

import pytest

from oldrus import __version__
from oldrus.features import (
    Aspect,
    Case,
    Definite,
    Degree,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    SlotError,
    Tense,
    VerbForm,
    Voice,
    feature_table,
    set_feature_names,
)


def test_version_is_pep440():
    assert re.fullmatch(r"\d+\.\d+\.\d+([.-].+)?", __version__)
    assert __version__ == "0.3.0"


def test_morph_to_ud_nominal():
    bundle = Morph(case=Case.LOC, number=Number.SING, gender=Gender.MASC)
    assert bundle.to_ud() == {"Case": "Loc", "Number": "Sing", "Gender": "Masc"}
    assert not bundle.is_empty()


def test_morph_to_ud_verbal():
    bundle = Morph(
        tense=Tense.PAST,
        mood=Mood.IND,
        voice=Voice.ACT,
        aspect=Aspect.PERF,
        verb_form=VerbForm.FIN,
        person=Person.FIRST,
        number=Number.PLUR,
    )
    assert bundle.to_ud() == {
        "Person": "1",
        "Number": "Plur",
        "Tense": "Past",
        "Mood": "Ind",
        "Voice": "Act",
        "Aspect": "Perf",
        "VerbForm": "Fin",
    }


def test_unset_features_are_omitted_and_bundle_is_hashable():
    empty = Morph()
    assert empty.to_ud() == {}
    assert empty.is_empty()
    assert hash(Morph(case=Case.NOM, number=Number.SING)) == hash(
        Morph(case=Case.NOM, number=Number.SING)
    )


def test_definite_and_degree():
    adj = Morph(case=Case.NOM, number=Number.SING, gender=Gender.FEM, definite=Definite.DEF)
    assert adj.to_ud()["Definite"] == "Def"
    assert Morph(degree=Degree.CMP).to_ud() == {"Degree": "Cmp"}
    assert set_feature_names(adj) == ("case", "number", "gender", "definite")


def test_slot_roundtrip():
    slot = "Case=Nom|Number=Sing|Gender=Masc|Definite=Ind"
    morph = Morph.from_slot(slot)
    assert morph == Morph(
        case=Case.NOM, number=Number.SING, gender=Gender.MASC, definite=Definite.IND
    )
    assert morph.to_slot() == slot
    assert Morph.from_slot(morph.to_slot()) == morph
    assert Morph.from_slot("") == Morph()
    assert Morph.from_slot("Case=Dat|Number=Plur").to_slot() == "Case=Dat|Number=Plur"


def test_from_slot_rejects_malformed():
    with pytest.raises(SlotError):
        Morph.from_slot("Case=Nom|Bogus=X")
    with pytest.raises(SlotError):
        Morph.from_slot("Case=Nom|Number=Singular")
    with pytest.raises(SlotError):
        Morph.from_slot("Case=Nom|Number")


def test_from_ud_and_with():
    base = Morph.from_ud({"Case": Case.GEN, "Number": "Sing", "Gender": "Fem"})
    assert base.to_ud() == {"Case": "Gen", "Number": "Sing", "Gender": "Fem"}
    other = base.with_(case=Case.DAT, definite=Definite.IND)
    assert other.to_ud()["Case"] == "Dat"
    assert other.to_ud()["Definite"] == "Ind"
    assert base.to_ud()["Case"] == "Gen"  # frozen / unchanged
    with pytest.raises(SlotError):
        Morph.from_ud({"Case": "Nom", "Bogus": "X"})
    with pytest.raises(SlotError):
        Morph.from_ud({"Case": "Nominative"})
    with pytest.raises(SlotError):
        base.with_(noun="вълкъ")


def test_matches_ignores_unset_query_features():
    candidate = Morph(case=Case.LOC, number=Number.SING, gender=Gender.MASC, definite=Definite.IND)
    assert candidate.matches(Morph(case=Case.LOC, number=Number.SING))
    assert not candidate.matches(Morph(case=Case.LOC, number=Number.PLUR))
    assert candidate.matches(Morph())
    # a feature the candidate does not carry does not contradict the query
    assert Morph(case=Case.LOC, number=Number.SING).matches(Morph(case=Case.LOC, gender=Gender.FEM))


def test_feature_table_keys_and_values():
    table = dict(feature_table())
    assert list(table) == [
        "Case",
        "Number",
        "Gender",
        "Definite",
        "Person",
        "Tense",
        "Mood",
        "Voice",
        "Aspect",
        "VerbForm",
        "Degree",
    ]
    assert table["Case"] == ["Nom", "Acc", "Gen", "Dat", "Ins", "Loc", "Voc"]
    assert table["Definite"] == ["Ind", "Def"]
    assert table["Number"] == ["Sing", "Dual", "Plur"]
    assert table["Gender"] == ["Masc", "Fem", "Neut"]
