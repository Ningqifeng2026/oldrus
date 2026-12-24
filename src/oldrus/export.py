"""Exports of the lexicon for downstream tools (JSON and TSV).

Two shapes are available:

* ``json``  one object with metadata and ``entries``; every entry carries the
  lemma metadata and every generated form with its features;
* ``tsv``   tab-separated tables, either ``forms`` (one row per generated
  form) or ``lemmas`` (one row per lexeme).

Example::

    oldrus export --format json --out oldrus-lexicon.json
    oldrus export --format tsv --out oldrus-forms.tsv
    oldrus export --format tsv --table lemmas --out oldrus-lemmas.tsv

The output is deterministic (entries sorted by lemma, forms in paradigm
order), so exports can be diffed between releases.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .lexicon import Entry, Form, Lexicon, load_lexicon

__all__ = [
    "EXPORT_FORMAT",
    "FORM_COLUMNS",
    "LEMMA_COLUMNS",
    "export_json",
    "export_tsv_forms",
    "export_tsv_lemmas",
    "write_export",
]

EXPORT_FORMAT = "oldrus-export/1"

#: Columns of the ``forms`` TSV table.
FORM_COLUMNS: Tuple[str, ...] = (
    "lemma",
    "pos",
    "paradigm",
    "form",
    "slot",
    "primary",
    "rule",
    "source",
)

#: Columns of the ``lemmas`` TSV table.
LEMMA_COLUMNS: Tuple[str, ...] = (
    "lemma",
    "pos",
    "paradigm",
    "gender",
    "aspect",
    "gloss_en",
    "gloss_zh",
    "source",
    "notes",
)


def _select(
    lexicon: Lexicon,
    pos: Optional[Iterable[str]] = None,
    lemmas: Optional[Iterable[str]] = None,
) -> List[Entry]:
    """Entries passing the optional ``pos`` / ``lemmas`` filters, sorted."""
    wanted_pos = {p.upper() for p in pos} if pos else None
    wanted_lemmas = set(lemmas) if lemmas else None
    out: List[Entry] = []
    for lemma in sorted(lexicon.entries):
        entry = lexicon.entry(lemma)
        if wanted_pos is not None and entry.pos not in wanted_pos:
            continue
        if wanted_lemmas is not None and entry.lemma not in wanted_lemmas:
            continue
        out.append(entry)
    return out


def _entry_meta(entry: Entry) -> Dict[str, Any]:
    return {
        "lemma": entry.lemma,
        "pos": entry.pos,
        "paradigm": entry.paradigm,
        "gender": entry.gender.value if entry.gender is not None else None,
        "aspect": entry.aspect or None,
        "gloss_en": entry.gloss_en,
        "gloss_zh": entry.gloss_zh,
        "source": entry.source,
        "notes": entry.notes,
    }


def _form_row(form: Form) -> Dict[str, Any]:
    return {
        "form": form.form,
        "slot": form.features.to_slot(),
        "features": form.features.to_ud(),
        "primary": form.primary,
        "rule": form.rule,
    }


def export_json(
    lexicon: Optional[Lexicon] = None,
    *,
    pos: Optional[Iterable[str]] = None,
    lemmas: Optional[Iterable[str]] = None,
    include_forms: bool = True,
) -> Dict[str, Any]:
    """Return the export as a JSON-serialisable dict."""
    lex = lexicon or load_lexicon()
    from . import __version__

    selected = _select(lex, pos, lemmas)
    entries: List[Dict[str, Any]] = []
    form_count = 0
    for entry in selected:
        item = _entry_meta(entry)
        if include_forms:
            forms = lex.all_forms(entry.lemma)
            item["forms"] = [_form_row(form) for form in forms]
            form_count += len(forms)
        entries.append(item)
    return {
        "format": EXPORT_FORMAT,
        "version": __version__,
        "stats": {
            "entries": len(entries),
            "forms": form_count if include_forms else None,
            "pos": dict(sorted(_count(entry.pos for entry in selected).items())),
        },
        "entries": entries,
    }


def _tsv_cell(value: Any) -> str:
    """Escape a value for a TSV cell (tabs and newlines are folded)."""
    text = "" if value is None else str(value)
    return text.replace("\t", " ").replace("\r", " ").replace("\n", " ")


def _tsv(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    lines = ["\t".join(header)]
    for row in rows:
        lines.append("\t".join(_tsv_cell(cell) for cell in row))
    return "\n".join(lines) + "\n"


def export_tsv_forms(
    lexicon: Optional[Lexicon] = None,
    *,
    pos: Optional[Iterable[str]] = None,
    lemmas: Optional[Iterable[str]] = None,
) -> str:
    """One row per generated form."""
    lex = lexicon or load_lexicon()
    rows: List[Tuple[Any, ...]] = []
    for entry in _select(lex, pos, lemmas):
        for form in lex.all_forms(entry.lemma):
            rows.append(
                (
                    entry.lemma,
                    entry.pos,
                    entry.paradigm,
                    form.form,
                    form.features.to_slot(),
                    "1" if form.primary else "0",
                    form.rule,
                    form.source,
                )
            )
    return _tsv(FORM_COLUMNS, rows)


def export_tsv_lemmas(
    lexicon: Optional[Lexicon] = None,
    *,
    pos: Optional[Iterable[str]] = None,
    lemmas: Optional[Iterable[str]] = None,
) -> str:
    """One row per lexeme."""
    lex = lexicon or load_lexicon()
    rows = [
        (
            entry.lemma,
            entry.pos,
            entry.paradigm,
            entry.gender.value if entry.gender is not None else "",
            entry.aspect or "",
            entry.gloss_en,
            entry.gloss_zh,
            entry.source,
            entry.notes,
        )
        for entry in _select(lex, pos, lemmas)
    ]
    return _tsv(LEMMA_COLUMNS, rows)


def write_export(
    lexicon: Optional[Lexicon] = None,
    *,
    fmt: str = "json",
    table: str = "forms",
    pos: Optional[Iterable[str]] = None,
    lemmas: Optional[Iterable[str]] = None,
) -> str:
    """Render the export in the requested format and return the text."""
    fmt = fmt.lower()
    if fmt == "json":
        payload = export_json(lexicon, pos=pos, lemmas=lemmas)
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if fmt == "tsv":
        if table == "forms":
            return export_tsv_forms(lexicon, pos=pos, lemmas=lemmas)
        if table == "lemmas":
            return export_tsv_lemmas(lexicon, pos=pos, lemmas=lemmas)
        raise ValueError("unknown table %r (choose forms or lemmas)" % table)
    raise ValueError("unknown format %r (choose json or tsv)" % fmt)


def _count(values: Iterable[str]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out
