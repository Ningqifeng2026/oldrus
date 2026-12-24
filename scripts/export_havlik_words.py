#!/usr/bin/env python3
"""Write lean/lexicon_words.txt: every distinct surface form of the lexicon.

The Lean program ``lean/HavlikVectors.lean`` reads this file and evaluates the
Lean model of Havlík's law on each word; the resulting golden vectors
(``lean/havlik_vectors.json``) are checked against
``oldrus.phonology.yer_fall`` by ``tests/test_havlik.py``, which also checks
that this file is still in sync with the lexicon.

Usage::

    python scripts/export_havlik_words.py [--out PATH]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "lean" / "lexicon_words.txt"

if str(ROOT / "src") not in sys.path:  # allow running from a plain checkout
    sys.path.insert(0, str(ROOT / "src"))

from oldrus.lexicon import load_lexicon  # noqa: E402


def lexicon_words() -> list[str]:
    """Sorted distinct surface forms of all generated forms of the lexicon."""
    lex = load_lexicon()
    return sorted({f.form for entry in lex.entries.values() for f in lex.all_forms(entry.lemma)})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output file (default: lean/lexicon_words.txt)")
    args = ap.parse_args(argv)
    words = lexicon_words()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(("\n".join(words) + "\n").encode("utf-8"))
    print("wrote %s (%d words)" % (out, len(words)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
