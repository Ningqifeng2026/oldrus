# CHANGELOG

All notable changes to `oldrus` are documented here. The project follows a
milestone-based versioning: each milestone closes with a release whose notes
are stored in `docs/releases/`.

## [0.1.0] — 2026-12-23

M1 — nominal engine: nouns, adjectives, pronouns, numerals 1–4.

### Added
- `grammar/`: declarative tables — `lemmas.tsv` (242 lexemes: 206 NOUN,
  21 ADJ, 11 PRON, 4 NUM), 16 ending paradigms under `grammar/paradigms/`
  (14 nominal classes + `adj-hard`, `adj-soft`; 513 rows), `pronouns.tsv`
  (741 explicit forms), `alternations.tsv` (5 rule ids).
- Engine modules: `oldrus.orthography` (normalisation folds, stress index,
  canonical alphabet), `oldrus.phonology` (operators `velar1`, `velar2`,
  `jo_other`, `jo_voc`, `ja_hush`), `oldrus.lexicon` (loading, structural
  validation, `Entry`/`ParadigmRow`/`Form`, cached index), `oldrus.nominal`
  (stem recovery, form inventory), `oldrus.generate` (`generate`,
  `generate_all`, `GenerationError`), `oldrus.analyze` (`analyze`,
  `analyze_with_normalization`).
- CLI: `analyze`, `generate` (with `--case/--number/--gender/--definite/
  --person/--all/--json`), `paradigm`, `lexicon [--stats]`; `info` now
  reports the M1 status and lexicon counts.
- Feature model: `Definite=Ind|Def`, slot serialisation (`Morph.to_slot` /
  `from_slot` / `from_ud` / `with_`) and partial matching.
- Tests: 71 total — feature model, orthography folds, table validation with
  deliberate corruption cases, class examples, error paths, syncretism and
  homography, CLI, and the generate → analyse round trip over all 7 459
  generated forms.
- Docs: `grammar/README.md` rewritten for the actual formats; `README.md`
  with runnable usage; `docs/references.md` + `WIKT-ORV` source key;
  `docs/design.md` marked M1.

### Data provenance
- `WIKT-ORV` (English Wiktionary Old East Slavic declension templates, rendered
  tables extracted 2026-12-23, CC BY-SA 4.0): all 16 paradigm files,
  `pronouns.tsv`, 64 nominal/adjectival lemmas and 14 pronoun/numeral lemmas.
- `IVANOV-1990`: regular class assignment for the remaining 164 lemmas (not
  individually template-checked; marked in the `notes` column).
- Build-time cross-check (dev script, not shipped): the 64 verified
  noun/adjective lemmas (1 692 slots) against the rendered Wiktionary tables —
  0 mismatches.

### Known limits
- No verbs yet (M2).
- Stem-internal weak-yer deletion (Havlík's law) is not modelled; lemmas
  needing it (e.g. `пѣвець`) are excluded (M4).
- Five stem-alternation rules only; curated core lexicon, not a full
  dictionary; `единъ` only (variant `одинъ` not listed).
- No evaluation on UD data yet (M3).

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
