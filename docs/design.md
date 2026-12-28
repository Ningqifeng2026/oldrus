# oldrus — design record

- Status: **M4** (phonological layers: Havlík's law + Lean 4 model),
  `oldrus` 0.4.3, 2026-12-28; M3 (evaluation on UD Birchbark + exports)
  0.3.0, M2 (verbal engine) 0.2.0, M1 (nominal engine) 0.1.0 and M0
  (skeleton) 0.0.1 done 2026-12-23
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
  **M2 scope actually shipped**: regular classes I (`verb-1`, e-present
  consonant stems), II (`verb-2`, nǫ-stems), III (`verb-3t`, j-present vowel
  stems; `verb-3n`, same with past passive -нъ), IV (`verb-4`, i-stems);
  irregular `irr` verbs быти, ити, поити, речи, хотѣти from explicit sourced
  rows. Finites cover present (Ind + Imp, all persons, Sing/Dual/Plur),
  new sigmatic aorist, contracted imperfect, the 9-cell l-participle and
  periphrastic perfect/pluperfect (`verbal.periphrastic`); non-l participles
  are given in the citation form (short nom. sg. masc.) only — their
  adjectival declension is not part of M2; reflexive `ся` verbs work by
  suffixing `ся` to every form. The root/asigmatic aorist is present only
  where an irregular verb's explicit rows supply it, not as a regular paradigm.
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
    `ь → е` (`вълкъ → волк`, `дьнь → ден`, `отьць → отец`, `сълньце →
    солнце`; exact outputs fixed by the formal model in §9 and checked
    against it on 7 618 golden vectors). `ѣ` stays `ѣ` in this layer. Selected
    with `layer="late"` (`generate`/`generate_all`, CLI `--layer late`).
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

Implemented in `src/oldrus/features.py` (M0, extended M1; verb features
Tense/Mood/Voice/VerbForm/Aspect activated in M2). Values follow UD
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
record (`oldrus.lexicon.Entry.pos`), with values `NOUN ADJ PRON NUM VERB`
(verbs joined in M2) and a documented mapping to UD UPOS in M3. Verb
features actually emitted in M2: `Tense=Pres|Aor|Impf|Past`, `Mood=Ind|Imp`
(`Imp` only for imperative rows, which carry no Tense), `Voice=Act|Pass`
(participles), `VerbForm=Fin|Inf|Part`, `Person`/`Number` on finites,
`Number`/`Gender` on l-participles, `Aspect` on the lemma record (not repeated
on each form).
`Morph.to_ud()` omits unset features. Deviations from UD (e.g. how UD treats
the l-participle) are documented in the M3 evaluation report, not glossed
over.

## 5. Executable grammar format

Implemented in M1, extended for verbs in M2; exact columns, semantics and
validation are documented in [`../grammar/README.md`](../grammar/README.md).
Layout:

- `grammar/lemmas.tsv` — one row per nominal lexeme (242 in M2):
  `lemma  pos  paradigm  gender  aspect  gloss_en  gloss_zh  source  notes`
  (`gender` is filled for NOUN only; `aspect` is empty for all nominal rows —
  verbs live in `verbs.tsv`; `paradigm` is `pron` for table-declined
  pronouns/numerals).
- `grammar/verbs.tsv` — one row per verb lemma:
  `lemma  pos  paradigm  aspect  stem_past  stem_pres  stem_lpart  gloss_en  gloss_zh  source  notes`
  (regular verbs need `stem_past`; `stem_pres`/`stem_lpart` default to it;
  `irr` verbs leave `stem_past`/`stem_pres` empty, must give `stem_lpart` and
  must have explicit rows in `verb_forms.tsv`).
- `grammar/paradigms/<class>.tsv` — one row per slot:
  `slot  ending  rule  primary  source`
  where `slot` is a UD-style feature string (`Case=Nom|Number=Sing`,
  adjectives `Case=Nom|Number=Sing|Gender=Masc|Definite=Ind`), `rule` names an
  optional stem alternation from `alternations.tsv`, and `primary` marks the
  canonical row of a slot (`0` = attested secondary variant).
- `grammar/pronouns.tsv` — explicit forms for closed classes:
  `lemma  pos  slot  form  primary  source`.
- `grammar/verb_paradigms/<class>.tsv` — one row per verb slot:
  `slot  stem  ending  rule  primary  source`, `stem` ∈ `past|pres|lpart`
  (which stored stem the ending attaches to). `lpart.tsv` is shared by all
  verbs and must use stem `lpart` with the 9 Number×Gender l-participle slots.
  Classes: `verb-1` (e-present, нес-ти and consonant stems), `verb-2`
  (nǫ-stems, двигн-), `verb-3t` (j-present vowel stems, зна-ти, писа-ти,
  би-ти, вѣрова-ти), `verb-3n` (same with past passive -нъ, разумѣ-ти),
  `verb-4` (i-stems, ходи-ти, люби-ти).
- `grammar/verb_forms.tsv` — explicit forms for irregular verbs only
  (`irr`: быти, ити, поити, речи, хотѣти):
  `lemma  slot  form  primary  source`; l-participle rows are rejected here
  because they are generated from `stem_lpart`.
- `grammar/alternations.tsv` — `rule_id  operator  pattern  description  source`.
  M1 introduced five rule ids, M2 adds nine (14 total), each implemented as
  operator `(stem, ending) -> (stem, ending)` in `src/oldrus/phonology.py`
  with a provenance docstring:
  M1: `velar1`, `velar2`, `jo_other`, `jo_voc`, `ja_hush`;
  M2: `velar1_v` (first palatalisation before a front vowel),
  `ja_velar` (velar + imperfect -ях-), `jot` (j-present palatalisation and
  spelling of ю/я after hushings), `iv_1` (i-stem 1sg), `iv_3` (i-stem 3pl /
  pres. act. part. -я), `iv_impf` (i-stem imperfect from the present stem),
  `iv_ppp` (i-stem past passive -енъ), `yat_impf` (-ѣти imperfect stem ѣ→я),
  `nu_ppp` (-ну- past passive -енъ); the empty `rule` cell is identity.

Design rules (status in M2):

1. **Every row cites** a key from `docs/references.md`; the loader rejects
   unknown or empty source keys, and a test checks every key used is documented
   (`SOURCE_KEYS = {WIKT-ORV, IVANOV-1990, ZALIZNYAK-2004}`; the first two are
   used in M1/M2 rows). ✅
2. **Paradigm = stem class + ending set + conditional operators.** The Python
   side implements the operators with a docstring citation each; the data side
   says *which* lexemes take *which* endings. ✅
3. **One generation result**: generation has no randomness and no ranking.
   Analysis returns every candidate (syncretism, e.g. `вълкъ` = Nom.Sg/Acc.Sg/
   Gen.Pl) with provenance; no probabilistic ranking. ✅
4. **Round-trip invariant** (property test): for every generated form,
   `analyze(form)` contains the (lemma, features, form, primary, source, rule)
   tuple that produced it. ✅ — exercised over all 13 536 generated forms
   (7 558 distinct surface forms; 6 077 verb forms = 5 928 primary + 149
   secondary forms).
5. **Completeness test**: every paradigm slot is reachable exactly as the
   table declares, each slot has exactly one primary row, and a paradigm is
   loaded only if its base row regenerates every lemma's dictionary form. ✅
   (M1 tables cover 7 cases × 3 numbers; vocative exists where the source
   paradigm gives it. M2 regular verb tables give 46 slots / 47 forms each —
   36 finite/participial slots with one secondary imperfect 3pl `-хуть`,
   plus 9 l-participles and the infinitive; all 129 verbs are covered and the
   per-paradigm coverage table is in `docs/releases/v0.2.0.md`.)
6. **Stress** is optional and never stored in a form (M1: `stress_index` only
   reads learner input). ✅
7. **Yer deletion inside the stem is M4**; M1/M2 keep a fixed stem and exclude
   lemmas such as `пѣвець` whose obliques drop a weak yer (verbs `жещи`,
   `жеглъ` keep the full vowel without reduced-vowel gradation). Documented
   as a known limit, not hidden. ✅ (documented; remains open for M4)
8. **Verb rows obey the same provenance**: endings/alternations cite
   `IVANOV-1990` per row (TableError on unknown source); irregular forms from
   Wiktionary templates cite `WIKT-ORV`. Where the Wiktionary `orv-conj`
   template renders OCS-style spellings (`-тъ`, `-шѧ`, uncontracted
   `-аахъ/-ѣахъ`) or a simplified i-stem imperfect (`-ихъ`), `oldrus` emits
   the Old Russian contracted / East Slavic spelling (`-ть`, `-ша`, `-ахъ/яхъ`,
   `хожаше`) and the row-level notes say so. ✅

M1 data outcome: 16 paradigm files (14 nominal + 2 adjectival), 513 paradigm
rows, 741 pronoun/numeral rows, 242 lemmas (206 NOUN, 21 ADJ, 11 PRON, 4 NUM),
7 459 generated forms (3 067 distinct surface forms). All 64 Wiktionary-sourced
noun/adjective lemmas (1 692 slots) were cross-checked against the rendered
Wiktionary tables during data preparation with 0 mismatches (dev script, not
shipped); the remaining lemmas carry the regular-class source `IVANOV-1990`.

M2 data outcome: 129 verbs (23 `verb-1`, 11 `verb-2`, 44 `verb-3t`,
1 `verb-3n`, 45 `verb-4`, 5 `irr`), 6 verb paradigm files / 194 rows (36
primary + 1 secondary per regular class; 9 l-participle rows), 199 explicit
irregular rows, 14 alternation rules; 371 lemmas total, 13 536 generated
forms (7 558 surface forms; 6 077 verb forms — 5 849 generated from
`IVANOV-1990` paradigm rows + 228 explicit `WIKT-ORV` irregular forms,
4 503 distinct verb surface forms; the 7 459 nominal forms are unchanged
from M1). Wiktionary `orv-conj` rendered tables were extracted for 61 Old
East Slavic verb pages during data preparation; all 29 template-backed
verbs in `verbs.tsv` (24 regular + 5 irregular) have a rendered table, and
their 36 core slots (finite present/aorist/imperfect, imperative incl.
cohortative, 4 participles) were compared against it (1 028 slot
comparisons): 828 (80.5 %) reproduce the template's primary variant,
12 verbs (7 regular + 5 irregular) match all 36 slots, and the remaining 17
differ on 200 slots only in the systematic ways listed in rule 8 or on
individual template quirks recorded in the `notes` column. Breakdown of
the 200 differing slots: 153 imperfect (template OCS uncontracted
`-аахъ/-ѣахъ` and past-stem imperfect for i- and ну-stems vs Old Russian
contracted present-stem `-ахъ/-яхъ`), 13 present/aorist 3rd-dual (template
lists the `-ете` variant before `-ета`; `oldrus` emits `-ета`, the
template's second variant), 11 `чьсти` (template omits the aorist
connecting `-о-`: `чьтхъ` vs `чьтохъ`), 10 final `-тъ` → `-ть`, 6 hushing
spelling `я` → `а` (`волочать`, `съгрѣшать`), 4 aorist 3pl `-шя` → `-ша`,
2 jotated `ѥ/ѭ` → `е/ю` (`крыеть`, `крыють`), 1 `двигнути` past active
participle (`двигнувъ` vs template `двигнъ`).

## 6. Public API and CLI (implemented in M1, extended in M2, M3 and M4)

```python
from oldrus import (analyze, generate, generate_all, Morph, Case, Number,
                    Tense, Person, Mood, Voice, VerbForm, Gender, periphrastic)

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # "вълцѣ"
generate("вълкъ", case=Case.LOC, number=Number.SING)           # "вълцѣ" (keywords)
generate("вълкъ", {"Case": "Loc", "Number": "Sing"})            # UD mapping
generate_all("домъ", case=Case.DAT, number=Number.SING)        # [Form(домови, primary), Form(дому, secondary)]
analyze("вълцѣ")   # [Form(lemma="вълкъ", pos="NOUN", features=Morph(...), paradigm="o-m", rule="velar2", source="WIKT-ORV")]
analyze_with_normalization("вълкоу")  # (Normalized(form="вълку", folds=(...)), [Form, ...])
load_lexicon()     # cached Lexicon; Lexicon.load(path) for an explicit grammar directory
# M2
generate("нести", tense=Tense.PRES, person=Person.THIRD,
         number=Number.PLUR, mood=Mood.IND, verb_form=VerbForm.FIN)  # "несуть"
generate("ходити", tense=Tense.IMPF, person=Person.THIRD,
         number=Number.SING, mood=Mood.IND)                           # "хожаше"
periphrastic("нести", "Perf", 1, "Sing", "Masc")   # "неслъ есмь"
periphrastic("нести", "Plup", 3, "Plur", "Fem")    # "неслы бѣаша"
# M3
from oldrus import evaluate, format_report, export_json, export_tsv_forms
report = evaluate("eval_data/UD_Old_East_Slavic-Birchbark")   # dict, JSON-serialisable
print(format_report(report))                                  # human summary
export_json()                                                 # {"format": "oldrus-export/1", "entries": [...]}
export_tsv_forms(pos=["VERB"])                                # TSV text
# M4
from oldrus import yer_fall, apply_layer, LAYERS
yer_fall("вълкъ")                                             # "волк"  (Havlík's law)
yer_fall("дьнь")                                              # "ден"
yer_fall("отьць")                                             # "отец"
generate("вълкъ", case=Case.NOM, number=Number.SING, layer="late")   # "волк"
generate_all("вълкъ", case=Case.NOM, layer="late")            # [Form(влка), Form(влци), Form(волк)]
apply_layer("вълкъ", "late")                                  # "волк"; "early" is the identity
```

`generate` raises `GenerationError` (unknown lemma/feature/value, feature not
applicable, no matching form, ambiguous query with a hint of the features to
add); `analyze` returns a deterministic list, `primary` rows first, possibly
empty. `periphrastic` returns the phrase string and raises `KeyError` for an
unknown lemma / `ValueError` for a tense other than `Perf`/`Plup`. `layer`
is `"early"` (default: the tables' orthography, yers written) or `"late"`
(Havlík's law applied to the generated form); anything else raises
`ValueError`. CLI (M1 commands stable; M2 adds the verb flags and `phrase`;
M3 adds `eval`/`export`; M4 adds `--layer early|late` to `generate` and
`paradigm`):

```
oldrus analyze WORD... [--json]
oldrus generate LEMMA [--case C --number N --gender G --definite D --person P
                       --tense T --mood M --voice V --verb-form F]
                      [--layer early|late] [--all] [--json]          # --layer M4
oldrus phrase LEMMA --tense Perf|Plup [--person P --number N --gender G] [--json]
oldrus paradigm LEMMA [--number N] [--layer early|late] [--json]     # --layer M4
oldrus lexicon [--stats] [--json]
oldrus features [--demo]
oldrus info
oldrus eval [--data DIR] [--split train|dev|test]... [--examples N] [--json] [--out FILE]   # M3
oldrus export [--format json|tsv] [--table forms|lemmas] [--pos POS] [--lemma LEMMA] [--out FILE]   # M3
```

All examples above are exercised by `tests/test_generate_analyze.py` and
`tests/test_cli.py` (v0.4.3, 153 tests green). `oldrus info` and
`oldrus features [--demo]` existed at M0; nominal commands M1; verb flags,
`phrase` and verb-aware `paradigm`/`analyze`/`lexicon`/`info` M2; `eval` and
`export` M3; `--layer` M4.

## 7. Code layout

```
oldrus/
├─ grammar/            declarative tables (CC BY 4.0 data)
├─ src/oldrus/
│  ├─ __init__.py      public API (M0; exports extended M1, M2: periphrastic)
│  ├─ features.py      M0  UD-aligned feature model (+Definite in M1; verb features M0/M2)
│  ├─ orthography.py   ✅M1  normalisation folds, stress helpers, alphabet
│  ├─ phonology.py     ✅M1+M2  alternation operators (5 nominal + 9 verbal); ✅M4 yer_fall / apply_layer (layers)
│  ├─ lexicon.py       ✅M1+M2  table loading, structural validation, Form/Entry records, index
│  ├─ nominal.py       ✅M1  stem recovery and form inventory (nouns, adjectives, pronouns, numerals)
│  ├─ verbal.py        ✅M2  verb stems/forms, l-participle, periphrastic perfect/pluperfect
│  ├─ generate.py      ✅M1+M2  generation pipeline (+GenerationError, generate_all)
│  ├─ analyze.py       ✅M1+M2  analysis pipeline (normalisation + index), analyze_with_normalization
│  ├─ evaluate.py      ✅M3  UD CoNLL-U reader, UD→engine mapping, metrics, error analysis
│  ├─ export.py        ✅M3  JSON / TSV exports of the lexicon (forms, lemmas)
│  ├─ cli.py           ✅M0–M4  analyze/generate/phrase/paradigm/lexicon + info/features + eval/export + --layer
│  └─ __main__.py
├─ lean/               ✅M4  Lean 4 project (lean-toolchain v4.37.1, lakefile.lean,
│                            OldRus/Havlik.lean (model + theorems), OldRus/Checks.lean (#guard),
│                            HavlikVectors.lean -> havlik_vectors.json,
│                            HavlikExhaustive.lean -> havlik_exhaustive.json,
│                            lexicon_words.txt, README.md)
├─ scripts/            ✅M3  fetch_eval.py (downloads UD data; nothing bundled);
│                      ✅M4  export_havlik_words.py (lexicon surface forms -> lean/lexicon_words.txt)
├─ tests/              M0–M4  8 files, 153 tests (test_havlik.py: Lean golden + exhaustive vectors, late layer)
└─ docs/
   ├─ design.md
   ├─ eval-birchbark.md  ✅M3  evaluation report (coverage, accuracy, error analysis)
   ├─ references.md
   ├─ research/prior-art.md
   └─ releases/        per-release notes (v0.0.1.md, v0.1.0.md, v0.2.0.md, v0.3.0.md, v0.4.0.md, v0.4.1.md, v0.4.2.md, v0.4.3.md)
```

Licensing: code (`src/`, `scripts/`, `tests/`) is MIT. Grammar tables
(`grammar/`) and documentation (`docs/`, `README.md`) are CC BY 4.0.
Third-party evaluation data is never committed (`eval_data/` is git-ignored)
and keeps its own licence.

## 8. Evaluation protocol (M3, implemented)

> **Status (v0.3.0):** implemented in `src/oldrus/evaluate.py` + `oldrus eval`,
> data fetched by `scripts/fetch_eval.py`.  The run on UD Old East Slavic
> (Birchbark) commit `4a0032d6` is reported in
> [`docs/eval-birchbark.md`](eval-birchbark.md): coverage 16.9 % (20.6 %
> without proper nouns), analysis recall 58.4 %, generation accuracy 58.6 %,
> features micro-F1 93.7 % (best candidate) / 75.7 % (first candidate).  One
> deviation from the plan below: the treebank does not annotate the find-site,
> so the "find-site group" stratum is replaced by a document-level stratum.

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

## 9. Lean 4 verification of Havlík's law (M4, implemented)

> **Status (v0.4.3):** implemented in `lean/` (Lean 4.37.1, no dependencies
> beyond the core library). `lake build` checks every theorem below and runs
> the `#guard` table in `OldRus/Checks.lean`; 7618 golden vectors (78 curated
> + every form of the lexicon) are computed by the Lean model (`lake env lean
> --run HavlikVectors.lean` → `lean/havlik_vectors.json`) and 3905 exhaustive
> vectors over `а о ъ ь к` (length 1..5, `lake env lean --run
> HavlikExhaustive.lean` → `lean/havlik_exhaustive.json`);
> `tests/test_havlik.py` asserts that `oldrus.phonology.yer_fall` agrees
> with all of them. CI job `lean` runs `lake build` and re-checks that both
> committed vector files are exactly what the model produces.

Target fragment: **Havlík's law** (yer fall and vocalisation) as an abstract
rewrite on a list of segments.

What was built:

- `inductive Seg | full (c : Char) | yerHard | yerSoft | cons (c : Char)` —
  the full-vowel list is `а е и о у ы ѣ ю я ѧ ѫ ѭ`; `ѣ` is left untouched by
  the layer (only the fall of the yers is modelled).
- `step : Seg → Pass → Pass` classifies a segment from the state of the
  suffix to its right (`Pass.weak` = "the next vowel to the right is a weak
  yer"); `havlik (w : List Seg) : List Seg` is `w.foldr step Pass.init` and
  returns the output. A word-final yer starts from `weak = false`, hence is
  weak; a yer before a full vowel is weak; a yer before a weak yer is strong.
- `late : String → String` maps a word through `segsOfString` / `havlik` /
  `stringOfSegs`.
- **Declarative specification** (v0.4.1): `weakNext : List Seg → Bool`
  ("the first vowel of the suffix is a full vowel") and
  `spec : List Seg → List Seg` define the same rule directly on the *input*
  word — a yer is weak iff the next vowel to its right is a full vowel,
  strong otherwise (`ъ → о`, `ь → е`). `spec` never looks at intermediate
  states; `havlik_spec` proves it agrees with the operational pass.

Theorems actually proved (`lean/OldRus/Havlik.lean`):

- `havlik_noYer : NoYer (havlik w)` — the output contains no yer;
- `havlik_of_noYer : NoYer w → havlik w = w` — identity on yer-free words;
- `havlik_idempotent : havlik (havlik w) = havlik w` — normal form;
- `havlik_full`, `havlik_cons` — a full vowel or a consonant is transparent
  to what stands on its left; `havlik_yer_full` — a yer before a full vowel
  is always weak and deleted (locality from the right);
- `havlik_append_full : havlik (w ++ full c :: u) = havlik w ++ full c :: havlik u`
  — a full vowel is a domain boundary;
- `havlik_yerSoft_even/odd`, `havlik_yerHard_even/odd` — in a chain of
  `n` yers exactly `n / 2` vocalise (every other one counting from the right
  edge: `2k` and `2k+1` yers both give `k` vowels);
- `havlik_spec : havlik w = spec w` (v0.4.1) — the operational pass equals
  the declarative specification, via the invariant
  `fold_weak : (rest.foldr step Pass.init).weak = !weakNext rest`;
- `havlik_length : (havlik w).length ≤ w.length` (v0.4.1) — the pass never
  lengthens a word (the late layer is a contraction of the early layer);
- `havlik_append_full_single : havlik (w ++ [.full c]) = havlik w ++ [.full c]`
  — special case of `havlik_append_full` for a trailing full vowel;
- `havlik_append : havlik (u ++ v) = (u.foldr step { weak := !weakNext v, out := [] }).out ++ havlik v`
  (v0.4.2) — composition law for an arbitrary suffix (`havlik_append_full` is
  the special case where `v` starts with a full vowel);
- `weakYerCount`, `havlik_length_add : (havlik w).length + weakYerCount w = w.length`
  and `havlik_length_eq_iff : (havlik w).length = w.length ↔ NoYer w`
  (v0.4.2) — conservation: the late layer deletes exactly the weak yers;
- `havlik_filter_cons : (havlik w).filter Seg.isCons = w.filter Seg.isCons`
  and `havlik_sublist_filter_notYer` (v0.4.2) — only yers are touched: the
  consonant skeleton is invariant, and every non-yer segment of the input
  survives in order as a subsequence of the output;
- `havlik_yerRun_even`, `havlik_yerRun_odd` (v0.4.2) — "every other yer" for
  a run of yers standing anywhere in a word, in front of an arbitrary suffix:
  `2k` yers give `k` vowels, `2k+1` yers give `k` before a full vowel (or at
  the end) and `k+1` before a weak yer (generalises the chain theorems);
- `Seg.toChar_ofChar`, `stringOfSegs_segsOfString`, `late_late`,
  `late_of_noYerString`, `late_noYerString` (v0.4.2) — string-level facts:
  `late (late s) = late s`, and a string without yers is fixed by `late`;
- `havlik_append_prefix : NoYer u → havlik (u ++ v) = u ++ havlik v`
  (v0.4.3) — a yer-free prefix is transparent (proved from `foldr_noYer_state`,
  which composes a yer-free suffix with an arbitrary initial state; the test
  `Seg.isFull` marks full vowels);
- `weakNext_eq_true_iff : weakNext w = true ↔ yersBeforeFull w % 2 = 0` and
  `weakNext_eq_false_iff` (v0.4.3) — the **parity form** of the law: a yer is
  weak iff the number of yers before the next full vowel (or the end of the
  word) is even;
- `havlik_yer_strong_iff : havlik (y :: rest) = Seg.vowelOf y :: havlik rest
  ↔ yersBeforeFull rest % 2 = 1` (v0.4.3, for any yer `y`) — a yer vocalises
  iff an odd number of yers precede the next full vowel.

Determinism is definitional (`havlik` is a function); nothing about it is
claimed beyond that.

- **`#guard` checks** (v0.4.1): `OldRus/Checks.lean` evaluates `late` at
  elaboration time on a curated table of 16 words, and checks that each
  output is stable under `late` and contains no yers.  Since v0.4.2 the same
  three facts are also `by decide` theorems (`checkWords_sound`,
  `checkWords_stable`, `checkWords_noYer`), plus named instances
  `late_volk`, `late_den`, `late_otec`, `late_solnce`, `late_zemlja`.
- **Golden vectors**: `lake env lean --run HavlikVectors.lean` writes JSON
  (`format: oldrus-havlik-vectors/2`); the vector set is the curated list
  plus every surface form of the lexicon (`lean/lexicon_words.txt`, 7558
  words, generated by `scripts/export_havlik_words.py`). `tests/test_havlik.py`
  asserts `oldrus.phonology.yer_fall` agrees on every vector (7618), checks
  format, uniqueness and coverage of the configurations (final yer, yer
  chains, yer before full vowel, `ѣ`, yer-free words), and keeps
  `lexicon_words.txt` in sync with the lexicon.
- **Exhaustive vectors** (v0.4.3): `lake env lean --run HavlikExhaustive.lean`
  evaluates the Lean model on every word of length 1..5 over the alphabet
  `а о ъ ь к` (3905 words, no duplicates) and writes
  `lean/havlik_exhaustive.json` (`format: oldrus-havlik-exhaustive/1`,
  fields `alphabet`, `maxLength`, `vectors`). `tests/test_havlik.py` checks
  that `yer_fall` agrees on all 3905, that the vector set is exactly the
  product of the alphabet for lengths 1..5, that outputs are idempotent and
  yer-free, and that an independent Python implementation of the parity form
  (vocalise iff an odd number of yers precede the next full vowel) gives the
  same results.
- **Honest claim**: the theorems are about the Lean model of the rule on
  segment lists. They do not prove the Python implementation correct, nor
  that the rule as stated covers analogy, dialectal and chronological
  variation of yer treatment (the model gives regular `влкомь`, `кде`,
  `любов`, not the attested/modern `волком`, `где`, `любовь`). The
  Python↔Lean link is differential testing on the golden vectors.
- **Toolchain**: Lean 4.37.1 via `elan`, pinned in `lean/lean-toolchain`;
  CI job `lean` (`.github/workflows/ci.yml`) installs elan, runs
  `lake build`, regenerates `havlik_vectors.json` and
  `havlik_exhaustive.json` and fails on any diff against the committed files.

## 10. Milestones

| # | Version | Scope | Acceptance criteria |
| --- | --- | --- | --- |
| M0 ✅ | 0.0.1 | Skeleton: design record, prior-art survey, feature model, CLI stub, CI | Tests + CI green; docs committed (done 2026-12-23) |
| M1 ✅ | 0.1.0 | Nominal engine: nouns, adjectives, pronouns, numerals 1–4; core lexicon (242 lemmas); `analyze`/`generate`/`paradigm`/`lexicon` CLI; table validation; round-trip property tests | 71 tests green; every table row sourced; README usage examples work; release notes (done 2026-12-23) |
| M2 ✅ | 0.2.0 | Verbal engine: present, imperative, aorist, imperfect, l-participle/perfect/pluperfect, participles, dual; athematic verbs; 129 verb lemmas; aspect pairs | 103 tests green; every table row sourced; README usage examples work; coverage table in `docs/releases/v0.2.0.md`; release notes (done 2026-12-23) |
| M3 ✅ | 0.3.0 | Evaluation on UD Birchbark (fetch script, report with coverage/accuracy/error analysis); exports (JSON/TSV for downstream tools); packaging for PyPI | 132 tests green; reproducible `oldrus eval` (fetch script pins commit + SHA-256); report `docs/eval-birchbark.md`; sdist+wheel build, `twine check` and clean-venv install verified; release notes (done 2026-12-24). PyPI upload itself needs the owner's token (the name `oldrus` is free on PyPI); command: `twine upload dist/*` |
| M4 ✅ | 0.4.0 | Lean 4 Havlík model + golden vectors + Python `late` layer + differential tests + Lean CI | 146 tests green; `lake build` proves `havlik_idempotent` plus locality/domain/yer-run theorems (§9); 78 Lean golden vectors matched by `oldrus.phonology.yer_fall`; `generate(..., layer="late")` and CLI `--layer`; CI job `lean` green; release notes (done 2026-12-24) |
| M4.1 ✅ | 0.4.1 | Lean extension: declarative specification `spec` + equivalence theorem, length bound, `#guard` checks, golden vectors for the whole lexicon | 148 tests green; `havlik_spec` and `havlik_length` proved; `#guard` table in `OldRus/Checks.lean`; 7618 golden vectors covering all 7558 lexicon forms; CI job `lean` green; release notes (done 2026-12-24) |
| M4.2 ✅ | 0.4.2 | Lean strengthening: composition law, conservation, skeleton/subsequence invariants, embedded yer runs, string-level theorems, `by decide` theorems | 148 tests green; `havlik_append`, `havlik_length_add`, `havlik_filter_cons`, `havlik_sublist_filter_notYer`, `havlik_yerRun_even/odd`, `late_late`, `late_of_noYerString`, `late_noYerString` proved; `checkWords_*` and named instances as theorems; `lake build` green; CI job `lean` green; release notes (done 2026-12-28) |
| M4.3 ✅ | 0.4.3 | Lean parity form + prefix transparency + exhaustive vectors | 153 tests green; `havlik_append_prefix`, `weakNext_eq_true_iff`, `weakNext_eq_false_iff`, `havlik_yer_strong_iff` proved; `HavlikExhaustive.lean` → `havlik_exhaustive.json` (3905 vectors over `а о ъ ь к`, length 1..5) matched by `yer_fall` and by the parity form; CI job `lean` regenerates and diffs both vector files; release notes (done 2026-12-28) |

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
- **Scope creep**: verbs are large. M2 was delivered as one release by
  capping the lexicon at 129 curated verb lemmas (5 regular classes + 5
  irregulars) and deferring analytic passive, conditional, accentuation and
  stem-internal yer deletion to later work.
- **Lean CI**: resolved at M4 — elan 4.5.0 + Lean 4.37.1 pinned in
  `lean/lean-toolchain`; the `lean` CI job builds the model and diffs the
  regenerated vector file against the committed one. What is machine-checked
  is stated in §9 (model theorems + vector agreement), nothing more.
