"""CLI smoke tests for info/features and the M2 commands."""
import json

from oldrus import __version__
from oldrus.cli import main


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_version(capsys):
    try:
        main(["--version"])
    except SystemExit as exc:
        assert exc.code == 0
    out = capsys.readouterr().out
    assert out.strip() == "oldrus %s" % __version__


def test_no_args_prints_help(capsys):
    code, out, err = run(capsys)
    assert code == 0
    assert "usage: oldrus" in out
    assert "analyze" in out and "generate" in out and "paradigm" in out and "lexicon" in out


    assert "phrase" in out

def test_info(capsys):
    code, out, err = run(capsys, "info")
    assert code == 0
    assert "oldrus 0.2.0" in out
    assert "M2" in out
    assert "nominal engine" in out and "verbal engine" in out
    assert "lexicon: 371 lemmas" in out
    assert "129 verbs" in out
    assert "6 verb paradigms" in out


def test_features(capsys):
    code, out, err = run(capsys, "features")
    assert code == 0
    assert "Case" in out and "Definite" in out and "VerbForm" in out
    assert "Voc" in out and "Sup" in out
    assert "definite" not in out


def test_features_demo_json(capsys):
    code, out, err = run(capsys, "features", "--demo")
    assert code == 0
    demo_line = [l for l in out.splitlines() if l.startswith("demo:")][0]
    assert json.loads(demo_line.split("demo:", 1)[1]) == {
        "Case": "Nom",
        "Number": "Sing",
        "Gender": "Fem",
    }


def test_generate_plain(capsys):
    code, out, err = run(capsys, "generate", "вълкъ", "--case", "Loc", "--number", "Sing")
    assert code == 0 and err == ""
    assert out.strip() == "вълцѣ"


def test_generate_case_insensitive_choices(capsys):
    code, out, err = run(capsys, "generate", "рука", "--case", "dat", "--number", "sing")
    assert code == 0 and out.strip() == "руцѣ"


def test_generate_adjective(capsys):
    code, out, err = run(
        capsys, "generate", "добръ", "--case", "Nom", "--number", "Sing",
        "--gender", "Fem", "--definite", "Def",
    )
    assert code == 0 and out.strip() == "добрая"
    code, out, err = run(
        capsys, "generate", "добръ", "--case", "Nom", "--number", "Sing",
        "--gender", "Masc", "--definite", "Ind",
    )
    assert code == 0 and out.strip() == "добръ"


def test_generate_all(capsys):
    code, out, err = run(capsys, "generate", "домъ", "--case", "Dat", "--number", "Sing", "--all")
    assert code == 0
    lines = [l.split("\t") for l in out.strip().splitlines()]
    assert lines == [
        ["домови", "Case=Dat|Number=Sing", "primary"],
        ["дому", "Case=Dat|Number=Sing", "secondary"],
    ]


def test_generate_json(capsys):
    code, out, err = run(capsys, "generate", "вълкъ", "--case", "Loc", "--number", "Sing", "--json")
    assert code == 0
    assert json.loads(out) == {
        "lemma": "вълкъ",
        "form": "вълцѣ",
        "features": {"Case": "Loc", "Number": "Sing"},
    }


def test_generate_json_all(capsys):
    code, out, err = run(capsys, "generate", "домъ", "--case", "Dat", "--number", "Sing", "--all", "--json")
    assert code == 0
    payload = json.loads(out)
    assert [p["form"] for p in payload] == ["домови", "дому"]
    assert [p["primary"] for p in payload] == [True, False]
    assert payload[0]["paradigm"] == "u-m"


def test_generate_ambiguous_error(capsys):
    code, out, err = run(capsys, "generate", "вълкъ", "--case", "Loc")
    assert code == 2 and out == ""
    assert "ambiguous" in err and "Number" in err
    code, out, err = run(capsys, "generate", "вълкъ", "--case", "Loc", "--number", "Sing", "--gender", "Fem")
    assert code == 2
    assert "Masc" in err


def test_generate_unknown_lemma_and_bad_value(capsys):
    code, out, err = run(capsys, "generate", "нѣтъ", "--case", "Nom", "--number", "Sing")
    assert code == 2 and "unknown lemma" in err
    try:
        main(["generate", "вълкъ", "--case", "Nominative"])
    except SystemExit as exc:
        assert exc.code == 2
    err = capsys.readouterr().err
    assert "invalid case" in err


def test_generate_person_for_pronoun(capsys):
    code, out, err = run(
        capsys, "generate", "онъ", "--case", "Gen", "--number", "Sing",
        "--gender", "Masc", "--person", "3",
    )
    assert code == 0 and out.strip() == "его"


def test_analyze_human(capsys):
    code, out, err = run(capsys, "analyze", "вълцѣ")
    assert code == 0
    assert "вълкъ" in out and "NOUN" in out
    assert "Case=Loc|Number=Sing" in out and "вълцѣ" in out
    assert "o-m" in out and "rule velar2" in out and "WIKT-ORV" in out


def test_analyze_human_multiple_words_and_no_analysis(capsys):
    code, out, err = run(capsys, "analyze", "вълкоу", "нѣтъ")
    assert code == 0
    assert "вълкоу -> вълку" in out
    assert "оу -> у" in out
    assert "вълкъ" in out and "(no analysis)" in out
    assert "нѣтъ\n  (no analysis)" in out


def test_analyze_json(capsys):
    code, out, err = run(capsys, "analyze", "вълкоу", "--json")
    assert code == 0
    payload = json.loads(out)
    assert len(payload) == 1
    item = payload[0]
    assert item["word"] == "вълкоу" and item["normalized"] == "вълку"
    assert any("оу -> у" in fold for fold in item["folds"])
    assert any(a["lemma"] == "вълкъ" and a["form"] == "вълку" for a in item["analyses"])
    assert set(item["analyses"][0]) == {
        "lemma", "pos", "features", "form", "primary", "paradigm", "rule", "source",
    }


def test_paradigm_human(capsys):
    code, out, err = run(capsys, "paradigm", "вълкъ", "--number", "Sing")
    assert code == 0
    lines = out.strip().splitlines()
    assert lines[0] == "вълкъ  NOUN  o-m  [WIKT-ORV]"
    assert lines[1] == "  Case=Nom|Number=Sing  вълкъ"
    assert "  Case=Loc|Number=Sing  вълцѣ  rule velar2" in lines
    assert "  Case=Voc|Number=Sing  вълче  rule velar1" in lines
    assert len(lines) == 1 + 7


def test_paradigm_json_and_unknown(capsys):
    code, out, err = run(capsys, "paradigm", "домъ", "--number", "Sing", "--json")
    assert code == 0
    payload = json.loads(out)
    assert len(payload) == 8  # 7 slots + the secondary dative variant
    dat = [p for p in payload if p["features"].get("Case") == "Dat"]
    assert [(p["form"], p["primary"]) for p in dat] == [("домови", True), ("дому", False)]
    code, out, err = run(capsys, "paradigm", "нѣтъ")
    assert code == 2 and "unknown lemma" in err


def test_lexicon_listing(capsys):
    code, out, err = run(capsys, "lexicon")
    assert code == 0
    lines = out.strip().splitlines()
    assert lines[0] == "lemma\tpos\tparadigm\tgender\tgloss_en\tgloss_zh"
    assert len(lines) == 1 + 371
    assert "вълкъ\tNOUN\to-m\tMasc\twolf\t狼" in lines
    assert "добръ\tADJ\tadj-hard\t\tgood\t好的" in lines
    assert "нести\tVERB\tverb-1\t\tcarry\t携带" in lines
    assert "быти\tVERB\tirr\t\tbe\t是" in lines


def test_lexicon_json(capsys):
    code, out, err = run(capsys, "lexicon", "--json")
    assert code == 0
    payload = json.loads(out)
    assert len(payload) == 371
    wolf = payload[0]
    assert set(wolf) == {"lemma", "pos", "paradigm", "gender", "aspect", "gloss_en", "gloss_zh", "source", "notes"}
    assert wolf["lemma"] == "вълкъ" and wolf["gender"] == "Masc" and wolf["source"] == "WIKT-ORV"
    by_lemma = {p["lemma"]: p for p in payload}
    assert by_lemma["нести"]["pos"] == "VERB" and by_lemma["нести"]["aspect"] == "Imp"
    assert by_lemma["принести"]["aspect"] == "Perf"
    assert by_lemma["быти"]["paradigm"] == "irr" and by_lemma["быти"]["gender"] is None


def test_lexicon_stats(capsys):
    code, out, err = run(capsys, "lexicon", "--stats")
    assert code == 0
    assert "lemmas: 371" in out
    assert "paradigms: 16" in out
    assert "alternations: 14" in out
    assert "verb paradigms: 6" in out
    assert "WIKT-ORV=" in out and "IVANOV-1990=" in out


def test_lexicon_stats_json(capsys):
    code, out, err = run(capsys, "lexicon", "--stats", "--json")
    assert code == 0
    stats = json.loads(out)
    assert stats["lemmas"] == 371
    assert stats["paradigms"] == 16
    assert stats["verb_paradigms"] == 6
    assert stats["alternations"] == 14
    assert stats["forms"] > 13000
    assert stats["by_pos"] == {"ADJ": 21, "NOUN": 206, "NUM": 4, "PRON": 11, "VERB": 129}


# --------------------------------------------------------------- M2 verbal CLI
def test_generate_verb(capsys):
    code, out, err = run(
        capsys, "generate", "нести", "--tense", "Pres", "--person", "1",
        "--number", "Sing", "--verb-form", "Fin",
    )
    assert code == 0 and err == "" and out.strip() == "несу"
    code, out, err = run(
        capsys, "generate", "нести", "--tense", "Aor", "--person", "3",
        "--number", "Plur", "--verb-form", "Fin",
    )
    assert code == 0 and out.strip() == "несоша"
    code, out, err = run(
        capsys, "generate", "нести", "--tense", "Impf", "--person", "3",
        "--number", "Sing", "--verb-form", "Fin",
    )
    assert code == 0 and out.strip() == "несяше"
    code, out, err = run(
        capsys, "generate", "нести", "--mood", "Imp", "--person", "2",
        "--number", "Sing", "--verb-form", "Fin",
    )
    assert code == 0 and out.strip() == "неси"

def test_generate_verb_lpart_and_participle(capsys):
    code, out, err = run(
        capsys, "generate", "нести", "--tense", "Past", "--voice", "Act",
        "--verb-form", "Part", "--number", "Sing", "--gender", "Masc",
    )
    assert code == 0 and out.strip() == "неслъ"
    code, out, err = run(
        capsys, "generate", "ходити", "--tense", "Pres", "--voice", "Pass",
        "--verb-form", "Part",
    )
    assert code == 0 and out.strip() == "ходимъ"

def test_generate_verb_json(capsys):
    code, out, err = run(
        capsys, "generate", "ходити", "--tense", "Pres", "--person", "1",
        "--number", "Sing", "--verb-form", "Fin", "--json",
    )
    assert code == 0
    payload = json.loads(out)
    assert payload["form"] == "хожу"
    assert payload["lemma"] == "ходити"
    assert payload["features"] == {
        "Number": "Sing", "Person": "1", "Tense": "Pres", "VerbForm": "Fin",
    }

def test_generate_verb_unknown_lemma(capsys):
    code, out, err = run(
        capsys, "generate", "нѣтъ", "--tense", "Pres", "--person", "1",
        "--number", "Sing", "--verb-form", "Fin",
    )
    assert code == 2 and "unknown lemma" in err

def test_phrase(capsys):
    code, out, err = run(
        capsys, "phrase", "нести", "--tense", "Perf", "--person", "1",
        "--number", "Sing", "--gender", "Masc",
    )
    assert code == 0 and err == "" and out.strip() == "неслъ есмь"
    code, out, err = run(
        capsys, "phrase", "молитися", "--tense", "Perf", "--person", "1",
        "--number", "Sing", "--gender", "Masc",
    )
    assert code == 0 and out.strip() == "молилъся есмь"
    code, out, err = run(
        capsys, "phrase", "нести", "--tense", "Plup", "--person", "3",
        "--number", "Plur", "--gender", "Fem",
    )
    assert code == 0 and out.strip() == "неслы бѣаша"

def test_phrase_json_and_errors(capsys):
    code, out, err = run(
        capsys, "phrase", "нести", "--tense", "Perf", "--person", "3",
        "--number", "Dual", "--gender", "Masc", "--json",
    )
    assert code == 0
    assert json.loads(out) == {
        "lemma": "нести",
        "tense": "Perf",
        "person": "3",
        "number": "Dual",
        "gender": "Masc",
        "form": "несла еста",
    }
    code, out, err = run(
        capsys, "phrase", "быти", "--tense", "Pres", "--person", "1",
        "--number", "Sing", "--gender", "Masc",
    )
    assert code == 2 and "Perf or Plup" in err
    code, out, err = run(
        capsys, "phrase", "нѣтъ", "--tense", "Perf", "--person", "1",
        "--number", "Sing", "--gender", "Masc",
    )
    assert code == 2 and "unknown lemma" in err

def test_paradigm_verb(capsys):
    code, out, err = run(capsys, "paradigm", "нести", "--number", "Sing")
    assert code == 0
    lines = out.strip().splitlines()
    assert lines[0] == "нести  VERB  verb-1  [WIKT-ORV]"
    assert "  Number=Sing|Person=1|Tense=Pres|Mood=Ind|VerbForm=Fin  несу" in lines
    assert "  Number=Sing|Person=2|Tense=Pres|Mood=Ind|VerbForm=Fin  несеши" in lines
    assert "  Number=Sing|Person=3|Tense=Impf|Mood=Ind|VerbForm=Fin  несяше" in lines
    assert "  Number=Sing|Gender=Masc|Tense=Past|Voice=Act|VerbForm=Part  неслъ" in lines

def test_paradigm_irregular_verb(capsys):
    code, out, err = run(capsys, "paradigm", "быти", "--number", "Sing")
    assert code == 0
    lines = out.strip().splitlines()
    assert lines[0] == "быти  VERB  irr  [WIKT-ORV]"
    assert "  Number=Sing|Person=1|Tense=Pres|Mood=Ind|VerbForm=Fin  есмь" in lines
    assert "  Number=Sing|Person=1|Tense=Aor|Mood=Ind|VerbForm=Fin  быхъ" in lines
    assert "  Number=Sing|Person=1|Tense=Aor|Mood=Ind|VerbForm=Fin  бѣхъ  [secondary]" in lines
    assert "  Number=Sing|Person=1|Tense=Impf|Mood=Ind|VerbForm=Fin  бѣахъ" in lines
    assert "  Number=Sing|Person=1|Tense=Impf|Mood=Ind|VerbForm=Fin  бяхъ  [secondary]" in lines
    assert "  Number=Sing|Gender=Masc|Tense=Past|Voice=Act|VerbForm=Part  былъ" in lines

def test_analyze_verb(capsys):
    code, out, err = run(capsys, "analyze", "хожаше")
    assert code == 0
    assert "ходити" in out and "VERB" in out and "Tense=Impf" in out
    assert "rule iv_impf" in out
    lines = [l for l in out.splitlines() if "ходити" in l]
    assert len(lines) == 2  # 2sg and 3sg imperfect are homonymous
    code, out, err = run(capsys, "analyze", "несоша", "--json")
    assert code == 0
    payload = json.loads(out)
    assert payload[0]["word"] == "несоша"
    a = payload[0]["analyses"][0]
    assert a["lemma"] == "нести" and a["pos"] == "VERB" and a["paradigm"] == "verb-1"
    assert a["features"]["Tense"] == "Aor" and a["features"]["Person"] == "3"
