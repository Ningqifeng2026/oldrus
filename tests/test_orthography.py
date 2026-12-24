"""Tests for orthographic normalisation folds, stress helpers, alphabet."""
from oldrus import normalize, stress_index, strip_stress
from oldrus.orthography import is_canonical


def test_normalize_lowercases_and_trims():
    out = normalize("  Вълкъ \n")
    assert out.form == "вълкъ"
    assert "lowercased" in out.folds
    assert "whitespace trimmed" in out.folds


def test_normalize_digraph_and_variant_letters():
    assert normalize("вълкоу").form == "вълку"
    assert "оу -> у (digraph spelling of у)" in normalize("вълкоу").folds
    assert normalize("ꙗ").form == "я"
    assert normalize("землꙗ").form == "земля"
    assert normalize("ѧзыкъ").form == "языкъ"
    assert normalize("ѩ").form == "я"
    assert normalize("ѭ").form == "ю"
    assert normalize("рѫка").form == "рука"
    assert normalize("бꙑти").form == "быти"
    assert normalize("і").form == "и"
    assert normalize("ї").form == "и"
    assert normalize("ѥ").form == "е"


def test_normalize_is_idempotent_on_canonical_forms():
    for word in ("вълкъ", "вълцѣ", "добрыи", "свѣча", "сьрдьце", "четыре"):
        n = normalize(word)
        assert n.form == word
        assert not n.changed
        assert n.folds == ()


def test_stress_is_stripped_and_reported():
    out = normalize("жена\u0301")
    assert out.form == "жена"
    assert "stress mark removed" in out.folds
    assert strip_stress("жена\u0301") == "жена"


def test_stress_index():
    assert stress_index("жена\u0301") == 4
    assert stress_index("вълцѣ\u0301") == 5
    assert stress_index("во\u0301да") == 2
    assert stress_index("жена") is None
    assert stress_index("") is None


def test_is_canonical():
    assert is_canonical("вълкъ")
    assert is_canonical("дѣло")
    assert is_canonical("свѣча")
    assert is_canonical("сълньце")
    assert not is_canonical("Вълкъ")  # capitals
    assert not is_canonical("вълкъ\u0301")  # stress mark
    assert not is_canonical("volkŭ")  # Latin
    assert not is_canonical("")
    assert not is_canonical("волкъ ")  # space
