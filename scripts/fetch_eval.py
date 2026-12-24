#!/usr/bin/env python3
"""Download the UD Old East Slavic (Birchbark) treebank for evaluation.

Third-party evaluation data is never committed (see ``docs/design.md`` section
8).  This script pins one upstream commit, downloads the CoNLL-U files plus the
licence and README, records SHA-256 checksums in ``MANIFEST.json`` and can be
re-run to verify that the local copy still matches the manifest.

Usage::

    python scripts/fetch_eval.py                     # fetch into eval_data/UD_Old_East_Slavic-Birchbark
    python scripts/fetch_eval.py --force             # re-download even if present
    python scripts/fetch_eval.py --verify            # only check checksums

Stdlib only, so it works on a bare checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

REPO = "UniversalDependencies/UD_Old_East_Slavic-Birchbark"
REF = "master"
FILES = (
    "orv_birchbark-ud-train.conllu",
    "orv_birchbark-ud-dev.conllu",
    "orv_birchbark-ud-test.conllu",
    "LICENSE.txt",
    "README.md",
)
API = "https://api.github.com/repos/%s" % REPO
RAW = "https://raw.githubusercontent.com/%s" % REPO
USER_AGENT = "oldrus-fetch-eval/1"


def _get(url: str, *, timeout: int = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:  # pragma: no cover - network failure
        raise SystemExit("HTTP %s for %s" % (exc.code, url)) from exc
    except urllib.error.URLError as exc:  # pragma: no cover - network failure
        raise SystemExit("cannot reach %s: %s" % (url, exc.reason)) from exc


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_commit(ref: str) -> Dict[str, str]:
    """Return ``{sha, date, message}`` for the tip of ``ref``."""
    payload = json.loads(_get("%s/commits/%s" % (API, ref)).decode("utf-8"))
    return {
        "sha": payload["sha"],
        "date": payload["commit"]["author"]["date"],
        "message": payload["commit"]["message"].splitlines()[0],
    }


def fetch(out: Path, ref: str = REF, *, force: bool = False) -> Dict:
    """Download the pinned files into ``out`` and write ``MANIFEST.json``."""
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "MANIFEST.json"
    commit = resolve_commit(ref)
    sha = commit["sha"]
    manifest = {
        "repo": REPO,
        "ref": ref,
        "commit": sha,
        "commit_date": commit["date"],
        "commit_message": commit["message"],
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "https://github.com/%s/tree/%s" % (REPO, sha),
        "files": {},
    }
    for name in FILES:
        target = out / name
        if target.exists() and not force:
            data = target.read_bytes()
        else:
            data = _get("%s/%s/%s" % (RAW, sha, name), timeout=300)
            target.write_bytes(data)
        manifest["files"][name] = {"sha256": _sha256(data), "size": len(data)}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def verify(out: Path) -> List[str]:
    """Return a list of problems (empty when the local copy matches)."""
    manifest_path = out / "MANIFEST.json"
    if not manifest_path.exists():
        return ["%s is missing; run the fetch first" % manifest_path]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems: List[str] = []
    for name, meta in manifest["files"].items():
        target = out / name
        if not target.exists():
            problems.append("%s is missing" % name)
            continue
        data = target.read_bytes()
        if len(data) != meta["size"]:
            problems.append("%s: size %d != %d" % (name, len(data), meta["size"]))
        elif _sha256(data) != meta["sha256"]:
            problems.append("%s: sha256 mismatch" % name)
    return problems


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("eval_data/UD_Old_East_Slavic-Birchbark"),
        help="output directory (default: eval_data/UD_Old_East_Slavic-Birchbark)",
    )
    parser.add_argument("--ref", default=REF, help="upstream ref (default: master)")
    parser.add_argument("--force", action="store_true", help="re-download everything")
    parser.add_argument("--verify", action="store_true", help="only verify checksums")
    args = parser.parse_args(argv)

    if args.verify:
        problems = verify(args.out)
        for problem in problems:
            print("problem:", problem)
        if problems:
            return 1
        print("ok: %s matches MANIFEST.json" % args.out)
        return 0

    manifest = fetch(args.out, args.ref, force=args.force)
    total = sum(meta["size"] for meta in manifest["files"].values())
    print("fetched %s @ %s (%s)" % (manifest["repo"], manifest["commit"][:12], manifest["commit_date"]))
    print("%d files, %.1f MB -> %s" % (len(manifest["files"]), total / 1e6, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
