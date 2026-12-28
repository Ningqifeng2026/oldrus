"""M4: Havlík's law (late phonological layer) and the Lean 4 golden vectors.

The Lean model lives in ``lean/OldRus/Havlik.lean``; its evaluation on the
curated word list in ``lean/HavlikVectors.lean`` and on every distinct
surface form of the lexicon (``lean/lexicon_words.txt``) is committed as
``lean/havlik_vectors.json`` (format ``oldrus-havlik-vectors/2``).  These
tests check that the Python implementation ``oldrus.phonology.yer_fall``
agrees with that file on every vector, that the word list is in sync with
the lexicon, and that the layer is wired into generation and the CLI.
"""
import json
from pathlib import Path

import pytest

from oldrus import (
    Case,
    LAYERS,
    Morph,
    Number,
    apply_layer,
    generate,
    generate_all,
    yer_fall,
)
from oldrus.cli import main
from oldrus.lexicon import load_lexicon
from oldrus.phonology import FULL_VOWELS, STRONG_YER, YERS

ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = ROOT / "lean"
VECTORS_FILE = LEAN_DIR / "havlik_vectors.json"
WORDS_FILE = LEAN_DIR / "lexicon_words.txt"
VECTORS_FORMAT = "oldrus-havlik-vectors/2"
EXHAUSTIVE_FILE = LEAN_DIR / "havlik_exhaustive.json"
EXHAUSTIVE_FORMAT = "oldrus-havlik-exhaustive/1"
EXHAUSTIVE_ALPHABET = "аоъьк"
EXHAUSTIVE_MAX_LEN = 5


def lexicon_forms():
    """Distinct surface forms of all generated forms of the lexicon."""
    lex = load_lexicon()
    return sorted({f.form for entry in lex.entries.values() for f in lex.all_forms(entry.lemma)})


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    out, err = capsys.readouterr()
    return code, out, err


def load_vectors():
    payload = json.loads(VECTORS_FILE.read_text(encoding="utf-8"))
    return payload


def load_exhaustive():
    return json.loads(EXHAUSTIVE_FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# The rule itself
# ---------------------------------------------------------------------------


def test_yer_fall_core_examples():
    assert yer_fall("вълкъ") == "волк"
    assert yer_fall("дьнь") == "ден"
    assert yer_fall("отьць") == "отец"
    assert yer_fall("сънъ") == "сон"
    assert yer_fall("съна") == "сна"
    assert yer_fall("пьсати") == "псати"
    assert yer_fall("крьстъ") == "крест"
    assert yer_fall("крьста") == "крста"
    assert yer_fall("любъвь") == "любов"
    assert yer_fall("кръвь") == "кров"
    assert yer_fall("сълньце") == "солнце"
    assert yer_fall("вьсь") == "вес"
    assert yer_fall("вьси") == "вси"
    assert yer_fall("пьрвъ") == "перв"
    assert yer_fall("пьрва") == "прва"
    assert yer_fall("мьнѣ") == "мнѣ"
    assert yer_fall("къде") == "кде"
    assert yer_fall("въчера") == "вчера"
    assert yer_fall("дьва") == "два"
    assert yer_fall("чьто") == "что"
    assert yer_fall("мъного") == "много"
    assert yer_fall("тьмьница") == "темница"
    assert yer_fall("съзьдати") == "создати"
    assert yer_fall("възьмѫ") == "возмѫ"
    assert yer_fall("пѣсъкъ") == "пѣсок"
    assert yer_fall("пѣсъка") == "пѣска"
    assert yer_fall("дѣвька") == "дѣвка"
    assert yer_fall("чьсть") == "чест"
    assert yer_fall("чьсти") == "чсти"


def test_yer_fall_keeps_words_without_yers():
    for word in ("стол", "стола", "раба", "землꙗ", "жена", "дѣло", "свѣча", "несу"):
        assert yer_fall(word) == word


def test_yer_fall_leaves_no_yer_and_is_idempotent():
    for v in load_vectors()["vectors"]:
        late = yer_fall(v["word"])
        assert "ъ" not in late and "ь" not in late, v
        assert yer_fall(late) == late, v


def test_yer_fall_does_not_merge_yat():
    # the late layer models only the fall of the yers: ѣ stays ѣ
    assert "ѣ" in yer_fall("пѣсъкъ")
    assert "ѣ" in yer_fall("мьнѣ")


def test_apply_layer():
    assert LAYERS == ("early", "late")
    assert apply_layer("вълкъ") == "вълкъ"
    assert apply_layer("вълкъ", "early") == "вълкъ"
    assert apply_layer("вълкъ", "late") == "волк"
    assert apply_layer("столъ", "late") == "стол"
    with pytest.raises(ValueError):
        apply_layer("вълкъ", "middle")


# ---------------------------------------------------------------------------
# Agreement with the Lean 4 model (golden vectors)
# ---------------------------------------------------------------------------


def test_lean_project_files_exist():
    assert (LEAN_DIR / "lean-toolchain").is_file()
    assert (LEAN_DIR / "lakefile.lean").is_file()
    assert (LEAN_DIR / "OldRus" / "Havlik.lean").is_file()
    assert (LEAN_DIR / "OldRus" / "Checks.lean").is_file()
    assert (LEAN_DIR / "HavlikVectors.lean").is_file()
    assert (LEAN_DIR / "HavlikExhaustive.lean").is_file()
    assert WORDS_FILE.is_file()
    assert VECTORS_FILE.is_file()
    assert EXHAUSTIVE_FILE.is_file()


def test_golden_vectors_format():
    payload = load_vectors()
    assert payload["format"] == VECTORS_FORMAT
    vectors = payload["vectors"]
    assert len(vectors) >= 7600
    words = [v["word"] for v in vectors]
    assert len(words) == len(set(words)), "duplicate vector words"
    for v in vectors:
        assert set(v) == {"word", "late"}
        assert v["word"] and v["late"]
        assert v["word"].islower()
        assert v["late"].islower()


def test_python_agrees_with_lean_on_all_vectors():
    vectors = load_vectors()["vectors"]
    mismatches = [
        (v["word"], v["late"], yer_fall(v["word"]))
        for v in vectors
        if yer_fall(v["word"]) != v["late"]
    ]
    assert mismatches == []
    assert len(vectors) >= 7600


def test_lexicon_words_file_is_in_sync_with_lexicon():
    lines = WORDS_FILE.read_text(encoding="utf-8").splitlines()
    assert lines == lexicon_forms()
    assert len(lines) == 7558
    assert lines == sorted(set(lines))


def test_golden_vectors_cover_every_lexicon_form():
    late = {v["word"]: v["late"] for v in load_vectors()["vectors"]}
    missing = [w for w in lexicon_forms() if w not in late]
    assert missing == []
    with_yer = [w for w in lexicon_forms() if "ъ" in w or "ь" in w]
    assert len(with_yer) >= 3000
    for w in with_yer:
        assert "ъ" not in late[w] and "ь" not in late[w]
        assert late[w] == yer_fall(w)


def test_golden_vectors_cover_the_interesting_configurations():
    late = {v["word"]: v["late"] for v in load_vectors()["vectors"]}
    # word-final yer is weak and dropped
    assert late["вълкъ"] == "волк"
    # chain of yers: every other yer vocalises
    assert late["тьмьница"] == "темница"
    assert late["чьрньць"] == "чрнец"
    # yer before a full vowel is weak
    assert late["вълка"] == "влка"
    assert late["съна"] == "сна"
    # ѣ is not touched
    assert late["пѣсъкъ"] == "пѣсок"
    # word without yers is unchanged
    assert late["столъ"] == "стол"
    assert late["землꙗ"] == "землꙗ"


# ---------------------------------------------------------------------------
# Exhaustive vectors (every word of length 1..5 over а о ъ ь к)
# ---------------------------------------------------------------------------


def test_exhaustive_vectors_format():
    payload = load_exhaustive()
    assert payload["format"] == EXHAUSTIVE_FORMAT
    assert payload["alphabet"] == EXHAUSTIVE_ALPHABET
    assert payload["maxLength"] == EXHAUSTIVE_MAX_LEN
    vectors = payload["vectors"]
    assert len(vectors) == 3905
    words = [v["word"] for v in vectors]
    assert len(words) == len(set(words)), "duplicate vector words"
    for v in vectors:
        assert set(v) == {"word", "late"}
        assert v["word"]
        assert set(v["word"]) <= set(EXHAUSTIVE_ALPHABET)
        assert len(v["word"]) <= EXHAUSTIVE_MAX_LEN


def test_exhaustive_vectors_cover_all_words():
    from itertools import product

    vectors = load_exhaustive()["vectors"]
    words = [v["word"] for v in vectors]
    expected = [
        "".join(p)
        for n in range(1, EXHAUSTIVE_MAX_LEN + 1)
        for p in product(EXHAUSTIVE_ALPHABET, repeat=n)
    ]
    assert words == expected


def test_python_agrees_with_lean_on_exhaustive_vectors():
    vectors = load_exhaustive()["vectors"]
    mismatches = [
        (v["word"], v["late"], yer_fall(v["word"]))
        for v in vectors
        if yer_fall(v["word"]) != v["late"]
    ]
    assert mismatches == []
    for v in vectors:
        assert "ъ" not in v["late"] and "ь" not in v["late"], v
        assert yer_fall(v["late"]) == v["late"], v


def test_exhaustive_vectors_agree_with_golden_vectors():
    golden = {v["word"]: v["late"] for v in load_vectors()["vectors"]}
    vectors = load_exhaustive()["vectors"]
    overlap = [v for v in vectors if v["word"] in golden]
    assert overlap, "exhaustive and golden vectors do not overlap at all"
    for v in overlap:
        assert golden[v["word"]] == v["late"], v


def parity_late(word):
    """The parity form of the law, implemented independently of ``yer_fall``.

    A yer vocalises iff an odd number of yers precede the next full vowel
    (or the end of the word); otherwise it is dropped.  This is the
    statement proved in Lean as ``havlik_yer_strong_iff``.
    """
    out = []
    for i, ch in enumerate(word):
        if ch not in YERS:
            out.append(ch)
            continue
        count = 0
        for c in word[i + 1:]:
            if c in FULL_VOWELS:
                break
            if c in YERS:
                count += 1
        if count % 2 == 1:
            out.append(STRONG_YER[ch])
    return "".join(out)


def test_exhaustive_vectors_obey_the_parity_form():
    vectors = load_exhaustive()["vectors"]
    for v in vectors:
        assert parity_late(v["word"]) == v["late"], v


# ---------------------------------------------------------------------------
# The layer in generation and in the CLI
# ---------------------------------------------------------------------------


def test_generate_late_layer():
    assert generate("вълкъ", Morph(case=Case.NOM, number=Number.SING)) == "вълкъ"
    assert generate("вълкъ", Morph(case=Case.NOM, number=Number.SING), layer="late") == "волк"
    assert generate("вълкъ", Morph(case=Case.GEN, number=Number.SING), layer="late") == "влка"
    assert generate("волъ", Morph(case=Case.NOM, number=Number.SING)) == "волъ"
    assert generate("волъ", Morph(case=Case.NOM, number=Number.SING), layer="late") == "вол"
    assert generate("домъ", Morph(case=Case.NOM, number=Number.SING), layer="late") == "дом"
    assert generate("конь", Morph(case=Case.NOM, number=Number.SING), layer="late") == "кон"
    assert generate("заяць", Morph(case=Case.NOM, number=Number.SING), layer="late") == "заяц"
    assert generate("ключь", Morph(case=Case.NOM, number=Number.SING), layer="late") == "ключ"
    assert generate("городъ", Morph(case=Case.NOM, number=Number.SING), layer="late") == "город"
    assert generate(
        "нести", Mood="Ind", Person="1", Number="Sing", Tense="Pres", VerbForm="Fin",
        layer="late",
    ) == "несу"


def test_generate_all_late_layer_matches_early_projection():
    early = generate_all("вълкъ", Morph(case=Case.NOM))
    late = generate_all("вълкъ", Morph(case=Case.NOM), layer="late")
    assert [f.form for f in early] == ["вълка", "вълци", "вълкъ"]
    assert [f.form for f in late] == ["влка", "влци", "волк"]
    assert [f.form for f in late] == [apply_layer(f.form, "late") for f in early]
    assert [f.features.to_slot() for f in late] == [f.features.to_slot() for f in early]
    for f in late:
        assert "ъ" not in f.form and "ь" not in f.form


def test_bad_layer_rejected_in_api():
    with pytest.raises(ValueError):
        generate("вълкъ", Morph(case=Case.NOM, number=Number.SING), layer="middle")
    with pytest.raises(ValueError):
        generate_all("вълкъ", Morph(case=Case.NOM), layer="middle")


def test_cli_generate_late_layer(capsys):
    code, out, err = run(
        capsys, "generate", "вълкъ", "--case", "nom", "--number", "sing", "--layer", "late"
    )
    assert code == 0
    assert out.strip() == "волк"
    code, out, err = run(
        capsys, "generate", "вълкъ", "--case", "nom", "--number", "sing", "--layer", "early"
    )
    assert code == 0
    assert out.strip() == "вълкъ"


def test_cli_paradigm_late_layer(capsys):
    code, out, err = run(capsys, "paradigm", "вълкъ", "--number", "Sing", "--layer", "late")
    assert code == 0
    lines = out.strip().splitlines()
    assert lines[1] == "  Case=Nom|Number=Sing  волк"
    assert "  Case=Gen|Number=Sing  влка" in lines
    assert "  Case=Loc|Number=Sing  влцѣ  rule velar2" in lines
    body = "\n".join(lines[1:])
    assert "ъ" not in body and "ь" not in body

    code, out, err = run(capsys, "paradigm", "вълкъ", "--number", "Sing", "--layer", "late", "--json")
    assert code == 0
    payload = json.loads(out)
    nom = [p for p in payload if p["features"].get("Case") == "Nom"]
    assert [p["form"] for p in nom] == ["волк"]
