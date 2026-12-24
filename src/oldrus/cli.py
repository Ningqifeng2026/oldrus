"""Command-line interface for oldrus (M0-M4)."""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import platform
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import __version__
from .analyze import analyze_with_normalization
from .features import (
    Case,
    Definite,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    Tense,
    VerbForm,
    Voice,
    feature_table,
)
from .generate import GenerationError, generate, generate_all
from .lexicon import TableError, load_lexicon
from .phonology import LAYERS, apply_layer
from .verbal import periphrastic


def _enum_arg(enum_cls: Any, label: str) -> Any:
    """argparse type: accept an enum value case-insensitively."""
    lookup = {member.value.lower(): member for member in enum_cls}

    def parse(text: str) -> Any:
        try:
            return lookup[text.strip().lower()]
        except KeyError:
            raise argparse.ArgumentTypeError(
                "invalid %s %r (choose from %s)"
                % (label, text, ", ".join(m.value for m in enum_cls))
            ) from None

    return parse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oldrus",
        description=(
            "oldrus - a declarative Old Russian (11th-14th c.) morphology engine. "
            "M2: nouns, adjectives, pronouns, numerals 1-4 and the verbal engine."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version="oldrus %s" % __version__,
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("info", help="print version, milestone status and lexicon summary")

    fe = sub.add_parser("features", help="print the UD-aligned feature model")
    fe.add_argument("--demo", action="store_true", help="also print a sample Morph bundle as UD FEATS")

    an = sub.add_parser("analyze", help="analyse one or more surface forms")
    an.add_argument("words", nargs="+", metavar="WORD", help="surface form(s) to analyse")
    an.add_argument("--json", action="store_true", help="print JSON")

    ge = sub.add_parser("generate", help="generate a form of a lemma")
    ge.add_argument("lemma", help="dictionary form (e.g. вълкъ)")
    ge.add_argument("--case", type=_enum_arg(Case, "case"), default=None, metavar="CASE",
                    help="Nom|Acc|Gen|Dat|Ins|Loc|Voc")
    ge.add_argument("--number", type=_enum_arg(Number, "number"), default=None, metavar="NUMBER",
                    help="Sing|Dual|Plur")
    ge.add_argument("--gender", type=_enum_arg(Gender, "gender"), default=None, metavar="GENDER",
                    help="Masc|Fem|Neut (adjectives, pronouns, numerals)")
    ge.add_argument("--definite", type=_enum_arg(Definite, "definite"), default=None,
                    metavar="DEFINITE", help="Ind|Def (adjectives: short or long form)")
    ge.add_argument("--person", type=_enum_arg(Person, "person"), default=None,
                    metavar="PERSON", help="1|2|3 (pronoun rows, finite verbs)")
    ge.add_argument("--tense", type=_enum_arg(Tense, "tense"), default=None, metavar="TENSE",
                    help="Pres|Past|Aor|Impf|Perf|Plup (verbs)")
    ge.add_argument("--mood", type=_enum_arg(Mood, "mood"), default=None, metavar="MOOD",
                    help="Ind|Imp (verbs)")
    ge.add_argument("--voice", type=_enum_arg(Voice, "voice"), default=None, metavar="VOICE",
                    help="Act|Pass (verbs, participles)")
    ge.add_argument("--verb-form", dest="verb_form", type=_enum_arg(VerbForm, "verb-form"),
                    default=None, metavar="FORM",
                    help="Fin|Inf|Part|Conv (verbs)")
    ge.add_argument("--all", dest="all_forms", action="store_true",
                    help="print every compatible row, including secondary variants")
    ge.add_argument("--layer", choices=LAYERS, default="early",
                    help="phonological layer: early (yers kept, default) or late (Havlík's law)")
    ge.add_argument("--json", action="store_true", help="print JSON")

    ph = sub.add_parser(
        "phrase",
        help="generate an analytic perfect or pluperfect (l-participle + быти)",
    )
    ph.add_argument("lemma", help="verb lemma (e.g. нести)")
    ph.add_argument("--tense", type=_enum_arg(Tense, "tense"), required=True, metavar="TENSE",
                    help="Perf (l-participle + present of быти) or Plup (l-participle + imperfect)")
    ph.add_argument("--person", type=_enum_arg(Person, "person"), required=True, metavar="PERSON",
                    help="1|2|3 (auxiliary person)")
    ph.add_argument("--number", type=_enum_arg(Number, "number"), required=True, metavar="NUMBER",
                    help="Sing|Dual|Plur")
    ph.add_argument("--gender", type=_enum_arg(Gender, "gender"), required=True, metavar="GENDER",
                    help="Masc|Fem|Neut (l-participle agreement)")
    ph.add_argument("--json", action="store_true", help="print JSON")

    pa = sub.add_parser("paradigm", help="print the inflection table generated for a lemma")
    pa.add_argument("lemma", help="dictionary form")
    pa.add_argument("--number", type=_enum_arg(Number, "number"), default=None, metavar="NUMBER",
                    help="only rows of this number")
    pa.add_argument("--layer", choices=LAYERS, default="early",
                    help="phonological layer: early (yers kept, default) or late (Havlík's law)")
    pa.add_argument("--json", action="store_true", help="print JSON")

    le = sub.add_parser("lexicon", help="list the lexemes or print lexicon statistics")
    le.add_argument("--stats", action="store_true", help="print counts instead of the lemma list")
    le.add_argument("--json", action="store_true", help="print JSON")

    ev = sub.add_parser("eval", help="evaluate the engine on the UD Old East Slavic (Birchbark) treebank")
    ev.add_argument("--data", default="eval_data/UD_Old_East_Slavic-Birchbark", metavar="DIR",
                    help="treebank directory (default: eval_data/UD_Old_East_Slavic-Birchbark)")
    ev.add_argument("--split", action="append", choices=("train", "dev", "test"), default=None,
                    help="split to score (repeatable; default: all three)")
    ev.add_argument("--examples", type=int, default=5, metavar="N",
                    help="examples kept per error category (default: 5)")
    ev.add_argument("--json", action="store_true", help="print the report as JSON")
    ev.add_argument("--out", metavar="FILE", help="also write the report to FILE")

    ex = sub.add_parser("export", help="export the lexicon (JSON or TSV) for downstream tools")
    ex.add_argument("--format", dest="fmt", choices=("json", "tsv"), default="json",
                    help="output format (default: json)")
    ex.add_argument("--table", choices=("forms", "lemmas"), default="forms",
                    help="TSV table (default: forms)")
    ex.add_argument("--pos", action="append", default=None, metavar="POS",
                    help="only this part of speech (repeatable)")
    ex.add_argument("--lemma", action="append", default=None, metavar="LEMMA",
                    help="only this lemma (repeatable)")
    ex.add_argument("--out", metavar="FILE", help="write to FILE instead of stdout")

    return parser


def _cmd_info() -> int:
    print("oldrus %s" % __version__)
    print("python %s" % platform.python_version())
    print("milestone: M4 (v0.4.1) - phonological layers (Havlik's law) + Lean 4 model")
    try:
        lex = load_lexicon()
        stats = lex.stats()
        print(
            "lexicon: %d lemmas (%d verbs), %d paradigms (%d rows), "
            "%d verb paradigms (%d rows), %d pronoun rows, %d explicit verb forms, "
            "%d generated forms (%d surface forms)"
            % (
                stats["lemmas"],
                stats["by_pos"].get("VERB", 0),
                stats["paradigms"],
                stats["paradigm_rows"],
                stats["verb_paradigms"],
                stats["verb_paradigm_rows"],
                stats["pronoun_rows"],
                stats["verb_form_rows"],
                stats["forms"],
                stats["surface_forms"],
            )
        )
        print("lemma sources: %s (see docs/references.md)" % ", ".join(sorted(stats["lemma_sources"])))
    except TableError as exc:
        print("lexicon: unavailable (%s)" % exc)
    print("docs: https://github.com/Ningqifeng2026/oldrus/tree/main/docs")
    return 0


def _cmd_features(demo: bool) -> int:
    rows = feature_table()
    width = max(len(key) for key, _ in rows)
    for key, values in rows:
        print("%-*s  %s" % (width, key, ", ".join(values)))
    if demo:
        bundle = Morph(case=Case.NOM, number=Number.SING, gender=Gender.FEM)
        print()
        print("demo: %s" % json.dumps(bundle.to_ud(), ensure_ascii=False, sort_keys=True))
    return 0


def _cmd_analyze(words: Sequence[str], as_json: bool) -> int:
    lex = load_lexicon()
    payload: List[Dict[str, Any]] = []
    blocks: List[str] = []
    for word in words:
        normalized, forms = analyze_with_normalization(word, lexicon=lex)
        payload.append(
            {
                "word": word,
                "normalized": normalized.form,
                "folds": list(normalized.folds),
                "analyses": [f.to_dict() for f in forms],
            }
        )
        lines: List[str] = []
        head = normalized.form if normalized.changed else word
        if normalized.changed:
            head = "%s -> %s (%s)" % (word, normalized.form, "; ".join(normalized.folds))
        lines.append(head)
        if not forms:
            lines.append("  (no analysis)")
        for f in forms:
            mark = "" if f.primary else "  [secondary]"
            prov = f.paradigm
            if f.rule:
                prov += ", rule " + f.rule
            prov += ", " + f.source
            lines.append(
                "  %s  %s  %s  ->  %s%s  (%s)"
                % (f.lemma, f.pos, f.features.to_slot(), f.form, mark, prov)
            )
        blocks.append("\n".join(lines))
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("\n\n".join(blocks))
    return 0


def _query_kwargs(args: argparse.Namespace) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if args.case is not None:
        out["Case"] = args.case
    if args.number is not None:
        out["Number"] = args.number
    if args.gender is not None:
        out["Gender"] = args.gender
    if args.definite is not None:
        out["Definite"] = args.definite
    if args.person is not None:
        out["Person"] = args.person
    if args.tense is not None:
        out["Tense"] = args.tense
    if args.mood is not None:
        out["Mood"] = args.mood
    if args.voice is not None:
        out["Voice"] = args.voice
    if args.verb_form is not None:
        out["VerbForm"] = args.verb_form
    return out


def _cmd_generate(args: argparse.Namespace) -> int:
    lex = load_lexicon()
    kwargs = _query_kwargs(args)
    layer = getattr(args, "layer", "early")
    try:
        if args.all_forms:
            forms = generate_all(args.lemma, lexicon=lex, layer=layer, **kwargs)
            if args.json:
                print(json.dumps([f.to_dict() for f in forms], ensure_ascii=False, indent=2))
            else:
                for f in forms:
                    mark = "primary" if f.primary else "secondary"
                    print("%s\t%s\t%s" % (f.form, f.features.to_slot(), mark))
            return 0
        form = generate(args.lemma, lexicon=lex, layer=layer, **kwargs)
    except GenerationError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if args.json:
        requested = Morph.from_ud(kwargs)
        print(
            json.dumps(
                {"lemma": args.lemma, "form": form, "features": requested.to_ud()},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(form)
    return 0


def _cmd_phrase(args: argparse.Namespace) -> int:
    lex = load_lexicon()
    tense = args.tense
    if tense not in (Tense.PERF, Tense.PLUP):
        print(
            "error: phrase --tense must be Perf or Plup (got %s)" % tense.value,
            file=sys.stderr,
        )
        return 2
    try:
        form = periphrastic(
            args.lemma,
            tense.value,
            int(args.person.value),
            args.number.value,
            args.gender.value,
            lexicon=lex,
        )
    except (KeyError, ValueError, GenerationError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if args.json:
        payload = {
            "lemma": args.lemma,
            "tense": tense.value,
            "person": args.person.value,
            "number": args.number.value,
            "gender": args.gender.value,
            "form": form,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(form)
    return 0


def _cmd_paradigm(lemma: str, number: Optional[Number], as_json: bool,
                  layer: str = "early") -> int:
    lex = load_lexicon()
    try:
        entry = lex.entry(lemma)
        forms = lex.all_forms(lemma)
    except KeyError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if number is not None:
        forms = [f for f in forms if f.features.number is number]
    if layer != "early":
        forms = [replace(f, form=apply_layer(f.form, layer)) for f in forms]
    if as_json:
        print(json.dumps([f.to_dict() for f in forms], ensure_ascii=False, indent=2))
        return 0
    print("%s  %s  %s  [%s]" % (entry.lemma, entry.pos, entry.paradigm, entry.source))
    for f in forms:
        mark = "" if f.primary else "  [secondary]"
        rule = ("  rule " + f.rule) if f.rule else ""
        print("  %s  %s%s%s" % (f.features.to_slot(), f.form, mark, rule))
    return 0


def _cmd_lexicon(stats: bool, as_json: bool) -> int:
    lex = load_lexicon()
    if stats:
        info = lex.stats()
        if as_json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print("lemmas: %d" % info["lemmas"])
            print("by pos: %s" % ", ".join("%s=%d" % kv for kv in info["by_pos"].items()))
            print(
                "by paradigm: %s"
                % ", ".join("%s=%d" % kv for kv in info["by_paradigm"].items())
            )
            print("paradigms: %d (%d rows)" % (info["paradigms"], info["paradigm_rows"]))
            print(
                "verb paradigms: %d (%d rows)"
                % (info["verb_paradigms"], info["verb_paradigm_rows"])
            )
            print("pronoun/numeral rows: %d" % info["pronoun_rows"])
            print("explicit verb forms: %d" % info["verb_form_rows"])
            print("alternations: %d" % info["alternations"])
            print("generated forms: %d (%d distinct surface forms)" % (info["forms"], info["surface_forms"]))
            print(
                "lemma sources: %s"
                % ", ".join("%s=%d" % kv for kv in info["lemma_sources"].items())
            )
        return 0
    entries = list(lex.entries.values())
    if as_json:
        payload = [
            {
                "lemma": e.lemma,
                "pos": e.pos,
                "paradigm": e.paradigm,
                "gender": e.gender.value if e.gender else None,
                "aspect": e.aspect or None,
                "gloss_en": e.gloss_en,
                "gloss_zh": e.gloss_zh,
                "source": e.source,
                "notes": e.notes,
            }
            for e in entries
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("lemma\tpos\tparadigm\tgender\tgloss_en\tgloss_zh")
    for e in entries:
        print(
            "%s\t%s\t%s\t%s\t%s\t%s"
            % (
                e.lemma,
                e.pos,
                e.paradigm,
                e.gender.value if e.gender else "",
                e.gloss_en,
                e.gloss_zh,
            )
        )
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    from .evaluate import evaluate, format_report

    splits = tuple(args.split) if args.split else ("train", "dev", "test")
    try:
        report = evaluate(args.data, splits=splits, examples=args.examples)
    except FileNotFoundError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("hint: run `python scripts/fetch_eval.py` first", file=sys.stderr)
        return 2
    if args.json:
        text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    else:
        text = format_report(report)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    from .export import write_export

    text = write_export(
        load_lexicon(),
        fmt=args.fmt,
        table=args.table,
        pos=args.pos,
        lemmas=args.lemma,
    )
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("wrote %s" % args.out, file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def _utf8_stdout() -> None:
    """Best-effort UTF-8 setup for redirected consoles (Windows cp9xx/ANSI)."""
    for stream in (sys.stdout, sys.stderr):
        encoding = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
        if encoding != "utf8" and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    _utf8_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "info":
        return _cmd_info()
    if args.command == "features":
        return _cmd_features(args.demo)
    if args.command == "analyze":
        return _cmd_analyze(args.words, args.json)
    if args.command == "generate":
        return _cmd_generate(args)
    if args.command == "phrase":
        return _cmd_phrase(args)
    if args.command == "paradigm":
        return _cmd_paradigm(args.lemma, args.number, args.json, args.layer)
    if args.command == "lexicon":
        return _cmd_lexicon(args.stats, args.json)
    if args.command == "eval":
        return _cmd_eval(args)
    if args.command == "export":
        return _cmd_export(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
