"""Tests for the evaluation harness (M3, v0.3.0)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from oldrus import load_lexicon
from oldrus.evaluate import (
    SCORED_UPOS,
    TREEBANK_FILES,
    GoldToken,
    canonical_lemma,
    eval_normalize,
    evaluate,
    format_report,
    gold_slot,
    load_treebank,
    period_of,
    read_conllu,
)
from oldrus.evaluate import _clean_form, _exclusion_reason, _has_abbreviation_mark

FIXTURE = """\
# newdoc id = texts/birchbark/001
# sent_id = 001
# text = вълка и вълцѣ
1\tвълка\tвълкъ\tNOUN\t_\tCase=Gen|Gender=Masc|Number=Sing\t0\troot\t_\t_
2\tи\tи\tCCONJ\t_\t_\t1\tcc\t_\t_
3\tвълцѣ\tвълкъ\tNOUN\t_\tCase=Loc|Gender=Masc|Number=Sing\t1\tconj\t_\t_
4\tвълкъ\tвълкъ\tNOUN\t_\tCase=Nom|Gender=Masc|Number=Sing\t1\tnsubj\t_\t_

# newdoc id = texts/birchbark/002
# sent_id = 002
# text = добрыи
1\tдобрыи\tдобрыи\tADJ\t_\tCase=Nom|Degree=Pos|Gender=Masc|Number=Sing\t0\troot\t_\t_
"""


def _write_fixture(tmp_path: Path) -> Path:
    """Write a tiny treebank in the layout scripts/fetch_eval.py produces."""
    for name in TREEBANK_FILES.values():
        (tmp_path / name).write_text(FIXTURE, encoding="utf-8")
    (tmp_path / "MANIFEST.json").write_text(
        json.dumps({"repo": "example/toy", "commit": "abc123", "commit_date": "2020-01-01"}),
        encoding="utf-8",
    )
    return tmp_path


# ------------------------------------------------------------- normalisation
def test_eval_normalize_folds_birchbark_letters():
    assert eval_normalize("кнѧзь") == "князь"
    assert eval_normalize("ꙗзъ") == "язъ"
    assert eval_normalize("ѹрокъ") == "урокъ"
    assert eval_normalize("ꙋрокъ") == "урокъ"
    assert eval_normalize("дѣти") == "дѣти"  # ѣ is kept
    assert eval_normalize("сн҃ъ") == "снъ"  # titlo is dropped
    assert eval_normalize("слово") == "слово"


def test_clean_form_removes_markup():
    assert _clean_form("с[е](ла") == "села"
    assert _clean_form("къни(гами)") == "кънигами"
    assert _clean_form("не<lbr/>бесѣ") == "небесѣ"
    assert _clean_form("·е҃·") == "е"  # markup and titlo are stripped
    assert _clean_form("-----ина") is None
    assert _clean_form("ꙗ") == "ꙗ"


def test_abbreviation_mark():
    assert _has_abbreviation_mark("сн҃ъ")
    assert not _has_abbreviation_mark("сынъ")
    assert not _has_abbreviation_mark("ӓвьсе")  # diaeresis is not a titlo


# ------------------------------------------------------------------- parsing
def test_read_conllu_metadata(tmp_path):
    path = tmp_path / "sample.conllu"
    path.write_text(FIXTURE, encoding="utf-8")
    tokens = list(read_conllu(path, "test"))
    assert len(tokens) == 5
    first = tokens[0]
    assert isinstance(first, GoldToken)
    assert (first.form, first.lemma, first.upos) == ("вълка", "вълкъ", "NOUN")
    assert first.feats == {"Case": "Gen", "Gender": "Masc", "Number": "Sing"}
    assert first.doc == "texts/birchbark/001"
    assert first.sent_id == "001"
    assert first.split == "test"
    assert tokens[-1].doc == "texts/birchbark/002"


def test_read_conllu_skips_ranges_and_empty_nodes(tmp_path):
    path = tmp_path / "sample.conllu"
    path.write_text(
        "# sent_id = x\n"
        "1-2\tкто-то\t_\t_\t_\t_\t_\t_\t_\t_\n"
        "1\tкто\tкто\tPRON\t_\t_\t_\t_\t_\t_\n"
        "1.1\tя\t_\t_\t_\t_\t_\t_\t_\t_\n"
        "2\tто\tто\tPRON\t_\t_\t_\t_\t_\t_\n",
        encoding="utf-8",
    )
    tokens = list(read_conllu(path))
    assert [t.form for t in tokens] == ["кто", "то"]


def test_load_treebank_unknown_split(tmp_path):
    with pytest.raises(ValueError):
        load_treebank(tmp_path, ("bogus",))


def test_load_treebank_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_treebank(tmp_path, ("test",))


# ------------------------------------------------------------------- mapping
def test_canonical_lemma_exact():
    lex = load_lexicon()
    assert canonical_lemma("вълкъ", "NOUN", lex) == ("вълкъ", "exact")
    assert canonical_lemma("кнѧзь", "NOUN", lex) == ("князь", "exact")
    assert canonical_lemma("неизвестное", "NOUN", lex) == (None, "missing")


def test_canonical_lemma_adjective_long_form():
    lex = load_lexicon()
    # gold lemma is the long form, the lexicon stores the short one
    assert canonical_lemma("добрыи", "ADJ", lex) == ("добръ", "adj-long")
    # a long form must not map onto a noun that happens to look like the stem
    assert canonical_lemma("другыи", "ADJ", lex) == (None, "missing")
    # a DET lemma may map onto a pronoun
    assert canonical_lemma("сеи", "DET", lex) == ("сь", "adj-long")


def test_gold_slot_nominal():
    morph, reason = gold_slot("NOUN", {"Case": "Nom", "Number": "Sing", "Gender": "Masc"})
    assert reason is None and morph is not None
    assert morph.to_slot() == "Case=Nom|Number=Sing"
    assert gold_slot("NOUN", {"Case": "Nom", "Number": "Count"}) == (None, "Number=Count")
    assert gold_slot("NOUN", {"Case": "Nom,Gen", "Number": "Sing"})[0] is None


def test_gold_slot_adjective_definiteness():
    short, _ = gold_slot("ADJ", {"Case": "Nom", "Number": "Sing", "Gender": "Masc", "Variant": "Short"})
    assert short.to_slot() == "Case=Nom|Number=Sing|Gender=Masc|Definite=Ind"
    long, _ = gold_slot("ADJ", {"Case": "Nom", "Number": "Sing", "Gender": "Masc"})
    assert long.to_slot() == "Case=Nom|Number=Sing|Gender=Masc|Definite=Def"
    assert gold_slot("ADJ", {"Case": "Nom", "Number": "Sing", "Gender": "Masc", "Degree": "Cmp"})[0] is None


def test_gold_slot_verb():
    lpart, _ = gold_slot(
        "VERB",
        {"Gender": "Masc", "Number": "Sing", "Person": "3", "Tense": "Past",
         "VerbForm": "PartRes", "Voice": "Act"},
    )
    assert lpart.to_slot() == "Number=Sing|Gender=Masc|Tense=Past|Voice=Act|VerbForm=Part"
    fin, _ = gold_slot("VERB", {"Mood": "Ind", "Number": "Sing", "Person": "3",
                                "Tense": "Pqp", "VerbForm": "Fin", "Voice": "Act"})
    assert fin.to_slot() == "Number=Sing|Person=3|Tense=Plup|Mood=Ind|VerbForm=Fin"
    imp, _ = gold_slot("VERB", {"Mood": "Ind", "Number": "Sing", "Person": "3",
                                "Tense": "Imp", "VerbForm": "Fin"})
    assert imp.tense.value == "Impf"
    # imperative: no tense in the treebank and no tense in the slot
    imperative, reason = gold_slot("VERB", {"Mood": "Imp", "Number": "Sing", "Person": "2",
                                            "VerbForm": "Fin"})
    assert reason is None
    assert imperative.to_slot() == "Number=Sing|Person=2|Mood=Imp|VerbForm=Fin"
    # present forms of быти carry no VerbForm in the treebank
    byti, reason = gold_slot("AUX", {"Number": "Sing", "Person": "2", "Tense": "Pres"})
    assert reason is None and byti.tense.value == "Pres" and byti.mood.value == "Ind"
    # unmodelled values
    assert gold_slot("VERB", {"Mood": "Cnd", "Number": "Sing", "Person": "3",
                              "VerbForm": "Fin"})[0] is None
    assert gold_slot("VERB", {"Mood": "Ind", "Number": "Sing", "Person": "3",
                              "Tense": "Fut", "VerbForm": "Fin"})[0] is None
    assert gold_slot("VERB", {"Case": "Gen", "Gender": "Masc", "Number": "Sing",
                              "Tense": "Past", "VerbForm": "Part", "Voice": "Act"})[0] is None


def test_period_of():
    assert period_of("1180-1200") == "12th c."
    assert period_of("1380-1400") == "14th c."
    assert period_of("") == "unknown"


# ------------------------------------------------------------------ exclusion
def test_exclusion_reasons():
    def token(**kw):
        base = dict(form="вълкъ", lemma="вълкъ", upos="NOUN", feats={}, misc={},
                    deprel="root", doc="d", date="", sent_id="s")
        base.update(kw)
        return GoldToken(**base)

    assert _exclusion_reason(token()) is None
    assert _exclusion_reason(token(upos="CCONJ")) == "pos:CCONJ"
    assert _exclusion_reason(token(misc={"Fragment": "Yes"})) == "fragment"
    assert _exclusion_reason(token(misc={"Typo": "Yes"})) == "typo"
    assert _exclusion_reason(token(lemma="_")) == "no-lemma"
    assert _exclusion_reason(token(form="сн҃ъ")) == "abbreviation"
    assert _exclusion_reason(token(form="-----")) == "non-alphabetic"
    assert _exclusion_reason(token(form="с[е](ла")) is None


# ------------------------------------------------------------------ evaluate
def test_evaluate_fixture(tmp_path):
    data = _write_fixture(tmp_path)
    report = evaluate(data, splits=("test",))
    assert report["dataset"]["commit"] == "abc123"
    assert report["dataset"]["splits"] == {"test": 5}
    assert report["dataset"]["tokens"] == 5
    assert report["dataset"]["scored"] == 4
    assert report["dataset"]["excluded"] == {"pos:CCONJ": 1}
    cov = report["coverage"]
    assert cov["covered"] == 4 and cov["rate"] == 1.0
    gen = report["generation"]
    assert gen["correct"] == 4 and gen["accuracy"] == 1.0
    assert gen["by_upos"]["NOUN"]["tokens"] == 3
    assert gen["by_case"]["Gen"]["correct"] == 1
    assert gen["by_class"]["o-m"]["tokens"] == 3
    assert report["analysis"]["recall"] == 1.0
    assert report["features"]["f1"] == 1.0
    assert report["strata"]["period"] == {
        "unknown": {
            "tokens": 4, "covered": 4, "coverage": 1.0,
            "analysis_recall": 1.0, "generation_accuracy": 1.0,
        }
    }


def test_evaluate_detects_wrong_generation(tmp_path):
    """A form that the engine does not generate must be counted as an error."""
    data = tmp_path
    bad = FIXTURE.replace("3\tвълцѣ\tвълкъ\tNOUN", "3\tвълкѣ\tвълкъ\tNOUN")
    (data / TREEBANK_FILES["test"]).write_text(bad, encoding="utf-8")
    report = evaluate(data, splits=("test",))
    gen = report["generation"]
    assert gen["correct"] == 3
    assert report["errors"]["generation_categories"]
    assert report["coverage"]["rate"] == 1.0


def test_evaluate_requires_data(tmp_path):
    with pytest.raises(FileNotFoundError):
        evaluate(tmp_path, splits=("test",))


def test_format_report_contains_sections(tmp_path):
    report = evaluate(_write_fixture(tmp_path), splits=("test",))
    text = format_report(report)
    for needle in ("Coverage", "Analysis", "Generation", "Features", "By period"):
        assert needle in text
    assert "example/toy" in text


# ----------------------------------------------------------------------- CLI
def test_cli_eval_json(tmp_path, capsys):
    from oldrus.cli import main

    data = _write_fixture(tmp_path)
    code = main(["eval", "--data", str(data), "--split", "test", "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["coverage"]["rate"] == 1.0


def test_cli_eval_missing_data(tmp_path, capsys):
    from oldrus.cli import main

    code = main(["eval", "--data", str(tmp_path), "--split", "test"])
    assert code == 2
    assert "fetch_eval.py" in capsys.readouterr().err


def test_scored_upost_constant():
    assert "NOUN" in SCORED_UPOS and "PUNCT" not in SCORED_UPOS
