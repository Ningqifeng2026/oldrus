# oldrus — design record

- Status: **M1** (nominal engine), `oldrus` 0.1.0, 2026-12-23; M0 (skeleton) 0.0.1 done 2026-12-23
- Related: [`research/prior-art.md`](research/prior-art.md), [`references.md`](references.md)
- This is a living document; each milestone updates the relevant sections.

## 1. What and why

`oldrus` is a declarative morphology engine for **Old Russian (11th–14th c.)**:
it generates inflected forms from a lemma + features, and analyses forms back
to lemma + features, from an explicit, cited paradigm inventory. It is built
as a portfolio-grade open-source tool: small, readable, pip-installable, MIT.

Positioning:

- **Transparent**: every ending and alternation row carries a bibliographic
  `source`; generation is deterministic, no model weights, no training data,
  runs anywhere Python runs.
- **Complement, not competitor**: neural taggers for historical Slavic exist
  but depend on corpora, licences and opaque weights. `oldrus` targets
  explainability, offline use, teachability and a citable rule inventory.
  We do **not** claim better accuracy than neural taggers.
- **Accountable**: evaluated against an existing open treebank (UD Old East
  Slavic Birchbark), with data downloaded by script and never bundled.
- **Formally sharpened in one place**: the yer-fall fragment (Havlík's law)
  gets a machine-checked Lean 4 model at M4 — a small, honest formal core,
  not a claim that the whole engine is verified.

## 2. Scope

**In scope (11th–14th c., including the Old Novgorod dialect):**

- Nouns: o/jo stems (hard/soft, masc/neut), a/ja stems, i-stems, u-stems,
  consonant stems (n, s, r, t, and ū-stems where attested).
- Adjectives: nominal (short) and pronominal (long) declension; comparatives.
- Pronouns: personal, demonstrative (сь, тъ, онъ), interrogative/relative,
  possessive; dual forms.
- Numerals: 1–4 as inflected words; 5+ as noun-like.
- Verbs: present (thematic and athematic), imperative, aorist (asigmatic,
  old/new sigmatic), imperfect, l-participle / perfect / pluperfect,
  participles (present/past active and passive), infinitive, dual.
- Phonology as stem alternations: first/second palatalisations, jotation,
  velar softening, yer alternation in stems; **yer fall (Havlík's law)** as an
  optional late-orthography layer from M4.

**Out of scope:**

- Syntax, word order, semantics, dialect geography beyond an optional tag.
- Middle Russian / 15th c.+ (that is what UD RNC and TOROT cover).
- Old Church Slavonic (OCS is used only as a contrast in citations).
- Accent paradigms and reconstructed stress as generated output: stress is
  optional metadata only where a source provides it (accentology is a
  research field of its own; Zaliznyak's Old Novgorod accent paradigms are
  noted for a possible later milestone, not promised).

## 3. Orthographic conventions

- **Canonical alphabet** (as implemented in `orthography.ALPHABET`): lowercase
  Cyrillic `а б в г д е ж з и к л м н о п р с т у ф х ц ч ш щ ъ ы ь ѣ ю я`
  — i.e. the early layer keeps yers and `ѣ`, while the historical vowel
  letters of the sources are transcribed to their conventional East Slavic
  equivalents (`ѧ/ѩ/ꙗ → я`, `ѫ → у`, `ꙑ → ы`, `оу → у`, `і/ї → и`). No
  capitals, no stress marks, no `ѳ/ѵ`, no titlo, no Latin homoglyphs.
- **Unicode**: NFC everywhere; combining acute `U+0301` only as optional
  input stress marking (never stored in a table form).
- **Two phonological layers**:
  - `early` (M1, default): yers written as in early manuscripts
    (`вълкъ`, `дьнь`, `отьць`).
  - `late` (M4): Havlík's law applied — weak yers dropped, strong `ъ → о`,
    `ь → е` (`волк`, `день`, `отець/отец` — exact outputs fixed by the
    formal model and cited). Selected with `layer="late"`.
- **Stress**: generated citation forms are unaccented; `stress_index(text)`
  returns the 1-based index of a stressed vowel (a base character followed
  by `U+0301`) — the same convention as `yasno-corpus` `lexicon.tsv`.
  Analysis strips stress marks (reported as a fold). No stress is invented.
- **Normalisation for analysis (lossy, documented, implemented in
  `orthography.normalize`)**: input is NFC-normalised, stress marks stripped,
  trimmed, lower-cased, then folded in this order: `оу→у` (digraph), `ꙗ→я`,
  `ѧ→я`, `ѩ→я`, `ѭ→ю`, `ѫ→у`, `ꙑ→ы`, `і→и`, `ї→и`, `ѥ→е`. Each applied
  fold is reported per analysis (`Normalized.folds`, CLI note `word -> form
  (...)`). Yer confusions (`ъ/ь`) are **not** folded; variant letters in the
  tables are never used. Normalisation is data, with sources, and tested.
- **Lemma spelling** in the lexicon is the early-layer citation form
  (nom. sg. / infinitive). UD treebanks use their own normalisation; the
  evaluation layer (M3) maps lemmas through an explicit, documented table
  and drops nothing silently.

## 4. Feature model (UD-aligned)

Implemented in `src/oldrus/features.py` (M0, extended M1). Values follow UD
FEATS where a counterpart exists, so output maps 1:1 onto gold annotations:

| UD key | Values | Note |
| --- | --- | --- |
| `Case` | `Nom Acc Gen Dat Ins Loc Voc` | Voc for masculine o-stems; Loc for `-ѣ/-у` types |
| `Number` | `Sing Dual Plur` | Dual is obligatory in Old Russian paradigms |
| `Gender` | `Masc Fem Neut` | |
| `Definite` | `Ind Def` | added M1: nominal (short) vs pronominal (long) adjective; also distinguishes the adjectival rows of `онъ` |
| `Person` | `1 2 3` | verbs, pronouns |
| `Tense` | `Pres Past Aor Impf Perf Plup` | `Past` for the l-participle; `Aor`/`Impf` simple pasts |
| `Mood` | `Ind Imp` | conditional is `Cnd`-like via auxiliary; postponed |
| `Voice` | `Act Pass` | participles |
| `Aspect` | `Imp Perf` | on verbs (lexical property in the lemma table) |
| `VerbForm` | `Fin Inf Part Conv` | `Conv` only if a converb is added |
| `Degree` | `Pos Cmp Sup` | adjectives/adverbs; comparatives in M1 |

`Morph` also carries `to_slot()` / `from_slot()` for grammar-table slot
strings and a partial-match helper. POS is a separate field on the lemma
record (`oldrus.lexicon.Entry.pos`), with values `NOUN ADJ PRON NUM` in M1
(verbs join in M2) and a documented mapping to UD UPOS in M3.
`Morph.to_ud()` omits unset features. Deviations from UD (e.g. how UD treats
the l-participle) are documented in the M3 evaluation report, not glossed
over.

## 5. Executable grammar format

Implemented in M1; exact columns, semantics and validation are documented in
[`../grammar/README.md`](../grammar/README.md). Layout:

- `grammar/lemmas.tsv` — one row per lexeme:
  `lemma  pos  paradigm  gender  aspect  gloss_en  gloss_zh  source  notes`
  (`gender` is filled for NOUN only; `aspect` reserved for M2; `paradigm` is
  `pron` for table-declined pronouns/numerals).
- `grammar/paradigms/<class>.tsv` — one row per slot:
  `slot  ending  rule  primary  source`
  where `slot` is a UD-style feature string (`Case=Nom|Number=Sing`,
  adjectives `Case=Nom|Number=Sing|Gender=Masc|Definite=Ind`), `rule` names an
  optional stem alternation from `alternations.tsv`, and `primary` marks the
  canonical row of a slot (`0` = attested secondary variant).
- `grammar/pronouns.tsv` — explicit forms for closed classes:
  `lemma  pos  slot  form  primary  source`.
- `grammar/alternations.tsv` — `rule_id  operator  pattern  description  source`.
  M1 has five rule ids, each implemented as operator `(stem, ending) -> (stem,
  ending)` in `src/oldrus/phonology.py` with a provenance docstring: `velar1`,
  `velar2`, `jo_other`, `jo_voc`, `ja_hush`; the empty `rule` cell is identity.

Design rules (status in M1):

1. **Every row cites** a key from `docs/references.md`; the loader rejects
   unknown or empty source keys, and a test checks every key used is documented
   (`SOURCE_KEYS = {WIKT-ORV, IVANOV-1990, ZALIZNYAK-2004}`; the first two are
   used in M1). ✅
2. **Paradigm = stem class + ending set + conditional operators.** The Python
   side implements the operators with a docstring citation each; the data side
   says *which* lexemes take *which* endings. ✅
3. **One generation result**: generation has no randomness and no ranking.
   Analysis returns every candidate (syncretism, e.g. `вълкъ` = Nom.Sg/Acc.Sg/
   Gen.Pl) with provenance; no probabilistic ranking. ✅
4. **Round-trip invariant** (property test): for every generated form,
   `analyze(form)` contains the (lemma, features, form, primary, source, rule)
   tuple that produced it. ✅ — exercised over all 7 459 generated forms.
5. **Completeness test**: every paradigm slot is reachable exactly as the
   table declares, each slot has exactly one primary row, and a paradigm is
   loaded only if its base row regenerates every lemma's dictionary form. ✅
   (M1 tables cover 7 cases × 3 numbers; vocative exists where the source
   paradigm gives it.)
6. **Stress** is optional and never stored in a form (M1: `stress_index` only
   reads learner input). ✅
7. **Yer deletion inside the stem is M4**; M1 keeps a fixed stem and excludes
   lemmas such as `пѣвець` whose obliques drop a weak yer. Documented as a
   known limit, not hidden.

M1 data outcome: 16 paradigm files (14 nominal + 2 adjectival), 513 paradigm
rows, 741 pronoun/numeral rows, 242 lemmas (206 NOUN, 21 ADJ, 11 PRON, 4 NUM),
7 459 generated forms (3 067 distinct surface forms). All 64 Wiktionary-sourced
noun/adjective lemmas (1 692 slots) were cross-checked against the rendered
Wiktionary tables during data preparation with 0 mismatches (dev script, not
shipped); the remaining lemmas carry the regular-class source `IVANOV-1990`.

## 6. Public API and CLI (implemented in M1)

```python
from oldrus import analyze, generate, generate_all, Morph, Case, Number

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # "вълцѣ"
generate("вълкъ", case=Case.LOC, number=Number.SING)           # "вълцѣ" (keywords)
generate("вълкъ", {"Case": "Loc", "Number": "Sing"})            # UD mapping
generate_all("домъ", case=Case.DAT, number=Number.SING)        # [Form(домови, primary), Form(дому, secondary)]
analyze("вълцѣ")   # [Form(lemma="вълкъ", pos="NOUN", features=Morph(...), paradigm="o-m", rule="velar2", source="WIKT-ORV")]
analyze_with_normalization("вълкоу")  # (Normalized(form="вълку", folds=(...)), [Form, ...])
load_lexicon()     # cached Lexicon; Lexicon.load(path) for an explicit grammar directory
```

`generate` raises `GenerationError` (unknown lemma/feature/value, feature not
applicable, no matching form, ambiguous query with a hint of the features to
add); `analyze` returns a deterministic list, `primary` rows first, possibly
empty. CLI (stable from v0.1.0):

```
oldrus analyze WORD... [--json]
oldrus generate LEMMA [--case C --number N --gender G --definite D --person P] [--all] [--json]
oldrus paradigm LEMMA [--number N] [--json]
oldrus lexicon [--stats] [--json]
oldrus features [--demo]
oldrus info
oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark [--json]   # M3
```

All M1 examples above are exercised by `tests/test_generate_analyze.py` and
`tests/test_cli.py` (v0.1.0, 71 tests green). `oldrus info` and
`oldrus features [--demo]` existed at M0; the four nominal commands are M1.

## 7. Code layout

```
oldrus/
├─ grammar/            declarative tables (CC BY 4.0 data)
├─ src/oldrus/
│  ├─ __init__.py      public API (M0; exports extended M1)
│  ├─ features.py      M0  UD-aligned feature model (+Definite in M1)
│  ├─ orthography.py   ✅M1  normalisation folds, stress helpers, alphabet
│  ├─ phonology.py     ✅M1  alternation operators (velar1/velar2/jo_other/jo_voc/ja_hush); yer_fall M4
│  ├─ lexicon.py       ✅M1  table loading, structural validation, Form/Entry records, index
│  ├─ nominal.py       ✅M1  stem recovery and form inventory (nouns, adjectives, pronouns, numerals)
│  ├─ verbal.py        M2  verbs and verbals
│  ├─ generate.py      ✅M1  generation pipeline (+GenerationError, generate_all)
│  ├─ analyze.py       ✅M1  analysis pipeline (normalisation + index), analyze_with_normalization
│  ├─ evaluate.py      M3  UD mapping and metrics
│  ├─ cli.py           M0+M1  analyze/generate/paradigm/lexicon + info/features
│  └─ __main__.py
├─ lean/               M4  Lean 4 project (lakefile.lean, OldRus/Havlik.lean)
├─ scripts/            M3  fetch_eval.py (downloads UD data; nothing bundled)
├─ tests/              M0–M1  5 files, 71 tests
└─ docs/
   ├─ design.md
   ├─ references.md
   ├─ research/prior-art.md
   └─ releases/        per-release notes (v0.0.1.md, v0.1.0.md)
```

Licensing: code (`src/`, `scripts/`, `tests/`) is MIT. Grammar tables
(`grammar/`) and documentation (`docs/`, `README.md`) are CC BY 4.0.
Third-party evaluation data is never committed (`eval_data/` is git-ignored)
and keeps its own licence.

## 8. Evaluation protocol (M3)

- **Primary data**: `UD_Old_East_Slavic-Birchbark` (CC BY-SA 4.0). A fetch
  script downloads the upstream treebank into `eval_data/`, records the
  upstream commit/checksum, and nothing from it is committed or redistributed.
  We report aggregate metrics and our own predictions only where their
  licence permits; annotation-derived material stays under CC BY-SA 4.0.
- **Local-only sanity**: TOROT and PROIEL are CC BY-NC-SA 4.0 — used for
  local non-commercial checks only, never bundled, never part of a
  commercial or hosted offering.
- **Metrics** (token-level, on gold tokens):
  - coverage: share of tokens whose gold lemma is in the core lexicon;
  - analysis: gold lemma+FEATS found among candidates (recall@all) and
    ranking-independent precision of the candidate set;
  - generation on gold (lemma, FEATS) pairs: % whose generated form equals
    the gold FORM; broken down by POS, case, number, declension class;
  - FEATS micro-F1 restricted to covered tokens, with the UD mapping documented.
- **Stratification**: by period (11th–12th vs 13th–14th c.), by find-site
  group, by POS/class; error categories (stem class missing, alternation
  error, syncretism, orthographic variant, lexicon gap).
- **No SOTA claims** without a comparable oracle-lemma split and identical
  data; published numbers of other systems are cited with their own caveats.
- **Limitations stated up front**: birchbark letters are one genre and
  skewed to Old Novgorod; results are not claimed for bookish texts,
  chronicles, or later East Slavic.

## 9. Lean 4 verification plan (M4)

Target fragment: **Havlík's law** (yer fall and vocalisation) as an abstract
rewrite on a list of segments.

Sketch:

- `inductive Seg | full (c : Vowel) | yer (c : Yer) | cons ...` or a simpler
  alphabet with `isYer : Char → Bool`.
- Define **strong/weak** position from the right edge (a yer is strong iff
  the next syllable contains a weak yer; the final yer is weak; a yer before
  a full vowel or word end is weak).
- `havlik : List Seg → List Seg` — drop weak yers, map strong `ъ → о`,
  `ь → е`.
- Target theorems (only what is actually proved gets claimed in the release):
  - `havlik (havlik w) = havlik w` (output has no yers);
  - the classification is deterministic and local from the right;
  - simple closed-form results for pure yer runs (alternation pattern).
- **Extraction of golden vectors**: `#eval` writes JSON vectors; a Python
  differential test asserts `oldrus.phonology.yer_fall` agrees on all vectors.
- **Honest claim**: the theorem is about the Lean model of the rule on
  segment lists. It does not prove the Python implementation correct, nor
  that the rule as stated covers dialectal and chronological variation of
  yer treatment. The Python↔Lean link is differential testing plus a shared
  explicit transliteration of the algorithm.
- Toolchain: Lean 4 via `elan`; CI job added at M4 (action name and version
  verified then). If CI cannot run Lean reliably, a local build script is
  provided and the release notes say so.

## 10. Milestones

| # | Version | Scope | Acceptance criteria |
| --- | --- | --- | --- |
| M0 ✅ | 0.0.1 | Skeleton: design record, prior-art survey, feature model, CLI stub, CI | Tests + CI green; docs committed (done 2026-12-23) |
| M1 ✅ | 0.1.0 | Nominal engine: nouns, adjectives, pronouns, numerals 1–4; core lexicon (242 lemmas); `analyze`/`generate`/`paradigm`/`lexicon` CLI; table validation; round-trip property tests | 71 tests green; every table row sourced; README usage examples work; release notes (done 2026-12-23) |
| M2 | 0.2.0 | Verbal engine: present, imperative, aorist, imperfect, l-participle/perfect/pluperfect, participles, dual; athematic verbs; ~100 verb lemmas; aspect pairs | Same gates + paradigm coverage table; release notes |
| M3 | 0.3.0 | Evaluation on UD Birchbark (fetch script, report with coverage/accuracy/error analysis); PyPI publication; exports (JSON/TSV for downstream tools) | Reproducible `oldrus eval`; report committed under `docs/`; PyPI install works; release notes |
| M4 | 0.4.0 | Lean 4 Havlík model + golden vectors + Python `late` layer + differential tests + Lean CI | Theorems listed in §9 either proved or explicitly dropped; differential tests green; release notes |

## 11. Risks and open questions

- **Coverage vs. lexicon size**: a small core lexicon will give low recall on
  raw birchbark tokens. Mitigation: report coverage explicitly and add an
  open-vocabulary stem/ending fallback (precision-first, flagged as such).
- **Ambiguity**: Old Russian syncretism is heavy; returning all candidates
  is correct but not directly comparable to taggers. Evaluation reports both
  candidate-set metrics and gold-lemma-conditioned generation accuracy.
- **Orthographic variation**: normalisation can hide errors; every fold is
  listed and reported per analysis.
- **Licences**: UD Birchbark CC BY-SA 4.0 (attribution + share-alike for
  derived annotation material); TOROT/PROIEL NC; site corpora
  (`gramoty.ru`, `manuscripts.ru`, RNC) are not redistributable; see
  `research/prior-art.md`.
- **Bibliographic precision**: page references in `references.md` marked `†`
  need checking against library copies before a print submission; grammar
  tables cite by key only.
- **Scope creep**: verbs are large (M2 may be split into two releases if the
  paradigm tables grow beyond what can be sourced and tested carefully).
- **Lean CI**: elan/action availability must be checked at M4; the release
  notes will state exactly what was machine-checked and where.
