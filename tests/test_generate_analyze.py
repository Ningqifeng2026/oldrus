"""Generation / analysis behaviour and the generate -> analyse round trip."""
import pytest

from oldrus import (
    Aspect,
    Case,
    Definite,
    Gender,
    GenerationError,
    Mood,
    Morph,
    Number,
    Person,
    Tense,
    VerbForm,
    Voice,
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
    assert total > 13000
    assert total == LEX.stats()["forms"]


def test_index_is_deterministic_and_primary_first():
    index = LEX.index()
    for form, hits in index.items():
        flags = [h.primary for h in hits]
        assert flags == sorted(flags, reverse=True), form
        # equal primary status -> sorted by lemma then slot then form
        keys = [(not h.primary, h.lemma, h.features.to_slot(), h.form) for h in hits]
        assert keys == sorted(keys), form


# ------------------------------------------------------------- M2: verbal engine
def test_verb_present_examples():
    # class I: e-present, consonant stems
    assert gen("нести", tense="Pres", person=1, number="Sing", verb_form="Fin") == "несу"
    assert gen("нести", tense="Pres", person=2, number="Sing", verb_form="Fin") == "несеши"
    assert gen("нести", tense="Pres", person=3, number="Sing", verb_form="Fin") == "несеть"
    assert gen("нести", tense="Pres", person=1, number="Dual", verb_form="Fin") == "несевѣ"
    assert gen("нести", tense="Pres", person=3, number="Plur", verb_form="Fin") == "несуть"
    assert gen("вести", tense="Pres", person=1, number="Sing", verb_form="Fin") == "веду"
    assert gen("вести", tense="Pres", person=3, number="Sing", verb_form="Fin") == "ведеть"
    # first palatalisation before a front vowel, then second before the imperative -и
    assert gen("печи", tense="Pres", person=2, number="Sing", verb_form="Fin") == "печеши"
    assert gen("печи", tense="Pres", person=1, number="Plur", verb_form="Fin") == "печемъ"
    assert gen("печи", tense="Pres", person=1, number="Sing", verb_form="Fin") == "пеку"
    assert gen("печи", tense="Pres", person=3, number="Plur", verb_form="Fin") == "пекуть"
    assert gen("печи", mood="Imp", person=2, number="Sing", verb_form="Fin") == "пеци"
    assert gen("мощи", mood="Imp", person=2, number="Sing", verb_form="Fin") == "мози"
    # class II: -ну- stems (present stem двигн-)
    assert gen("двигнути", tense="Pres", person=1, number="Sing", verb_form="Fin") == "двигну"
    assert gen("двигнути", tense="Pres", person=2, number="Sing", verb_form="Fin") == "двигнеши"
    assert gen("двигнути", tense="Pres", person=3, number="Plur", verb_form="Fin") == "двигнуть"
    assert gen("двигнути", mood="Imp", person=2, number="Sing", verb_form="Fin") == "двигни"
    # class III: j-present vowel stems
    assert gen("знати", tense="Pres", person=1, number="Sing", verb_form="Fin") == "знаю"
    assert gen("знати", tense="Pres", person=3, number="Sing", verb_form="Fin") == "знаеть"
    assert gen("знати", tense="Pres", person=3, number="Plur", verb_form="Fin") == "знають"
    assert gen("писати", tense="Pres", person=1, number="Sing", verb_form="Fin") == "пишу"
    assert gen("писати", tense="Pres", person=2, number="Sing", verb_form="Fin") == "пишеши"
    assert gen("писати", tense="Pres", person=3, number="Plur", verb_form="Fin") == "пишуть"
    assert gen("писати", mood="Imp", person=2, number="Sing", verb_form="Fin") == "пиши"
    assert gen("глаголати", tense="Pres", person=1, number="Sing", verb_form="Fin") == "глаголю"
    assert gen("глаголати", tense="Pres", person=3, number="Plur", verb_form="Fin") == "глаголють"
    assert gen("вѣровати", tense="Pres", person=1, number="Sing", verb_form="Fin") == "вѣрую"
    assert gen("вѣровати", tense="Pres", person=3, number="Sing", verb_form="Fin") == "вѣруеть"
    assert gen("бити", tense="Pres", person=3, number="Sing", verb_form="Fin") == "биеть"
    # class IV: i-conjugation
    assert gen("ходити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "хожу"
    assert gen("ходити", tense="Pres", person=2, number="Sing", verb_form="Fin") == "ходиши"
    assert gen("ходити", tense="Pres", person=3, number="Sing", verb_form="Fin") == "ходить"
    assert gen("ходити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "ходять"
    assert gen("ходити", mood="Imp", person=2, number="Sing", verb_form="Fin") == "ходи"
    assert gen("любити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "люблю"
    assert gen("любити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "любять"
    assert gen("любити", tense="Past", voice="Pass", verb_form="Part") == "любленъ"
    assert gen("просити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "прошу"
    assert gen("просити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "просять"
    assert gen("просити", tense="Past", voice="Pass", verb_form="Part") == "прошенъ"
    assert gen("учити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "учу"
    assert gen("учити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "учать"
    assert gen("учити", tense="Pres", voice="Act", verb_form="Part") == "уча"
    assert gen("красити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "красять"
    assert gen("красити", tense="Past", voice="Pass", verb_form="Part") == "крашенъ"
    assert gen("правити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "правлю"
    assert gen("правити", tense="Pres", voice="Act", verb_form="Part") == "правя"
    assert gen("правити", tense="Past", voice="Pass", verb_form="Part") == "правленъ"


def test_verb_past_system_and_participles():
    # aorist
    assert gen("нести", tense="Aor", person=1, number="Sing", verb_form="Fin") == "несохъ"
    assert gen("нести", tense="Aor", person=2, number="Sing", verb_form="Fin") == "несе"
    assert gen("нести", tense="Aor", person=1, number="Dual", verb_form="Fin") == "несоховѣ"
    assert gen("нести", tense="Aor", person=2, number="Dual", verb_form="Fin") == "несоста"
    assert gen("нести", tense="Aor", person=1, number="Plur", verb_form="Fin") == "несохомъ"
    assert gen("нести", tense="Aor", person=3, number="Plur", verb_form="Fin") == "несоша"
    assert gen("знати", tense="Aor", person=1, number="Sing", verb_form="Fin") == "знахъ"
    assert gen("знати", tense="Aor", person=2, number="Sing", verb_form="Fin") == "зна"
    assert gen("знати", tense="Aor", person=3, number="Plur", verb_form="Fin") == "знаша"
    assert gen("ходити", tense="Aor", person=1, number="Sing", verb_form="Fin") == "ходихъ"
    assert gen("ходити", tense="Aor", person=3, number="Plur", verb_form="Fin") == "ходиша"
    # Old Russian imperfect
    assert gen("нести", tense="Impf", person=1, number="Sing", verb_form="Fin") == "несяхъ"
    assert gen("нести", tense="Impf", person=3, number="Sing", verb_form="Fin") == "несяше"
    from oldrus import generate_all

    assert gen("нести", tense="Impf", person=3, number="Plur", verb_form="Fin") == "несяху"
    assert [f.form for f in generate_all(
        "нести", tense="Impf", person=3, number="Plur", verb_form="Fin", lexicon=LEX
    )] == ["несяху", "несяхуть"]
    assert gen("знати", tense="Impf", person=3, number="Sing", verb_form="Fin") == "знаше"
    assert gen("имѣти", tense="Impf", person=1, number="Sing", verb_form="Fin") == "имяхъ"
    assert gen("имѣти", tense="Impf", person=3, number="Plur", verb_form="Fin") == "имяху"
    assert gen("писати", tense="Impf", person=3, number="Sing", verb_form="Fin") == "писаше"
    assert gen("ходити", tense="Impf", person=1, number="Sing", verb_form="Fin") == "хожахъ"
    assert gen("ходити", tense="Impf", person=3, number="Sing", verb_form="Fin") == "хожаше"
    assert gen("любити", tense="Impf", person=3, number="Sing", verb_form="Fin") == "любляше"
    assert gen("учити", tense="Impf", person=3, number="Sing", verb_form="Fin") == "учаше"
    assert gen("правити", tense="Impf", person=3, number="Sing", verb_form="Fin") == "правляше"
    # l-participle (all nine cells)
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "неслъ"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Fem") == "несла"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Neut") == "несло"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Dual", gender="Masc") == "несла"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Dual", gender="Fem") == "неслѣ"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Plur", gender="Masc") == "несли"
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Plur", gender="Fem") == "неслы"
    assert gen("вести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "велъ"
    assert gen("плести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "плелъ"
    assert gen("мести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "мелъ"
    assert gen("сѣсти", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "сѣлъ"
    assert gen("ходити", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "ходилъ"
    assert gen("молитися", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "молилъся"
    # participles (short nominative singular masculine)
    assert gen("нести", tense="Pres", voice="Act", verb_form="Part") == "неса"
    assert gen("нести", tense="Pres", voice="Pass", verb_form="Part") == "несомъ"
    # Past active participle I (несъ) shares its features with the l-participle
    # (неслъ); supply Number+Gender to select the l-participle.
    assert gen("нести", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "неслъ"
    past_act = [f.form for f in generate_all(
        "нести", tense="Past", voice="Act", verb_form="Part", lexicon=LEX
    )]
    assert "несъ" in past_act and "неслъ" in past_act
    assert gen("нести", tense="Past", voice="Pass", verb_form="Part") == "несенъ"
    assert gen("знати", tense="Pres", voice="Act", verb_form="Part") == "зная"
    assert gen("знати", tense="Pres", voice="Pass", verb_form="Part") == "знаемъ"
    assert gen("писати", tense="Pres", voice="Pass", verb_form="Part") == "пишемъ"
    assert gen("писати", tense="Past", voice="Pass", verb_form="Part") == "писатъ"
    assert gen("писати", tense="Pres", voice="Act", verb_form="Part") == "пиша"
    assert gen("ходити", tense="Pres", voice="Act", verb_form="Part") == "ходя"
    assert gen("ходити", tense="Pres", voice="Pass", verb_form="Part") == "ходимъ"
    assert gen("ходити", tense="Past", voice="Pass", verb_form="Part") == "хоженъ"
    assert gen("двигнути", tense="Pres", voice="Act", verb_form="Part") == "двигна"
    assert gen("двигнути", tense="Pres", voice="Pass", verb_form="Part") == "двигномъ"
    assert gen("двигнути", tense="Past", voice="Pass", verb_form="Part") == "движенъ"
    assert gen("разумѣти", tense="Pres", voice="Pass", verb_form="Part") == "разумѣемъ"
    assert gen("разумѣти", tense="Past", voice="Pass", verb_form="Part") == "разумѣнъ"


def test_verb_irregular_examples():
    # быти
    assert gen("быти", tense="Pres", person=1, number="Sing", verb_form="Fin") == "есмь"
    assert gen("быти", tense="Pres", person=2, number="Sing", verb_form="Fin") == "еси"
    assert gen("быти", tense="Pres", person=3, number="Sing", verb_form="Fin") == "есть"
    assert gen("быти", tense="Pres", person=1, number="Plur", verb_form="Fin") == "есмъ"
    assert gen("быти", tense="Aor", person=1, number="Sing", verb_form="Fin") == "быхъ"
    assert gen("быти", tense="Aor", person=2, number="Sing", verb_form="Fin") == "бы"
    assert gen("быти", mood="Imp", person=2, number="Sing", verb_form="Fin") == "буди"
    assert gen("быти", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "былъ"
    assert gen("быти", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Fem") == "была"
    assert gen("быти", tense="Pres", voice="Act", verb_form="Part") == "сы"
    # ити, поити, речи, хотѣти
    assert gen("ити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "иду"
    assert gen("ити", tense="Pres", person=3, number="Plur", verb_form="Fin") == "идуть"
    assert gen("ити", tense="Aor", person=3, number="Plur", verb_form="Fin") == "идоша"
    assert gen("ити", tense="Past", voice="Act", verb_form="Part", number="Sing", gender="Masc") == "шьлъ"
    assert gen("поити", tense="Pres", person=1, number="Sing", verb_form="Fin") == "поиду"
    assert gen("речи", tense="Pres", person=1, number="Sing", verb_form="Fin") == "реку"
    assert gen("речи", tense="Pres", person=2, number="Sing", verb_form="Fin") == "речеши"
    assert gen("речи", tense="Aor", person=1, number="Sing", verb_form="Fin") == "рекохъ"
    assert gen("речи", tense="Aor", person=3, number="Plur", verb_form="Fin") == "рекоша"
    assert gen("хотѣти", tense="Pres", person=1, number="Sing", verb_form="Fin") == "хочу"
    assert gen("хотѣти", tense="Pres", person=3, number="Sing", verb_form="Fin") == "хочеть"
    assert gen("хотѣти", tense="Pres", person=3, number="Plur", verb_form="Fin") == "хотять"


def test_verb_reflexive_and_zero_endings():
    assert gen("учитися", tense="Pres", person=1, number="Sing", verb_form="Fin") == "учуся"
    assert gen("учитися", tense="Pres", person=3, number="Plur", verb_form="Fin") == "учаться"
    assert gen("учитися", mood="Imp", person=2, number="Sing", verb_form="Fin") == "учися"
    assert gen("съставитися", tense="Pres", person=3, number="Sing", verb_form="Fin") == "съставиться"
    # aorist 2/3sg of vowel stems has no ending
    assert gen("знати", tense="Aor", person=2, number="Sing", verb_form="Fin") == "зна"
    assert gen("ходити", tense="Aor", person=3, number="Sing", verb_form="Fin") == "ходи"


def test_periphrastic_perfect_and_pluperfect():
    from oldrus.verbal import periphrastic

    assert periphrastic("нести", "Perf", 1, "Sing", "Masc", lexicon=LEX) == "неслъ есмь"
    assert periphrastic("нести", "Perf", 1, "Sing", "Fem", lexicon=LEX) == "несла есмь"
    assert periphrastic("нести", "Perf", 2, "Sing", "Masc", lexicon=LEX) == "неслъ еси"
    assert periphrastic("нести", "Perf", 3, "Sing", "Masc", lexicon=LEX) == "неслъ есть"
    assert periphrastic("нести", "Perf", 3, "Plur", "Masc", lexicon=LEX) == "несли суть"
    assert periphrastic("нести", "Plup", 1, "Sing", "Masc", lexicon=LEX) == "неслъ бѣахъ"
    assert periphrastic("нести", "Plup", 3, "Sing", "Fem", lexicon=LEX) == "несла бѣаше"
    assert periphrastic("молитися", "Perf", 1, "Sing", "Masc", lexicon=LEX) == "молилъся есмь"
    assert periphrastic("ходити", "Perf", 3, "Plur", "Fem", lexicon=LEX) == "ходилы суть"
    with pytest.raises(KeyError):
        periphrastic("нѣтъ", "Perf", 1, "Sing", "Masc", lexicon=LEX)
    with pytest.raises(ValueError):
        periphrastic("нести", "Pres", 1, "Sing", "Masc", lexicon=LEX)


def test_analyze_verb_forms_and_provenance():
    hits = analyze("несоша", lexicon=LEX)
    assert [(h.lemma, h.pos, h.features.to_slot(), h.paradigm, h.source) for h in hits] == [
        ("нести", "VERB", "Number=Plur|Person=3|Tense=Aor|Mood=Ind|VerbForm=Fin", "verb-1", "IVANOV-1990")
    ]
    hits = analyze("хожу", lexicon=LEX)
    assert [(h.lemma, h.paradigm, h.rule) for h in hits] == [("ходити", "verb-4", "iv_1")]
    # homonymy: 2sg and 3sg imperfect (ход-и-ти), 2sg/3sg aorist and other lemmas
    hits = analyze("хожаше", lexicon=LEX)
    slots = {h.features.to_slot() for h in hits if h.lemma == "ходити"}
    assert slots == {
        "Number=Sing|Person=2|Tense=Impf|Mood=Ind|VerbForm=Fin",
        "Number=Sing|Person=3|Tense=Impf|Mood=Ind|VerbForm=Fin",
    }
    assert all(h.rule == "iv_impf" for h in hits if h.lemma == "ходити")
    # irregular verb rows are sourced from Wiktionary, with primary flag
    hits = analyze("быхъ", lexicon=LEX)
    byti = [h for h in hits if h.lemma == "быти" and h.features.tense is Tense.AOR]
    assert byti and byti[0].source == "WIKT-ORV" and byti[0].primary is True
    hits = analyze("бѣхъ", lexicon=LEX)
    byti = [h for h in hits if h.lemma == "быти" and h.features.tense is Tense.AOR]
    assert byti and any(h.primary is False for h in byti)
    # verb forms normalise like nominal ones (оу digraph, ѧ, stress)
    norm, forms = analyze_with_normalization("хожахѫ", lexicon=LEX)
    assert norm.form == "хожаху"
    assert any(f.lemma == "ходити" and f.form == "хожаху" for f in forms)
    # unknown surface form
    assert analyze("неслъесмь", lexicon=LEX) == []
