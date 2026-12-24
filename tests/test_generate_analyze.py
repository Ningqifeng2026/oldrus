"""Generation / analysis behaviour and the generate -> analyse round trip."""
import pytest

from oldrus import (
    Case,
    Definite,
    Gender,
    GenerationError,
    Morph,
    Number,
    Person,
    analyze,
    analyze_with_normalization,
    generate,
    generate_all,
    load_lexicon,
)

LEX = load_lexicon()


def gen(lemma, **kw):
    return generate(lemma, lexicon=LEX, **kw)


def test_readme_example_wolf():
    assert generate("вълкъ", Morph(case=Case.LOC, number=Number.SING), lexicon=LEX) == "вълцѣ"
    assert gen("вълкъ", case=Case.LOC, number=Number.SING) == "вълцѣ"
    assert generate("вълкъ", {"Case": "Loc", "Number": "Sing"}, lexicon=LEX) == "вълцѣ"
    assert gen("вълкъ", Case="Loc", Number="Sing") == "вълцѣ"
    assert gen("вълкъ", case="Loc", number="Sing") == "вълцѣ"  # value strings accepted


def test_noun_examples():
    # o-stems
    assert gen("вълкъ", case=Case.NOM, number=Number.SING) == "вълкъ"
    assert gen("вълкъ", case=Case.GEN, number=Number.SING) == "вълка"
    assert gen("вълкъ", case=Case.DAT, number=Number.SING) == "вълку"
    assert gen("вълкъ", case=Case.INS, number=Number.SING) == "вълкъмь"
    assert gen("вълкъ", case=Case.VOC, number=Number.SING) == "вълче"
    assert gen("вълкъ", case=Case.NOM, number=Number.PLUR) == "вълци"
    assert gen("вълкъ", case=Case.LOC, number=Number.PLUR) == "вълцѣхъ"
    assert gen("братъ", case=Case.VOC, number=Number.SING) == "брате"
    assert gen("другъ", case=Case.VOC, number=Number.SING) == "друже"
    assert gen("другъ", case=Case.DAT, number=Number.SING) == "другу"
    # a-stems
    assert gen("жена", case=Case.GEN, number=Number.SING) == "жены"
    assert gen("жена", case=Case.DAT, number=Number.SING) == "женѣ"
    assert gen("рука", case=Case.DAT, number=Number.SING) == "руцѣ"
    assert gen("рука", case=Case.LOC, number=Number.SING) == "руцѣ"
    assert gen("рука", case=Case.NOM, number=Number.PLUR) == "рукы"
    # jo-stems and the hush spelling rules
    assert gen("конь", case=Case.GEN, number=Number.SING) == "коня"
    assert gen("конь", case=Case.DAT, number=Number.SING) == "коню"
    assert gen("конь", case=Case.VOC, number=Number.SING) == "коню"
    assert gen("конь", case=Case.NOM, number=Number.PLUR) == "кони"
    assert gen("отьць", case=Case.GEN, number=Number.SING) == "отьца"
    assert gen("отьць", case=Case.DAT, number=Number.SING) == "отьцу"
    assert gen("отьць", case=Case.VOC, number=Number.SING) == "отьче"
    assert gen("отьць", case=Case.NOM, number=Number.PLUR) == "отьци"
    assert gen("князь", case=Case.GEN, number=Number.SING) == "княза"
    assert gen("князь", case=Case.VOC, number=Number.SING) == "княже"
    assert gen("мужь", case=Case.VOC, number=Number.SING) == "мужу"
    # ja-stems
    assert gen("свѣча", case=Case.NOM, number=Number.SING) == "свѣча"
    assert gen("свѣча", case=Case.GEN, number=Number.SING) == "свѣчѣ"
    assert gen("свѣча", case=Case.DAT, number=Number.SING) == "свѣчи"
    assert gen("свѣча", case=Case.ACC, number=Number.SING) == "свѣчу"
    assert gen("земля", case=Case.GEN, number=Number.SING) == "землѣ"
    assert gen("душа", case=Case.NOM, number=Number.SING) == "душа"
    assert gen("душа", case=Case.ACC, number=Number.SING) == "душу"
    # i-, u-, n-, r-, t-, v-, s-stems
    assert gen("кость", case=Case.GEN, number=Number.SING) == "кости"
    assert gen("гость", case=Case.GEN, number=Number.SING) == "гости"
    assert gen("камень", case=Case.GEN, number=Number.SING) == "камени"
    assert gen("путь", case=Case.DAT, number=Number.SING) == "пути"
    assert gen("сынъ", case=Case.DAT, number=Number.SING) == "сынови"
    assert gen("имя", case=Case.GEN, number=Number.SING) == "имене"
    assert gen("имя", case=Case.DAT, number=Number.SING) == "имени"
    assert gen("мати", case=Case.GEN, number=Number.SING) == "матере"
    assert gen("дъщи", case=Case.GEN, number=Number.SING) == "дъщере"
    assert gen("теля", case=Case.GEN, number=Number.SING) == "теляте"
    assert gen("цьркы", case=Case.GEN, number=Number.SING) == "цьркъве"
    assert gen("слово", case=Case.GEN, number=Number.SING) == "словесе"
    assert gen("слово", case=Case.LOC, number=Number.SING) == "словеси"
    assert gen("слово", case=Case.NOM, number=Number.PLUR) == "словеса"
    assert gen("небо", case=Case.GEN, number=Number.SING) == "небесе"
    assert gen("поле", case=Case.GEN, number=Number.SING) == "поля"
    assert gen("поле", case=Case.LOC, number=Number.SING) == "поли"


def test_secondary_variants_and_generate_all():
    all_dat = generate_all("домъ", case=Case.DAT, number=Number.SING, lexicon=LEX)
    assert [f.form for f in all_dat] == ["домови", "дому"]
    assert [f.primary for f in all_dat] == [True, False]
    assert gen("домъ", case=Case.DAT, number=Number.SING) == "домови"
    loc = generate_all("слово", case=Case.LOC, number=Number.SING, lexicon=LEX)
    assert [(f.form, f.primary) for f in loc] == [("словеси", True), ("словесе", False)]
    assert gen("слово", case=Case.LOC, number=Number.SING) == "словеси"
    assert any(not f.primary for f in generate_all("сынъ", case=Case.DAT, number=Number.SING, lexicon=LEX))


def test_adjective_short_and_long_forms():
    def adj(**kw):
        return gen("добръ", **kw)

    assert adj(case=Case.NOM, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "добръ"
    assert adj(case=Case.NOM, number=Number.SING, gender=Gender.MASC, definite=Definite.DEF) == "добрыи"
    assert adj(case=Case.NOM, number=Number.SING, gender=Gender.FEM, definite=Definite.IND) == "добра"
    assert adj(case=Case.NOM, number=Number.SING, gender=Gender.FEM, definite=Definite.DEF) == "добрая"
    assert adj(case=Case.LOC, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "добрѣ"
    assert adj(case=Case.LOC, number=Number.SING, gender=Gender.MASC, definite=Definite.DEF) == "добромь"
    assert adj(case=Case.NOM, number=Number.PLUR, gender=Gender.MASC, definite=Definite.DEF) == "добрии"
    assert gen("низъкъ", case=Case.NOM, number=Number.PLUR, gender=Gender.MASC, definite=Definite.IND) == "низъци"
    assert gen("низъкъ", case=Case.NOM, number=Number.PLUR, gender=Gender.MASC, definite=Definite.DEF) == "низъции"
    assert gen("низъкъ", case=Case.LOC, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "низъцѣ"
    assert gen("синь", case=Case.NOM, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "синь"


def test_pronoun_and_numeral_examples():
    assert gen("онъ", case=Case.NOM, number=Number.SING, gender=Gender.MASC, person=Person.THIRD) == "онъ"
    assert gen("онъ", case=Case.GEN, number=Number.SING, gender=Gender.MASC, person=Person.THIRD) == "его"
    assert gen("онъ", case=Case.DAT, number=Number.SING, gender=Gender.FEM, person=Person.THIRD) == "еи"
    assert gen("онъ", case=Case.GEN, number=Number.SING, gender=Gender.FEM, person=Person.THIRD) == "еѣ"
    assert gen("мои", case=Case.NOM, number=Number.SING, gender=Gender.MASC) == "мои"
    assert gen("мои", case=Case.GEN, number=Number.SING, gender=Gender.MASC) == "моего"
    assert gen("нашь", case=Case.NOM, number=Number.SING, gender=Gender.FEM) == "наша"
    assert gen("къто", case=Case.GEN, number=Number.SING) == "кого"
    assert gen("чьто", case=Case.INS, number=Number.SING) == "чимь"
    assert gen("дъва", case=Case.NOM, number=Number.DUAL, gender=Gender.MASC) == "дъва"
    assert gen("дъва", case=Case.NOM, number=Number.DUAL, gender=Gender.FEM) == "дъвѣ"
    assert gen("трие", case=Case.NOM, number=Number.PLUR, gender=Gender.MASC) == "трие"
    assert gen("четыре", case=Case.NOM, number=Number.PLUR, gender=Gender.MASC) == "четыре"
    assert gen("оба", case=Case.NOM, number=Number.DUAL, gender=Gender.MASC) == "оба"
    # numeral 'one' declines like a hard adjective
    assert gen("единъ", case=Case.NOM, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "единъ"
    assert gen("единъ", case=Case.GEN, number=Number.SING, gender=Gender.MASC, definite=Definite.IND) == "едина"
    assert gen("единъ", case=Case.DAT, number=Number.SING, gender=Gender.FEM, definite=Definite.IND) == "единѣ"


def test_primary_form_is_unique_per_slot():
    for lemma in ("вълкъ", "добръ", "онъ"):
        by_slot = {}
        for f in LEX.all_forms(lemma):
            by_slot.setdefault(f.features.to_slot(), []).append(f)
        for slot, group in by_slot.items():
            assert sum(f.primary for f in group) == 1, (lemma, slot)
        forms = generate_all(lemma, case=Case.NOM, number=Number.SING, lexicon=LEX)
        assert forms and sum(f.primary for f in forms) == len(
            {f.features.to_slot() for f in forms}
        )


def test_generation_errors_are_explicit():
    with pytest.raises(GenerationError, match="no form of 'дъва' matches"):
        gen("дъва", case=Case.NOM, number=Number.SING, gender=Gender.MASC)
    with pytest.raises(GenerationError, match="is not applicable"):
        gen("вълкъ", case=Case.NOM, number=Number.SING, tense="Past")
    with pytest.raises(GenerationError, match="is not applicable"):
        gen("добръ", case=Case.NOM, number=Number.SING, gender=Gender.MASC, person=Person.FIRST)
    with pytest.raises(GenerationError, match="noun 'вълкъ' is Masc"):
        gen("вълкъ", case=Case.NOM, number=Number.SING, gender=Gender.FEM)
    with pytest.raises(GenerationError, match="unknown lemma"):
        gen("нѣтъ", case=Case.NOM, number=Number.SING)
    with pytest.raises(GenerationError, match="ambiguous"):
        gen("вълкъ", case=Case.LOC)  # three numbers
    with pytest.raises(GenerationError, match="add: Number"):
        gen("вълкъ", case=Case.LOC)
    with pytest.raises(GenerationError, match="add: Definite"):
        gen("добръ", case=Case.NOM, number=Number.SING, gender=Gender.FEM)
    with pytest.raises(GenerationError, match="unknown feature"):
        gen("вълкъ", Case="Nom", Bogus="x")
    with pytest.raises(GenerationError, match="unknown value"):
        gen("вълкъ", Case="Nominative")


def test_analyze_basic_and_syncretism():
    forms = analyze("вълцѣ", lexicon=LEX)
    assert [(f.lemma, f.form, f.features.to_slot(), f.primary) for f in forms] == [
        ("вълкъ", "вълцѣ", "Case=Loc|Number=Sing", True)
    ]
    assert forms[0].paradigm == "o-m"
    assert forms[0].rule == "velar2"
    assert forms[0].source == "WIKT-ORV"

    # homographs across slots and lemmas are all returned, primary first
    syn = analyze("вълкъ", lexicon=LEX)
    slots = {f.features.to_slot() for f in syn}
    assert slots == {"Case=Nom|Number=Sing", "Case=Acc|Number=Sing", "Case=Gen|Number=Plur"}
    assert syn[0].primary and all(f.lemma == "вълкъ" for f in syn)
    assert all(f.primary for f in syn)

    two = analyze("словеси", lexicon=LEX)
    assert {f.features.to_slot() for f in two} == {"Case=Dat|Number=Sing", "Case=Loc|Number=Sing"}
    assert all(f.lemma == "слово" for f in two)

    # a secondary variant is flagged, the primary comes first; дому is a
    # homograph across Gen.Sg, Dat.Sg (secondary) and Loc.Sg of the u-stem
    two_dat = analyze("дому", lexicon=LEX)
    domy = [f for f in two_dat if f.lemma == "домъ"]
    assert {f.features.to_slot() for f in domy} == {
        "Case=Gen|Number=Sing",
        "Case=Dat|Number=Sing",
        "Case=Loc|Number=Sing",
    }
    dat = [f for f in domy if f.features.to_slot() == "Case=Dat|Number=Sing"][0]
    loc = [f for f in domy if f.features.to_slot() == "Case=Loc|Number=Sing"][0]
    gen = [f for f in domy if f.features.to_slot() == "Case=Gen|Number=Sing"][0]
    assert dat.form == "дому" and dat.primary is False
    assert loc.form == "дому" and loc.primary is True
    assert gen.form == "дому" and gen.primary is True
    assert domy[-1].primary is False  # secondary row sorts last
    assert analyze("нѣтътакогъ", lexicon=LEX) == []
    assert analyze("", lexicon=LEX) == []


def test_analyze_normalisation_folds():
    norm, forms = analyze_with_normalization("ВЪЛЦѢ\u0301", lexicon=LEX)
    assert norm.form == "вълцѣ"
    assert "stress mark removed" in norm.folds and "lowercased" in norm.folds
    assert [f.lemma for f in forms] == ["вълкъ"]

    norm, forms = analyze_with_normalization("вълкоу", lexicon=LEX)  # оу digraph
    assert norm.form == "вълку"
    assert any("оу -> у" in fold for fold in norm.folds)
    assert {f.features.to_slot() for f in forms} >= {"Case=Dat|Number=Sing"}

    norm, forms = analyze_with_normalization("землꙗ", lexicon=LEX)
    assert norm.form == "земля"
    assert [f.lemma for f in forms] == ["земля"]

    norm, forms = analyze_with_normalization("свѣча", lexicon=LEX)
    assert norm.folds == ()
    assert [(f.lemma, f.features.to_slot(), f.form, f.rule) for f in forms] == [
        ("свѣча", "Case=Nom|Number=Sing", "свѣча", "ja_hush")
    ]


def test_round_trip_every_generated_form():
    total = 0
    files_payload = 0
    for lemma, entry in LEX.entries.items():
        forms = LEX.all_forms(lemma)
        assert forms, lemma
        for f in forms:
            total += 1
            hits = analyze(f.form, lexicon=LEX)
            assert any(
                h.lemma == lemma
                and h.features == f.features
                and h.form == f.form
                and h.primary == f.primary
                and h.paradigm == f.paradigm
                and h.source == f.source
                and h.rule == f.rule
                for h in hits
            ), (lemma, f.features.to_slot(), f.form)
            assert f.form and all(ch.isalpha() or ch in "ъь" for ch in f.form)
    assert total > 5000
    assert total == LEX.stats()["forms"]


def test_index_is_deterministic_and_primary_first():
    index = LEX.index()
    for form, hits in index.items():
        flags = [h.primary for h in hits]
        assert flags == sorted(flags, reverse=True), form
        # equal primary status -> sorted by lemma then slot then form
        keys = [(not h.primary, h.lemma, h.features.to_slot(), h.form) for h in hits]
        assert keys == sorted(keys), form
