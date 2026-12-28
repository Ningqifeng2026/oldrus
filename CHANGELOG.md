# CHANGELOG

All notable changes to `oldrus` are documented here. The project follows a
milestone-based versioning: each milestone closes with a release whose notes
are stored in `docs/releases/`.

## [0.4.2] — 2026-12-28

M4.2 — Lean 4 strengthening: composition law, conservation, skeleton and
subsequence invariants, embedded yer runs, string-level theorems, and the
`#guard` table restated as `by decide` theorems.  No change to the Python
rule or to the public API.

### Added
- `lean/OldRus/Havlik.lean`:
  - `foldr_pass`, `havlik_append : havlik (u ++ v) = (u.foldr step { weak := !weakNext v, out := [] }).out ++ havlik v`
    — composition law for an arbitrary suffix (`havlik_append_full` is its
    special case);
  - `weakYerCount`, `spec_length_add`, `havlik_length_add`,
    `weakYerCount_pos_of_weakNext_false`, `weakYerCount_eq_zero_iff_noYer`,
    `havlik_length_eq_iff` — conservation: the late layer deletes exactly the
    weak yers; length is preserved iff the word has no yer;
  - `Seg.isCons` (+ simp lemmas), `Seg.isYer_*` head lemmas,
    `spec_filter_cons`, `havlik_filter_cons`,
    `spec_sublist_filter_notYer`, `havlik_sublist_filter_notYer` — only yers
    are touched: the consonant skeleton is invariant and every non-yer
    segment of the input survives in order as a subsequence of the output;
  - `Seg.vowelOf`, `step_vowel`, `step_yer_pair`, `yerRun_fold_even`,
    `yerRun_fold_odd`, `havlik_yerRun_even`, `havlik_yerRun_odd` — "every
    other yer" for a run of yers anywhere in a word, in front of an arbitrary
    suffix (`2k` yers give `k` vowels; `2k+1` yers give `k` before a full
    vowel or at the end, `k+1` before a weak yer);
  - `Seg.toChar_ofChar`, `stringOfSegs_segsOfString`, `isCanonical` (+ 5
    lemmas), `spec_canonical`, `segsOfString_canonical`,
    `segsOfString_stringOfSegs_of_canonical`, `havlik_canonical`, `late_late`,
    `late_of_noYerString`, `late_noYerString` — string-level facts, notably
    `late (late s) = late s` and identity on strings without yers.
- `lean/OldRus/Checks.lean`: the three `#guard` facts restated as `by decide`
  theorems (`checkWords_sound`, `checkWords_stable`, `checkWords_noYer`) and
  named instances `late_volk`, `late_den`, `late_otec`, `late_solnce`,
  `late_zemlja`.
- `docs/releases/v0.4.2.md`.

### Changed
- `lean/README.md`, `docs/design.md` §9/§10, README status/milestones,
  version 0.4.1 → 0.4.2.
- Theorem count: `OldRus/Havlik.lean` 27 → 67 theorems, `OldRus/Checks.lean`
  8 (3 tables + 5 named instances); 75 declarations in total.

## [0.4.1] — 2026-12-24

M4.1 — Lean 4 extension: declarative specification, more theorems, golden
vectors for the whole lexicon.  No change to the Python rule or to the
public API.

### Added
- `lean/OldRus/Havlik.lean`:
  - `Seg.isVowel`, `weakNext`, `spec` — a declarative specification that
    classifies each yer from the *input* word alone (weak iff the next vowel
    to its right is a full vowel);
  - `fold_weak : (rest.foldr step Pass.init).weak = !weakNext rest` and
    `havlik_spec : havlik w = spec w` — the operational pass equals the
    declarative specification;
  - `step_out_length`, `fold_out_length`, `havlik_length` — the pass never
    lengthens a word;
  - `havlik_append_full_single` — a trailing full vowel is a domain boundary
    (special case of `havlik_append_full`).
- `lean/OldRus/Checks.lean` (imported by `lean/OldRus.lean`): `#guard`
  checks at build time on a curated table of 16 words — the model output is
  as expected, stable under `late`, and contains no yers.
- `scripts/export_havlik_words.py` → `lean/lexicon_words.txt`: every
  surface form of the lexicon (7 558 distinct words, sorted).
- `lean/HavlikVectors.lean` now also reads `lexicon_words.txt`; the golden
  vector set is the curated words plus all lexicon forms — 7 618 vectors,
  format `oldrus-havlik-vectors/2`.
- `tests/test_havlik.py`: `test_lexicon_words_file_is_in_sync_with_lexicon`
  and `test_golden_vectors_cover_every_lexicon_form` (all lexicon forms have
  a vector; yer-bearing forms become yer-free, in agreement with
  `yer_fall`).  148 tests in total (146 → 148).
- `docs/releases/v0.4.1.md`.

### Changed
- `havlik_vectors.json` regenerated (7 618 vectors, format `/2`);
  `lean/README.md`, `docs/design.md` §6/§7/§9/§10, README updated.
- Version 0.4.1.

### Results
- `lake build` green on Lean 4.37.1 (27 theorems, `#guard` checks pass);
  `oldrus.phonology.yer_fall` agrees with all 7 618 golden vectors.

## [0.4.0] — 2026-12-24

M4 — late-orthography layer (Havlík's law) and its Lean 4 formalisation.

### Added
- `src/oldrus/phonology.py`: `yer_fall(word)` (Havlík's law: weak yers
  dropped, strong `ъ → о`, `ь → е`, `ѣ` untouched), `apply_layer(text,
  layer)` and `LAYERS = ("early", "late")`.  The rule is a right-to-left
  pass carrying one boolean ("is the next vowel to the right a weak yer?");
  the Python code mirrors `lean/OldRus/Havlik.lean` step for step.
- `generate(..., layer="early"|"late")` and `generate_all(..., layer=...)`;
  unknown layers raise `ValueError`.  CLI: `oldrus generate ... --layer
  early|late`, `oldrus paradigm ... --layer early|late`.
- `lean/`: Lean 4 project (Lean 4.37.1 pinned in `lean/lean-toolchain`, no
  dependencies beyond the core library):
  - `OldRus/Havlik.lean` — `inductive Seg`, `step`, `havlik`, `late` and the
    theorems `havlik_noYer`, `havlik_of_noYer`, `havlik_idempotent`,
    `havlik_full`, `havlik_cons`, `havlik_yer_full`, `havlik_append_full`,
    `havlik_yerSoft_even/odd`, `havlik_yerHard_even/odd`;
  - `HavlikVectors.lean` → `havlik_vectors.json` (`oldrus-havlik-vectors/1`,
    78 golden vectors computed by the Lean model);
  - `README.md` (build, regeneration, scope).
- `tests/test_havlik.py` (14 tests): the rule, `apply_layer`, agreement of
  `yer_fall` with all 78 Lean golden vectors, the late layer in
  `generate`/`generate_all`/CLI.  146 tests in total (132 → 146).
- CI job `lean`: installs elan, `lake build` (checks every theorem),
  regenerates `havlik_vectors.json` and fails on any diff.
- `docs/releases/v0.4.0.md`; design §9 rewritten to the implemented state,
  §6/§7/§10, README and CHANGELOG updated.
- Package root re-exports `yer_fall`, `apply_layer`, `LAYERS`.

### Results
- `lake build`: all theorems check on Lean 4.37.1; 78 golden vectors agree
  with `oldrus.phonology.yer_fall`.
- Examples: `вълкъ → волк`, `дьнь → ден`, `отьць → отец`, `сълньце →
  солнце`, `тьмьница → темница`, `пѣсъкъ → пѣсок`, `столъ → стол`,
  `землꙗ → землꙗ`; `generate("вълкъ", case=Nom, number=Sing,
  layer="late") == "волк"`, Gen.Sg `вълкъ` → `влка`.

### Notes
- What is machine-checked: the theorems hold for the Lean model of the rule
  on segment lists, and Lean and Python agree on the golden vectors.  Not
  claimed: a proof of the Python implementation, or that the rule as stated
  covers analogy/dialectal/chronological variation (regular `влком`, `кде`,
  `любов`, not attested/modern `волком`, `где`, `любовь`); `ѣ` stays `ѣ` in
  the late layer.
- The lexicon tables remain in the early layer; the late layer is a
  projection applied to generated forms, not a re-encoding of the tables.
- PyPI upload of 0.3.0/0.4.0 still pending the owner's token.

## [0.3.0] — 2026-12-24

M3 — evaluation on UD Old East Slavic (Birchbark), JSON/TSV exports, packaging
for PyPI.

### Added
- `src/oldrus/evaluate.py`: CoNLL-U reader (`read_conllu`, `load_treebank`,
  `GoldToken`), evaluation-side normalisation (`eval_normalize`), lemma mapping
  (`canonical_lemma`), UD→engine feature mapping (`gold_slot`), metrics and
  strata (`evaluate`), report rendering (`format_report`).  Evaluates
  coverage, analysis recall/precision, generation accuracy on gold
  (lemma, FEATS), feature micro-F1, strata by period / POS / case / number /
  declension class / document, and error categories.
- `src/oldrus/export.py`: `export_json`, `export_tsv_forms`, `export_tsv_lemmas`,
  `write_export` (`oldrus-export/1`), with `--pos` / `--lemma` filters.
- `scripts/fetch_eval.py`: downloads `UD_Old_East_Slavic-Birchbark` at a pinned
  commit into `eval_data/UD_Old_East_Slavic-Birchbark`, writes SHA-256
  checksums to `MANIFEST.json`, `--verify` re-checks the copy.
- CLI: `oldrus eval [--data DIR] [--split train|dev|test]... [--examples N]
  [--json] [--out FILE]`; `oldrus export [--format json|tsv] [--table
  forms|lemmas] [--pos POS] [--lemma LEMMA] [--out FILE]`.
- `tests/test_evaluate.py` (21 tests) and `tests/test_export.py` (8 tests);
  132 tests in total (103 → 132).
- `docs/eval-birchbark.md` (evaluation report on commit `4a0032d6194b`,
  2026-11-10) and `docs/releases/v0.3.0.md`.
- CI: `eval` job (fetch treebank + `oldrus eval --json`, report uploaded as an
  artifact); `export` smoke tests.
- Package root re-exports `evaluate`, `format_report`, `export_json`,
  `export_tsv_forms`, `export_tsv_lemmas`, `write_export`.

### Results (lexicon 371 lemmas)
- 29 676 tokens / 14 228 scored / 1 197 documents; coverage 16.9 % (20.6 %
  without proper nouns); analysis recall@all 58.4 %; candidate precision
  33.0 %; generation accuracy 58.6 %; features micro-F1 93.7 % (best
  candidate) / 75.7 % (first candidate).
- Generation errors: 386 stem alternations, 374 endings, 138 orthographic
  variants, 27 slots not generated; unmodelled gold features 434 tokens.

### Changed
- `__version__` 0.2.0 → 0.3.0; `oldrus info` reports M3.
- `docs/design.md` §6 (CLI/API), §7 (layout), §8 (evaluation implemented),
  §10 (M3 closed); README status, examples and documentation list.

### Notes
- The treebank is not redistributed; `eval_data/` is ignored by git.
- Find-site stratification is not possible (not annotated upstream); a
  document-level stratum is reported instead.
- PyPI upload pending the owner's token; sdist/wheel build, `twine check` and
  clean-venv install were verified locally.

## [0.2.0] — 2026-12-23

M2 — verbal engine: present, imperative (incl. 1du/1pl cohortative), aorist,
imperfect, l-participle, participles, dual; athematic irregulars; aspect pairs;
analytic perfect and pluperfect.

### Added
- `grammar/verbs.tsv`: 129 verb lemmas (23 `verb-1`, 11 `verb-2`, 44 `verb-3t`,
  1 `verb-3n`, 45 `verb-4`, 5 `irr`) with paradigm, aspect (`Imp` 82 / `Perf`
  47), three stems, glosses and provenance.
- `grammar/verb_paradigms/`: 6 files / 194 rows — `lpart.tsv` (9 l-participle
  rows) and `verb-1.tsv`, `verb-2.tsv`, `verb-3t.tsv`, `verb-3n.tsv`,
  `verb-4.tsv` (each 36 primary + 1 secondary row).
- `grammar/verb_forms.tsv`: 199 explicit rows (163 primary + 36 secondary) for
  the 5 irregular verbs (`быти` 55, `ити` 35, `поити` 35, `речи` 37,
  `хотѣти` 37).
- Alternations extended from 5 to 14 rules: new `iv_impf`, `yat_impf`,
  `nu_ppp` plus verbal operators `velar1_v`, `ja_velar`, `jot`, `iv_1`,
  `iv_3`, `iv_ppp`; `iv_3`, `jot`, `iv_1` corrected for East Slavic spelling
  and no palatalisation in 3pl / present active participle.
- Engine: `oldrus.verbal` (`periphrastic` for perfect/pluperfect),
  verb paradigm loading/validation in `oldrus.lexicon`, verb generation in
  `oldrus.generate` and verb analysis in `oldrus.analyze` (homography handled:
  e.g. `хожаше` → 2sg/3sg imperfect, `неслъ` vs `несъ` separated by
  Number/Gender).
- CLI: `generate` accepts `--tense`, `--mood`, `--voice`, `--verb-form`;
  new `phrase --tense Perf|Plup [--person --number --gender]`; `paradigm`,
  `analyze`, `lexicon` and `info`/`--stats` cover verbs.
- Tests: 103 total (71 → 103): verb paradigm-table validation (with corruption
  cases), present/past-system/participle examples for each class, irregulars,
  reflexives (`ся`), periphrastic perfect/pluperfect, verb analysis provenance,
  and CLI verb generation/paradigm/phrase/analyse tests.
- Docs: `docs/design.md` M2 status, verb model, rule 8 (provenance and
  OCS-vs-East-Slavic spellings) and M2 data outcome; `grammar/README.md`
  verb-table formats; `docs/references.md` verb sources; `README.md` and
  Chinese summary; release notes `docs/releases/v0.2.0.md` with the
  per-class coverage table.

### Data provenance
- `WIKT-ORV` (English Wiktionary `orv-conj` conjugation templates): 29 of the
  129 verb lemmas (24 regular + 5 irregular) and all 199 explicit irregular
  forms. Rendered conjugation tables for all 29 template-backed verbs were
  compared against the engine on the 36 core slots (1 028 slot comparisons):
  828 (80.5 %) reproduce the template's primary variant, 12 verbs match on all
  36 slots, and the 17 others differ on 200 slots only in the systematic ways
  listed in `docs/design.md` rule 8 (contracted East Slavic imperfect and
  present-stem imperfect of i- and ну-stems 153, dual 3rd `-ета` variant
  ordering 13, `чьсти` template quirks 11, `-тъ`→`-ть` 10, hushing `я`→`а` 6,
  3pl aorist `-шя`→`-ша` 4, jotated `ѥ/ѭ`→`е/ю` 2, `двигнути` past active
  participle 1).
- `IVANOV-1990`: regular class assignment for the other 100 verb lemmas and
  all 194 verb paradigm rows plus the 9 alternation rules marked so. Rule and
  class assignments are curated; see `docs/design.md` rule 8 and Notes.
- Corpus total after M2: 13 536 generated forms / 7 558 surface forms (6 077
  verb forms, 4 503 distinct verb surface forms; 7 459 nominal forms unchanged
  from M1).

### Fixed / Changed
- `jot` now maps `я→а` as well as `ю→у` after hushings (`учать`, `уча`).
- `iv_3` no longer palatalises the stem (`ходя`, `учать`); i-conjugation 3pl
  and present active participle are stem + `ять`/`я`.
- `verb-2` stems end in `н` (`двигн-`), giving `двигну`, `двигнеши`,
  `двигнуть`, `двигни`; `nu_ppp` drops `-н-` before `-енъ` (`движенъ`).
- `periphrastic()` returns the phrase string (`"неслъ есмь"`), not a tuple.
- `lexicon.py` rejects `lpart` stem outside `lpart.tsv`; verb tables validate
  one primary row per slot, rule ids, sources, stem presence for regular verbs,
  explicit forms only for `irr` verbs.

### Known limits
- No treebank evaluation yet (M3); PyPI publication is planned for M3.
- Stem-internal weak-yer deletion (Havlík's law) still not modelled (M4), so
  lemmas needing it remain excluded.
- Accentuation, analytic passive, conditional mood and secondary
  infinitive-derived forms beyond tabulated ones are not modelled; verb
  lemmas are a curated core (129), not a full dictionary.
- Wiktionary `orv-conj` renders OCS-ish spellings; `oldrus` emits Old Russian
  East Slavic contracted spellings and present-stem i/ну imperfect — documented
  systematic divergence (rule 8).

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
