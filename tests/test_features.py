from oldrus import (
    Aspect,
    Case,
    Degree,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    Tense,
    VerbForm,
    Voice,
    __version__,
)
from oldrus.features import feature_table


def test_version_is_pep440():
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(p.isdigit() for p in parts)


def test_morph_to_ud_nominal():
    m = Morph(case=Case.GEN, number=Number.DUAL, gender=Gender.MASC)
    assert m.to_ud() == {"Case": "Gen", "Number": "Dual", "Gender": "Masc"}


def test_morph_to_ud_verbal():
    m = Morph(
        person=Person.FIRST,
        number=Number.SING,
        tense=Tense.AOR,
        mood=Mood.IND,
        voice=Voice.ACT,
        verb_form=VerbForm.FIN,
        aspect=Aspect.IMP,
    )
    assert m.to_ud() == {
        "Person": "1",
        "Number": "Sing",
        "Tense": "Aor",
        "Mood": "Ind",
        "Voice": "Act",
        "VerbForm": "Fin",
        "Aspect": "Imp",
    }


def test_morph_omits_unset_and_is_hashable():
    m = Morph(case=Case.LOC, number=Number.SING)
    assert m.to_ud() == {"Case": "Loc", "Number": "Sing"}
    assert not m.is_empty()
    assert Morph().is_empty()
    assert len({m, Morph(case=Case.LOC, number=Number.SING)}) == 1


def test_degree_enum():
    assert Morph(degree=Degree.CMP).to_ud() == {"Degree": "Cmp"}


def test_feature_table_covers_all_documented_features():
    keys = [k for k, _ in feature_table()]
    assert keys == [
        "Case",
        "Number",
        "Gender",
        "Person",
        "Tense",
        "Mood",
        "Voice",
        "Aspect",
        "VerbForm",
        "Degree",
    ]
    values = dict(feature_table())
    assert values["Case"] == ["Nom", "Acc", "Gen", "Dat", "Ins", "Loc", "Voc"]
    assert values["Number"] == ["Sing", "Dual", "Plur"]
    assert values["Tense"] == ["Pres", "Past", "Aor", "Impf", "Perf", "Plup"]
