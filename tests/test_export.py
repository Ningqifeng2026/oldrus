"""Tests for the JSON / TSV exports (M3, v0.3.0)."""
from __future__ import annotations

import json

import pytest

from oldrus import __version__, load_lexicon
from oldrus.export import (
    EXPORT_FORMAT,
    FORM_COLUMNS,
    LEMMA_COLUMNS,
    export_json,
    export_tsv_forms,
    export_tsv_lemmas,
    write_export,
)


@pytest.fixture(scope="module")
def lex():
    return load_lexicon()


def test_export_json_shape(lex):
    payload = export_json(lex)
    assert payload["format"] == EXPORT_FORMAT
    assert payload["version"] == __version__
    assert payload["stats"]["entries"] == len(lex.entries)
    assert payload["stats"]["pos"] == {
        "ADJ": 21, "NOUN": 206, "NUM": 4, "PRON": 11, "VERB": 129,
    }
    assert len(payload["entries"]) == len(lex.entries)
    # entries are sorted by lemma and carry forms with slots
    lemmas = [entry["lemma"] for entry in payload["entries"]]
    assert lemmas == sorted(lemmas)
    volk = next(entry for entry in payload["entries"] if entry["lemma"] == "вълкъ")
    assert volk["pos"] == "NOUN" and volk["paradigm"] == "o-m"
    assert {"form": "вълкъ", "slot": "Case=Nom|Number=Sing", "features": {"Case": "Nom", "Number": "Sing"},
            "primary": True, "rule": ""} in volk["forms"]
    assert payload["stats"]["forms"] == sum(len(lex.all_forms(l)) for l in lex.entries)


def test_export_json_filters(lex):
    verbs = export_json(lex, pos=["verb"])
    assert verbs["stats"]["entries"] == 129
    assert all(entry["pos"] == "VERB" for entry in verbs["entries"])

    one = export_json(lex, lemmas=["вълкъ"], include_forms=False)
    assert one["stats"]["entries"] == 1
    assert one["stats"]["forms"] is None
    assert "forms" not in one["entries"][0]

    empty = export_json(lex, pos=["VERB"], lemmas=["вълкъ"])
    assert empty["stats"]["entries"] == 0 and empty["entries"] == []


def test_export_tsv_forms(lex):
    text = export_tsv_forms(lex)
    lines = text.splitlines()
    assert lines[0] == "\t".join(FORM_COLUMNS)
    total = sum(len(lex.all_forms(lemma)) for lemma in lex.entries)
    assert len(lines) - 1 == total
    rows = [line.split("\t") for line in lines[1:]]
    assert all(len(row) == len(FORM_COLUMNS) for row in rows)
    volk = [row for row in rows if row[0] == "вълкъ"]
    assert ["вълкъ", "NOUN", "o-m", "вълкъ", "Case=Nom|Number=Sing", "1"] == volk[0][:6]


def test_export_tsv_lemmas(lex):
    text = export_tsv_lemmas(lex)
    lines = text.splitlines()
    assert lines[0] == "\t".join(LEMMA_COLUMNS)
    assert len(lines) - 1 == len(lex.entries)
    rows = [line.split("\t") for line in lines[1:]]
    volk = next(row for row in rows if row[0] == "вълкъ")
    assert volk[:4] == ["вълкъ", "NOUN", "o-m", "Masc"]


def test_export_tsv_filters(lex):
    text = export_tsv_forms(lex, lemmas=["вълкъ"])
    rows = text.splitlines()[1:]
    assert len(rows) == len(lex.all_forms("вълкъ"))
    assert all(row.startswith("вълкъ\t") for row in rows)

    lemmas = export_tsv_lemmas(lex, pos=["NUM"])
    assert len(lemmas.splitlines()) - 1 == 4


def test_write_export_dispatch(lex):
    payload = json.loads(write_export(lex, fmt="json"))
    assert payload["format"] == EXPORT_FORMAT
    assert write_export(lex, fmt="tsv", table="forms").startswith("lemma\tpos")
    assert write_export(lex, fmt="tsv", table="lemmas").startswith("lemma\tpos")
    with pytest.raises(ValueError):
        write_export(lex, fmt="xml")
    with pytest.raises(ValueError):
        write_export(lex, fmt="tsv", table="bogus")


def test_cli_export_json(capsys):
    from oldrus.cli import main

    assert main(["export", "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["format"] == EXPORT_FORMAT
    assert len(payload["entries"]) == 371


def test_cli_export_tsv_to_file(tmp_path, capsys):
    from oldrus.cli import main

    out = tmp_path / "forms.tsv"
    assert main(["export", "--format", "tsv", "--lemma", "вълкъ", "--out", str(out)]) == 0
    assert "wrote" in capsys.readouterr().err
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "\t".join(FORM_COLUMNS)
    assert all(line.startswith("вълкъ\t") for line in lines[1:])
