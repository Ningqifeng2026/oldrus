# oldrus — design record

- Status: **M0** (skeleton), `oldrus` 0.0.1, 2026-12-23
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

- **Canonical alphabet**: Cyrillic lowercase; special letters preserved:
  `ѣ ъ ь ѧ ѫ ѩ ѭ ѿ` (plus ordinary vowels/consonants; no titlo, no
  abbreviations, no `ѳ/ѵ` in the core lexicon).
- **Unicode**: NFC everywhere; no Latin homoglyphs; combination acute
  `U+0301` only as stress marking.
- **Two phonological layers**:
  - `early` (M1, default): yers written as in early manuscripts
    (`вълкъ`, `дьнь`, `отьць`).
  - `late` (M4): Havlík's law applied — weak yers dropped, strong `ъ → о`,
    `ь → е` (`волк`, `день`, `отець/отец` — exact outputs fixed by the
    formal model and cited). Selected with `layer="late"`.
- **Stress**: generated citation forms are unaccented. Optional `stress`
  field = 1-based code-point index of the stressed vowel in the NFC form
  (same convention as `yasno-corpus` `lexicon.tsv`). No stress is invented.
- **Normalisation for analysis (lossy, documented)**: input is lower-cased
  and NFC-normalised; an explicit mapping table (`orthography.py`) folds
  common scribal variants (`оу→оу`, `ꙗ→ѧ` where appropriate, `і/и`, `ъ/ь`
  confusions are **not** folded) and the applied mappings are reported in
  analysis output. Normalisation is data, with sources, and tested.
- **Lemma spelling** in the lexicon is the early-layer citation form
  (nom. sg. / infinitive). UD treebanks use their own normalisation; the
  evaluation layer (M3) maps lemmas through an explicit, documented table
  and drops nothing silently.

## 4. Feature model (UD-aligned)

Implemented in `src/oldrus/features.py` (M0). Values follow UD FEATS where a
counterpart exists, so output maps 1:1 onto gold annotations:

| UD key | Values | Note |
| --- | --- | --- |
| `Case` | `Nom Acc Gen Dat Ins Loc Voc` | Voc for masculine o-stems; Loc for `-ѣ/-у` types |
| `Number` | `Sing Dual Plur` | Dual is obligatory in Old Russian paradigms |
| `Gender` | `Masc Fem Neut` | |
| `Person` | `1 2 3` | verbs, pronouns |
| `Tense` | `Pres Past Aor Impf Perf Plup` | `Past` for the l-participle; `Aor`/`Impf` simple pasts |
| `Mood` | `Ind Imp` | conditional is `Cnd`-like via auxiliary; postponed |
| `Voice` | `Act Pass` | participles |
| `Aspect` | `Imp Perf` | on verbs (lexical property in the lemma table) |
| `VerbForm` | `Fin Inf Part Conv` | `Conv` only if a converb is added |
| `Degree` | `Pos Cmp Sup` | adjectives/adverbs; comparatives in M1 |

POS is a separate field on the lemma record (planned `oldrus.lexicon` in M1),
with a documented mapping to UD UPOS. `Morph.to_ud()` omits unset features.
Deviations from UD (e.g. how UD treats the l-participle) are documented in
the M3 evaluation report, not glossed over.

## 5. Executable grammar format

Planned layout (M1; see `grammar/README.md`):

- `grammar/lemmas.tsv` — one row per lexeme:
  `lemma  pos  paradigm  gender  aspect  gloss_en  gloss_zh  source  notes`
- `grammar/paradigms/<class>.tsv` — one row per slot:
  `slot  ending  rule  source`
  where `slot` is a UD-style feature string (`Case=Nom|Number=Sing`) and
  `rule` names an optional stem alternation from `alternations.tsv`.
- `grammar/alternations.tsv` — `rule_id  operator  from  to  condition  source`.

Design rules:

1. **Every row cites** a key from `docs/references.md`; tests reject unknown
   or empty sources.
2. **Paradigm = stem class + ending set + ordered rules.** The Python side
   implements the rule operators (e.g. `velar_palatalization`, `jotation`)
   with a docstring citation each; the data side says *which* lexemes take
   *which* endings.
3. **One generation result**: generation has no randomness and no ranking.
   Analysis may return several candidates (syncretism, e.g. Nom.sg = Acc.sg
   of o-stems) and must list them all; no probabilistic ranking until a
   backed-off model has something real to rank on.
4. **Round-trip invariant** (property test, M1): for every generated form,
   `analyze(form)` contains the (lemma, features) that produced it.
5. **Completeness test**: every paradigm × legal slot is reachable; missing
   cells are explicit (`—` + note), never silently absent.
6. **Stress** is optional and stored separately (never as an implicit
   property of a spelling).

## 6. Public API and CLI (planned)

```python
from oldrus import analyze, generate, Morph, Case, Number

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # "вълцѣ"
analyze("вълцѣ")   # [Analysis(lemma="вълкъ", pos="N", features=Morph(...), source=...), ...]
```

Planned CLI (stable by v0.1.0):

```
oldrus analyze WORD... [--json]
oldrus generate LEMMA [--case Nom --number Sing ...] [--json]
oldrus paradigm LEMMA
oldrus lexicon --stats
oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark [--json]   # M3
```

At M0 only `oldrus info`, `oldrus features [--demo]`, `--version` exist.
Examples in this document are illustrative of the target behaviour (M1) and
are not tested yet.

## 7. Code layout

```
oldrus/
├─ grammar/            declarative tables (CC BY 4.0 data)
├─ src/oldrus/
│  ├─ features.py      M0  UD-aligned feature model
│  ├─ orthography.py   M1  normalisation, stress helpers
│  ├─ phonology.py     M1/M4  alternation operators, yer fall
│  ├─ lexicon.py       M1  load/validate grammar tables
│  ├─ nominal.py       M1  nouns, adjectives, pronouns, numerals
│  ├─ verbal.py        M2  verbs and verbals
│  ├─ generate.py      M1  generation pipeline
│  ├─ analyze.py       M1  analysis pipeline
│  ├─ evaluate.py      M3  UD mapping and metrics
│  ├─ cli.py           M0+ CLI
│  └─ __main__.py
├─ lean/               M4  Lean 4 project (lakefile.lean, OldRus/Havlik.lean)
├─ scripts/            M3  fetch_eval.py (downloads UD data; nothing bundled)
├─ tests/
└─ docs/
   ├─ design.md
   ├─ references.md
   ├─ research/prior-art.md
   └─ releases/        per-release notes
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
| M0 | 0.0.1 | Skeleton: design record, prior-art survey, feature model, CLI stub, CI | Tests + CI green; docs committed (done) |
| M1 | 0.1.0 | Nominal engine: nouns, adjectives, pronouns, numerals 1–4; core lexicon (~200 lemmas); `analyze`/`generate`/`paradigm`/`lexicon` CLI; table validation; round-trip property tests | All tests green; every table row sourced; README usage examples work; release notes |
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
