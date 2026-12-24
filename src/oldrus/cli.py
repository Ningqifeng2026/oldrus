"""Command-line interface for oldrus (M0 skeleton)."""
from __future__ import annotations

import argparse
import json
import platform
from typing import Optional, Sequence

from . import __version__
from .features import Case, Gender, Morph, Number, feature_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oldrus",
        description="oldrus 鈥?a declarative Old Russian (11th鈥?4th c.) morphology engine (M0 skeleton)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="oldrus %s" % __version__,
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("info", help="print version, environment and milestone status")

    fe = sub.add_parser("features", help="print the UD-aligned feature model")
    fe.add_argument("--demo", action="store_true", help="also print a sample Morph bundle as UD FEATS")
    return parser


def _cmd_info() -> int:
    print("oldrus %s" % __version__)
    print("python %s" % platform.python_version())
    print("milestone: M0 (skeleton - feature model + CLI + CI; grammar tables land in M1)")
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


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "info":
        return _cmd_info()
    if args.command == "features":
        return _cmd_features(args.demo)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
