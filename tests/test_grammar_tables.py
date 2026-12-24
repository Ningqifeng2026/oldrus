"""Structural validation tests for the grammar tables and the lexicon loader."""
import re
import shutil
from pathlib import Path

import pytest

from oldrus import Case, Definite, Gender, Morph, Number, TableError, load_lexicon
from oldrus.lexicon import (
    ALTERNATION_COLUMNS,
    LEMMA_COLUMNS,
    PARADIGM_COLUMNS,
    PRONOUN_COLUMNS,
    SOURCE_KEYS,
    Lexicon,
)
from oldrus.orthography import is_canonical
from oldrus.phonology import OPERATORS

ROOT = Path(__file__).resolve().parents[1]
GRAMMAR = ROOT / "grammar"
REFERENCES = ROOT / "docs" / "references.md"

EXPECTED_PARADIGMS = {
    "o-m", "o-n", "jo-m", "jo-n", "a-f", "ja-f", "i-f", "i-m", "u-m",
    "n-n", "r-f", "t-n", "v-f", "s-n", "adj-hard", "adj-soft",
}


@pytest.fixture(scope="module")
def lex():
    return load_lexicon(GRAMMAR)


def test_lexicon_covers_m1_scope(lex):
    stats = lex.stats()
    assert stats["lemmas"] >= 200
    assert stats["by_pos"]["NOUN"] >= 195
    assert stats["by_pos"]["ADJ"] >= 20
    assert stats["by_pos"]["PRON"] == 11
    assert stats["by_pos"]["NUM"] == 4
    assert set(lex.paradigms) == EXPECTED_PARADIGMS
    assert stats["paradigms"] == 16
    assert stats["alternations"] == 5
    assert stats["forms"] > 5000
    # dictionary forms and glosses are present and canonical
    for lemma, entry in lex.entries.items():
        assert is_canonical(lemma)
        assert entry.gloss_en and entry.gloss_zh
        if entry.pos == "NOUN":
            assert entry.gender in (Gender.MASC, Gender.FEM, Gender.NEUT)
        else:
            assert entry.gender is None


def test_every_source_key_is_documented(lex):
    documented = set(re.findall(r"\*\*\[([A-Z0-9-]+)\]\*\*", REFERENCES.read_text(encoding="utf-8")))
    assert SOURCE_KEYS <= documented, sorted(SOURCE_KEYS - documented)
    used = set()
    for entry in lex.entries.values():
        used.add(entry.source)
    for rows in lex.paradigms.values():
        used.update(r.source for r in rows)
    for rows in lex.pronoun_rows.values():
        used.update(r.source for r in rows)
    used.update(a.source for a in lex.alternations.values())
    assert used <= documented, sorted(used - documented)
    assert used == {"WIKT-ORV", "IVANOV-1990"}


def test_paradigm_rows_are_complete_and_consistent(lex):
    for paradigm, rows in lex.paradigms.items():
        assert rows, paradigm
        keysets = {frozenset(r.features.to_ud()) for r in rows}
        assert len(keysets) == 1, paradigm
        keys = next(iter(keysets))
        if paradigm.startswith("adj-"):
            assert keys == {"Case", "Number", "Gender", "Definite"}
            assert len(rows) == 6 * 3 * 3 * 2  # 6 cases, 3 numbers, 3 genders, Ind/Def
        else:
            assert keys == {"Case", "Number"}
            assert len(rows) >= 21
        slots = {}
        for row in rows:
            assert Morph.from_slot(row.slot).to_slot() == row.slot
            slots.setdefault(row.slot, []).append(row)
        for slot, group in slots.items():
            assert sum(r.primary for r in group) == 1, (paradigm, slot)
        assert any(
            r.features.case is Case.NOM and r.features.number is Number.SING and r.primary
            for r in rows
        ), paradigm
        # every rule id is declared in alternations.tsv and implemented
        for row in rows:
            assert row.rule == "" or row.rule in lex.alternations


def test_alternations_are_implemented(lex):
    assert set(lex.alternations) == {"velar1", "velar2", "jo_other", "jo_voc", "ja_hush"}
    for rule in lex.alternations.values():
        assert rule.operator in OPERATORS
        assert rule.pattern and rule.description
        assert rule.source


def test_pronoun_rows_match_entries(lex):
    assert len(lex.pronoun_rows) == 14
    for lemma, rows in lex.pronoun_rows.items():
        entry = lex.entries[lemma]
        assert entry.paradigm == "pron"
        assert entry.pos in ("PRON", "NUM")
        by_slot = {}
        for row in rows:
            assert row.pos == entry.pos
            assert is_canonical(row.form)
            assert Morph.from_slot(row.slot).to_slot() == row.slot
            by_slot.setdefault(row.slot, []).append(row)
        for slot, group in by_slot.items():
            assert sum(r.primary for r in group) == 1, (lemma, slot)
    # numerals 1-4 are covered: единъ (adjectival), дъва, трие, четыре, оба
    assert lex.entries["единъ"].pos == "NUM"
    assert lex.entries["единъ"].paradigm == "adj-hard"
    for lemma in ("дъва", "трие", "четыре", "оба"):
        assert lex.entries[lemma].paradigm == "pron"


def test_known_dictionary_morphologies(lex):
    # spot checks of lemma -> paradigm assignments used by the docs/examples
    assert lex.entries["вълкъ"].paradigm == "o-m"
    assert lex.entries["жена"].paradigm == "a-f"
    assert lex.entries["конь"].paradigm == "jo-m"
    assert lex.entries["слово"].paradigm == "s-n"
    assert lex.entries["кость"].paradigm == "i-f"
    assert lex.entries["гость"].paradigm == "i-m"
    assert lex.entries["домъ"].paradigm == "u-m"
    assert lex.entries["мати"].paradigm == "r-f"
    assert lex.entries["добръ"].paradigm == "adj-hard"


def test_tsv_headers_documented():
    assert len(LEMMA_COLUMNS) == 9 and len(PARADIGM_COLUMNS) == 5
    assert len(PRONOUN_COLUMNS) == 6 and len(ALTERNATION_COLUMNS) == 5
    assert (GRAMMAR / "lemmas.tsv").read_text(encoding="utf-8").splitlines()[0].split("\t") == list(LEMMA_COLUMNS)


# --------------------------------------------------------------------- corruption
@pytest.fixture()
def broken(tmp_path):
    dst = tmp_path / "grammar"
    shutil.copytree(GRAMMAR, dst)
    return dst


def _rewrite(path: Path, edit):
    lines = path.read_text(encoding="utf-8").splitlines()
    new_lines = edit(lines)
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8", newline="\n")


def _replace_field(lines, row_startswith, column_index, new_value):
    out = []
    hit = 0
    for line in lines:
        parts = line.split("\t")
        if line.startswith(row_startswith + "\t") and len(parts) > column_index:
            parts[column_index] = new_value
            hit += 1
            line = "\t".join(parts)
        out.append(line)
    assert hit >= 1
    return out


def test_rejects_unknown_source(broken):
    _rewrite(broken / "lemmas.tsv", lambda ls: _replace_field(ls, "вълкъ", 7, "BOGUS-2099"))
    with pytest.raises(TableError, match="unknown source key"):
        Lexicon.load(broken)


def test_rejects_empty_source_in_paradigm(broken):
    _rewrite(broken / "paradigms" / "o-m.tsv", lambda ls: _replace_field(ls, "Case=Nom|Number=Sing", 4, ""))
    with pytest.raises(TableError, match="empty source key"):
        Lexicon.load(broken)


def test_rejects_slot_without_primary(broken):
    _rewrite(broken / "paradigms" / "o-m.tsv", lambda ls: _replace_field(ls, "Case=Nom|Number=Sing", 3, "0"))
    with pytest.raises(TableError, match="need exactly 1"):
        Lexicon.load(broken)


def test_rejects_two_primaries_in_one_slot(broken):
    # a-f has Gen.Sg and Nom/Acc.Pl sharing the ending ы? make the Voc.Sg row
    # duplicate the Nom.Sg slot and mark it primary too
    def edit(lines):
        header, body = lines[0], lines[1:]
        for i, line in enumerate(body):
            if line.startswith("Case=Voc|Number=Sing\t"):
                parts = line.split("\t")
                parts[0] = "Case=Nom|Number=Sing"
                parts[3] = "1"
                body[i] = "\t".join(parts)
                break
        else:
            raise AssertionError("no Voc.Sg row")
        return [header] + body
    _rewrite(broken / "paradigms" / "o-m.tsv", edit)
    with pytest.raises(TableError, match="need exactly 1"):
        Lexicon.load(broken)


def test_rejects_unknown_rule(broken):
    _rewrite(broken / "paradigms" / "o-m.tsv", lambda ls: _replace_field(ls, "Case=Loc|Number=Sing", 2, "velar9"))
    with pytest.raises(TableError, match="unknown alternation rule"):
        Lexicon.load(broken)


def test_rejects_unknown_operator(broken):
    _rewrite(broken / "alternations.tsv", lambda ls: _replace_field(ls, "velar2", 1, "no_such_operator"))
    with pytest.raises(TableError, match="unknown operator"):
        Lexicon.load(broken)


def test_rejects_rule_not_in_dictionary(broken):
    _rewrite(broken / "alternations.tsv", lambda ls: [l for l in ls if not l.startswith("ja_hush\t")])
    with pytest.raises(TableError, match="unknown alternation rule"):
        Lexicon.load(broken)


def test_rejects_duplicate_lemma(broken):
    def edit(lines):
        header, body = lines[0], lines[1:]
        v = next(l for l in body if l.startswith("вълкъ\t"))
        return [header, v] + body
    _rewrite(broken / "lemmas.tsv", edit)
    with pytest.raises(TableError, match="duplicate lemma"):
        Lexicon.load(broken)


def test_rejects_lemma_that_disagrees_with_paradigm(broken):
    _rewrite(broken / "lemmas.tsv", lambda ls: _replace_field(ls, "вълкъ", 0, "вълкь"))
    with pytest.raises(TableError, match="does not agree"):
        Lexicon.load(broken)


def test_rejects_non_canonical_lemma(broken):
    _rewrite(broken / "lemmas.tsv", lambda ls: _replace_field(ls, "вълкъ", 0, "Вълкъ"))
    with pytest.raises(TableError, match="canonical alphabet"):
        Lexicon.load(broken)


def test_rejects_missing_gloss(broken):
    _rewrite(broken / "lemmas.tsv", lambda ls: _replace_field(ls, "вълкъ", 6, ""))
    with pytest.raises(TableError, match="gloss"):
        Lexicon.load(broken)


def test_rejects_noun_without_gender(broken):
    _rewrite(broken / "lemmas.tsv", lambda ls: _replace_field(ls, "вълкъ", 3, ""))
    with pytest.raises(TableError, match="needs a gender"):
        Lexicon.load(broken)


def test_rejects_pronoun_row_for_unknown_lemma(broken):
    def edit(lines):
        extra = "нѣкъто\tPRON\tCase=Nom|Number=Sing\tнѣкъто\t1\tWIKT-ORV"
        return lines + [extra]
    _rewrite(broken / "pronouns.tsv", edit)
    with pytest.raises(TableError, match="not listed in lemmas.tsv"):
        Lexicon.load(broken)


def test_rejects_empty_alternation_operator(broken):
    _rewrite(broken / "alternations.tsv", lambda ls: _replace_field(ls, "velar1", 1, ""))
    with pytest.raises(TableError, match="unknown operator"):
        Lexicon.load(broken)
