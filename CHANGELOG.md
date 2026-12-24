# CHANGELOG

All notable changes to `oldrus` are documented here. The project follows a
milestone-based versioning: each milestone closes with a release whose notes
are stored in `docs/releases/`.

## [0.0.1] — 2026-12-23

M0 — repository skeleton and design record.

### Added
- Design document `docs/design.md` (scope, orthography conventions, UD-aligned
  feature model, executable-grammar format, evaluation and Lean 4 plan).
- Prior-art survey `docs/research/prior-art.md` and bibliography
  `docs/references.md`.
- `oldrus.features`: UD-aligned feature enums and frozen `Morph` bundle with
  `to_ud()` mapping (`src/oldrus/features.py`).
- CLI skeleton `oldrus info`, `oldrus features [--demo]`, `oldrus --version`.
- CI workflow (Python 3.10 / 3.12) and tests.

### Not yet available
- Grammar tables (`grammar/`), generation and analysis (M1–M2).
