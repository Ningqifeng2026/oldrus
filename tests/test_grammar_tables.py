"""Structural validation tests for the grammar tables and the lexicon loader."""
import re
import shutil
from pathlib import Path

import pytest

from oldrus import (
    Aspect,
    Case,
    Definite,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    TableError,
    Tense,
    VerbForm,
    Voice,
    load_lexicon,
)
from oldrus.lexicon import (
    ALTERNATION_COLUMNS,
    LEMMA_COLUMNS,
    PARADIGM_COLUMNS,
    PRONOUN_COLUMNS,
    SOURCE_KEYS,
    VERB_COLUMNS,
    VERB_FORM_COLUMNS,
    VERB_PARADIGM_COLUMNS,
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
EXPECTED_VERB_PARADIGMS = {"lpart", "verb-1", "verb-2", "verb-3t", "verb-3n", "verb-4"}
EXPECTED_ALTERNATIONS = {
    "velar1", "velar2", "jo_other", "jo_voc", "ja_hush",
    "velar1_v", "ja_velar", "jot", "iv_1", "iv_3", "iv_impf", "iv_ppp",
    "yat_impf", "nu_ppp",
}


@pytest.fixture(scope="module")
def lex():
    return load_lexicon(GRAMMAR)


def test_lexicon_covers_m2_scope(lex):
    stats = lex.stats()
    assert stats["lemmas"] >= 350
    assert stats["by_pos"]["NOUN"] >= 200
    assert stats["by_pos"]["ADJ"] >= 20
    assert stats["by_pos"]["PRON"] == 11
    assert stats["by_pos"]["NUM"] == 4
    assert stats["by_pos"]["VERB"] >= 100
    assert set(lex.paradigms) == EXPECTED_PARADIGMS
    assert stats["paradigms"] == 16
    assert set(lex.verb_paradigms) == EXPECTED_VERB_PARADIGMS
    assert stats["verb_paradigms"] == 6
    assert stats["alternations"] == 14
    assert stats["verb_form_rows"] > 150
    assert stats["forms"] > 13000
    # dictionary forms and glosses are present and canonical
    for lemma, entry in lex.entries.items():
        assert is_canonical(lemma)
        assert entry.gloss_en and entry.gloss_zh
        if entry.pos == "NOUN":
            assert entry.gender in (Gender.MASC, Gender.FEM, Gender.NEUT)
        else:
            assert entry.gender is None
        if entry.pos == "VERB":
            assert entry.aspect in ("Imp", "Perf")
        else:
            assert entry.aspect == ""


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
    for rows in lex.verb_paradigms.values():
        used.update(r.source for r in rows)
    for rows in lex.verb_forms.values():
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
    assert set(lex.alternations) == EXPECTED_ALTERNATIONS
    assert len(OPERATORS) >= len(EXPECTED_ALTERNATIONS)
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


def test_verb_paradigm_tables_are_complete(lex):
    for name, rows in lex.verb_paradigms.items():
        assert rows, name
        slots = {}
        for row in rows:
            assert row.stem in ("past", "pres", "lpart")
            assert row.rule == "" or row.rule in lex.alternations
            assert row.source
            if row.ending:
                assert is_canonical(row.ending), row.ending
            assert row.features.verb_form is not None
            slots.setdefault(row.slot, []).append(row)
        for slot, group in slots.items():
            assert sum(r.primary for r in group) == 1, (name, slot)
    lpart = lex.verb_paradigms["lpart"]
    assert len(lpart) == 9
    assert all(r.stem == "lpart" for r in lpart)
    assert all(r.features.verb_form is VerbForm.PART for r in lpart)
    assert all(r.features.number is not None and r.features.gender is not None for r in lpart)
    for name in ("verb-1", "verb-2", "verb-3t", "verb-3n", "verb-4"):
        rows = lex.verb_paradigms[name]
        assert {r.features.verb_form for r in rows} >= {VerbForm.FIN, VerbForm.PART}
        assert {Tense.PRES, Tense.AOR, Tense.IMPF} <= {
            r.features.tense for r in rows if r.features.verb_form is VerbForm.FIN
        }, name
        assert {r.features.mood for r in rows if r.features.person is not None} >= {
            Mood.IND, Mood.IMP,
        }
        assert {r.features.voice for r in rows if r.features.verb_form is VerbForm.PART} == {
            Voice.ACT, Voice.PASS,
        }
        numbers = {r.features.number for r in rows if r.features.verb_form is VerbForm.FIN}
        assert numbers == {Number.SING, Number.DUAL, Number.PLUR}, name


def test_verb_entries_and_stems(lex):
    verbs = {l: e for l, e in lex.entries.items() if e.pos == "VERB"}
    assert len(verbs) >= 100
    assert {"нести", "знати", "ходити", "быти", "ити", "речи", "хотѣти", "поити"} <= set(verbs)
    for lemma, entry in verbs.items():
        stems = lex.verb_stems[lemma]
        assert entry.pos == "VERB"
        if entry.paradigm == "irr":
            assert lemma in lex.verb_forms and lex.verb_forms[lemma]
            assert stems.past == "" and stems.pres == ""
            assert stems.lpart
        else:
            assert entry.paradigm in {"verb-1", "verb-2", "verb-3t", "verb-3n", "verb-4"}
            assert lemma not in lex.verb_forms
            assert stems.past and stems.pres and stems.lpart
    assert verbs["нести"].aspect == "Imp"
    assert verbs["принести"].aspect == "Perf"
    assert verbs["писати"].aspect == "Imp"
    assert verbs["написати"].aspect == "Perf"
    assert verbs["быти"].paradigm == "irr"
    reflexives = {l for l in verbs if l.endswith("ся")}
    assert {"съставитися", "учитися", "молитися"} <= reflexives


def test_explicit_verb_forms_belong_to_irregular_verbs(lex):
    for lemma, rows in lex.verb_forms.items():
        entry = lex.entries[lemma]
        assert entry.pos == "VERB" and entry.paradigm == "irr"
        by_slot = {}
        for row in rows:
            assert row.lemma == lemma
            assert Morph.from_slot(row.slot).to_slot() == row.slot
            assert is_canonical(row.form)
            assert row.source == "WIKT-ORV"
            if row.features.verb_form is VerbForm.PART:
                # l-participles are generated from stem_lpart, never listed here
                assert row.features.gender is None
            by_slot.setdefault(row.slot, []).append(row)
        for slot, group in by_slot.items():
            assert sum(r.primary for r in group) == 1, (lemma, slot)
    for lemma in ("быти", "ити", "поити", "речи", "хотѣти"):
        assert lemma in lex.verb_forms
        slots = {r.slot for r in lex.verb_forms[lemma]}
        assert "Number=Sing|Person=1|Tense=Pres|Mood=Ind|VerbForm=Fin" in slots
        assert any("Tense=Aor" in s for s in slots)
        assert any("Tense=Impf" in s for s in slots)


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


# --- verb table corruption
def test_rejects_unknown_source_in_verbs(broken):
    _rewrite(broken / "verbs.tsv", lambda ls: _replace_field(ls, "нести", 9, "BOGUS-2099"))
    with pytest.raises(TableError, match="unknown source key"):
        Lexicon.load(broken)


def test_rejects_bad_verb_aspect(broken):
    _rewrite(broken / "verbs.tsv", lambda ls: _replace_field(ls, "нести", 3, "Prog"))
    with pytest.raises(TableError, match="aspect"):
        Lexicon.load(broken)


def test_rejects_unknown_verb_paradigm(broken):
    _rewrite(broken / "verbs.tsv", lambda ls: _replace_field(ls, "нести", 2, "verb-9"))
    with pytest.raises(TableError, match="unknown verb paradigm"):
        Lexicon.load(broken)


def test_rejects_regular_verb_without_past_stem(broken):
    _rewrite(broken / "verbs.tsv", lambda ls: _replace_field(ls, "нести", 4, ""))
    with pytest.raises(TableError, match="needs stem_past"):
        Lexicon.load(broken)


def test_rejects_irregular_verb_with_stem_past(broken):
    _rewrite(broken / "verbs.tsv", lambda ls: _replace_field(ls, "быти", 4, "бы"))
    with pytest.raises(TableError, match="irregular verb"):
        Lexicon.load(broken)


def test_rejects_irregular_verb_without_explicit_forms(broken):
    _rewrite(
        broken / "verb_forms.tsv",
        lambda ls: [l for l in ls if not l.startswith("быти\t")],
    )
    with pytest.raises(TableError, match="has no rows in verb_forms.tsv"):
        Lexicon.load(broken)


def test_rejects_regular_verb_with_explicit_forms(broken):
    def edit(lines):
        return lines + [
            "нести\tMood=Ind|Person=1|Number=Sing|Tense=Pres|VerbForm=Fin\tнесу\t1\tWIKT-ORV"
        ]
    _rewrite(broken / "verb_forms.tsv", edit)
    with pytest.raises(TableError, match="must not have rows here"):
        Lexicon.load(broken)


def test_rejects_lpart_stem_outside_lpart_table(broken):
    def edit(lines):
        out = []
        for line in lines:
            parts = line.split("\t")
            if parts[0] == "Tense=Pres|Voice=Act|VerbForm=Part":
                parts[1] = "lpart"
                line = "\t".join(parts)
            out.append(line)
        return out
    _rewrite(broken / "verb_paradigms" / "verb-1.tsv", edit)
    with pytest.raises(TableError, match="lpart"):
        Lexicon.load(broken)


def test_rejects_missing_lpart_table(broken):
    (broken / "verb_paradigms" / "lpart.tsv").unlink()
    with pytest.raises(TableError, match="lpart"):
        Lexicon.load(broken)


def test_rejects_lpart_table_without_gender(broken):
    def edit(lines):
        return [l.replace("Number=Sing|Gender=Masc|Tense=Past|Voice=Act|VerbForm=Part",
                          "Number=Sing|Tense=Past|Voice=Act|VerbForm=Part", 1) for l in lines]
    _rewrite(broken / "verb_paradigms" / "lpart.tsv", edit)
    with pytest.raises(TableError, match="lpart"):
        Lexicon.load(broken)


def test_rejects_verb_paradigm_two_primaries(broken):
    def edit(lines):
        # the 2sg imperative slot already has a primary row
        extra = "Number=Sing|Person=2|Mood=Imp|VerbForm=Fin\tpres\tи\t\t1\tIVANOV-1990"
        return lines + [extra]
    _rewrite(broken / "verb_paradigms" / "verb-1.tsv", edit)
    with pytest.raises(TableError, match="need exactly 1"):
        Lexicon.load(broken)


def test_rejects_verb_paradigm_unknown_rule(broken):
    _rewrite(
        broken / "verb_paradigms" / "verb-1.tsv",
        lambda ls: _replace_field(ls, "Number=Sing|Person=2|Tense=Pres|Mood=Ind|VerbForm=Fin", 3, "no_such_rule"),
    )
    with pytest.raises(TableError, match="unknown alternation rule"):
        Lexicon.load(broken)


def test_rejects_verb_form_for_unknown_lemma(broken):
    def edit(lines):
        return lines + [
            "нѣстъ\tMood=Ind|Person=3|Number=Sing|Tense=Pres|VerbForm=Fin\tнѣстъ\t1\tWIKT-ORV"
        ]
    _rewrite(broken / "verb_forms.tsv", edit)
    with pytest.raises(TableError, match="is not a verb in verbs.tsv"):
        Lexicon.load(broken)


def test_rejects_verb_form_without_verb_form_feature(broken):
    def edit(lines):
        return [
            l.replace("Mood=Ind|VerbForm=Fin\tесмь", "Mood=Ind\tесмь", 1)
            if l.startswith("быти\t") and "\tесмь\t" in l
            else l
            for l in lines
        ]
    _rewrite(broken / "verb_forms.tsv", edit)
    with pytest.raises(TableError, match="VerbForm"):
        Lexicon.load(broken)
