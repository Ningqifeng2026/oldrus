# oldrus

**A declarative morphology engine for Old Russian (11th–14th c.)** — generate
and analyse inflected forms from a small, cited, executable grammar.

[![CI](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)
![Status: M4](https://img.shields.io/badge/status-M4%20Havl%C3%ADk%20%2B%20Lean%204-green.svg)

> **Status: M4 (v0.4.3) — phonological layers + Lean 4 model.** Havlík's law
> (weak yers dropped, strong `ъ → о`, `ь → е`) is now an explicit *late*
> layer: `yer_fall("вълкъ") == "волк"`, `generate(..., layer="late")`,
> `oldrus generate вълкъ --case nom --number sing --layer late`. The rule is
> formalised in Lean 4 (`lean/OldRus/Havlik.lean`, Lean 4.37.1, core library
> only) where `lake build` proves, among others,
> `havlik (havlik w) = havlik w` (idempotence), that the output contains no
> yers, locality from the right, that a full vowel is a domain boundary, that
> the operational pass equals an independent declarative specification
> (`havlik_spec`), that the pass deletes exactly the weak yers
> (`havlik_length_add`), that a yer-free prefix is transparent
> (`havlik_append_prefix`), that a yer vocalises iff an odd number of yers
> precede the next full vowel (`havlik_yer_strong_iff`), and that
> `late (late s) = late s` on strings (`late_late`); 7 618 golden vectors
> computed by the Lean model — every form of the lexicon included — plus
> 3 905 exhaustive words of length 1..5 over `а о ъ ь к` are checked against
> the Python implementation by `tests/test_havlik.py`. M3 (v0.3.0) scored the
> engine on the UD Old East Slavic (Birchbark) treebank (58.6 % generation
> accuracy on the 2 399 covered tokens, features F1 93.7 %, coverage 16.9 %;
> [`docs/eval-birchbark.md`](docs/eval-birchbark.md)) and added JSON/TSV
> exports.

## What it does (M4)

| | available | what |
| --- | --- | --- |
| **Generate** | ✅ M1 | lemma + features → inflected form (`вълкъ` + Loc.Sg → `вълцѣ`) |
| **Analyse** | ✅ M1 | form → all candidate (lemma, features, paradigm, rule, source) analyses |
| **Explore** | ✅ M1 | full generated paradigm of any lexicon lemma (`oldrus paradigm конь`) |
| **Verbs** | ✅ M2 | present, imperative (incl. 1du/1pl cohortative), aorist, imperfect, l-participle, participles, dual; athematic irregulars; aspect pairs; analytic perfect/pluperfect (`oldrus phrase`) |
| **Normalise input** | ✅ M1 | stress marks stripped, `оу → у`, `ꙗ/ѧ → я`, `ѫ → у`, `ꙑ → ы`, `і → и`; applied folds reported |
| **Evaluate** | ✅ M3 | token-level evaluation on UD Old East Slavic Birchbark: coverage, analysis recall, generation accuracy, feature F1, strata, error categories (`oldrus eval`) |
| **Export** | ✅ M3 | lexicon + forms as JSON or TSV for downstream tools (`oldrus export`) |
| **Late layer** | ✅ M4 | Havlík's law: `yer_fall`, `apply_layer`, `generate(..., layer="late")`, CLI `--layer late` |
| **Verify** | ✅ M4 | Lean 4 model of Havlík's law (`lean/`): `havlik_idempotent`, `havlik_spec`, `havlik_length`, `havlik_append`, `havlik_length_add`, `havlik_append_prefix`, `weakNext_eq_true_iff`, `havlik_yer_strong_iff`, `late_late` and 18 more headline theorems (27 headline, 77 with lemmas, plus 8 `by decide` checks), 7 618 golden vectors + 3 905 exhaustive vectors cross-checked with Python |

Design principles: deterministic, no model weights, no network access at
runtime; every ending row and lemma row carries a `source` key documented in
[`docs/references.md`](docs/references.md); code MIT, grammar data and docs
CC BY 4.0.

## Install and try

```bash
pip install -e ".[dev]"     # Python ≥ 3.10 (PyPI publication pending the owner's token)
oldrus --version
oldrus info
```

```text
$ oldrus generate вълкъ --case Loc --number Sing
вълцѣ

$ oldrus generate добръ --case Nom --number Sing --gender Fem --definite Def
добрая

$ oldrus generate домъ --case Dat --number Sing --all
домови	Case=Dat|Number=Sing	primary
дому	Case=Dat|Number=Sing	secondary

$ oldrus generate нести --tense Pres --person 3 --number Plur
несуть

$ oldrus generate ходити --tense Impf --person 3 --number Sing --all
хожаше	Number=Sing|Person=3|Tense=Impf|Mood=Ind|VerbForm=Fin	primary

$ oldrus generate нести --tense Past --verb-form Part --gender Masc --number Sing
неслъ

$ oldrus phrase нести --tense Perf --person 1 --number Sing --gender Masc
неслъ есмь

$ oldrus phrase нести --tense Plup --person 3 --number Plur --gender Fem
неслы бѣаша

$ oldrus analyze вълцѣ
вълцѣ
  вълкъ  NOUN  Case=Loc|Number=Sing  ->  вълцѣ  (o-m, rule velar2, WIKT-ORV)

$ oldrus analyze несоша
несоша
  нести  VERB  Number=Plur|Person=3|Tense=Aor|Mood=Ind|VerbForm=Fin  ->  несоша  (verb-1, IVANOV-1990)

$ oldrus paradigm знати --number Sing
знати  VERB  verb-3t  [WIKT-ORV]
  Number=Sing|Person=1|Tense=Pres|Mood=Ind|VerbForm=Fin  знаю
  Number=Sing|Person=2|Tense=Pres|Mood=Ind|VerbForm=Fin  знаеши
  Number=Sing|Person=3|Tense=Pres|Mood=Ind|VerbForm=Fin  знаеть
  ...

$ oldrus lexicon --stats
lemmas: 371
paradigms: 16 (513 rows)
verb paradigms: 6 (194 rows)
pronoun/numeral rows: 741
explicit verb forms: 199
alternations: 14
generated forms: 13536 (7558 distinct surface forms)

$ python scripts/fetch_eval.py                 # one-off: pin + download UD Birchbark
$ oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark
Dataset : UniversalDependencies/UD_Old_East_Slavic-Birchbark @ 4a0032d6194b
          splits dev=10114, test=10124, train=9438; 29676 tokens, 14228 scored, 1197 documents
Coverage (gold lemma in the core lexicon)
  overall            16.9% (2399/14228)
  ...
Generation on gold (lemma, FEATS)
  accuracy           58.6% (1308/2233)
  ...
Features (micro, covered tokens)
  best candidate     P 94.3%  R 93.0%  F1 93.7%
  first candidate    P 76.3%  R 75.2%  F1 75.7%

$ oldrus export --format tsv --lemma вълкъ
lemma	pos	paradigm	form	slot	primary	rule	source
вълкъ	NOUN	o-m	вълкъ	Case=Nom|Number=Sing	1		WIKT-ORV
...

$ oldrus export --format json --out oldrus-lexicon.json
$ oldrus export --format tsv --table lemmas --out oldrus-lemmas.tsv

$ oldrus generate вълкъ --case nom --number sing --layer late      # M4: Havlík's law
волк

$ oldrus paradigm вълкъ --number Sing --layer late
вълкъ  NOUN  o-m  [WIKT-ORV]
  Case=Nom|Number=Sing  волк
  Case=Gen|Number=Sing  влка
  Case=Dat|Number=Sing  влку
  Case=Acc|Number=Sing  волк
  Case=Ins|Number=Sing  влком
  Case=Loc|Number=Sing  влцѣ  rule velar2
  Case=Voc|Number=Sing  влче  rule velar1
```

`eval` options: `--data DIR` (default `eval_data/UD_Old_East_Slavic-Birchbark`),
`--split train|dev|test` (repeatable; default all three), `--examples N`,
`--json`, `--out FILE`. `export` options: `--format json|tsv`, `--table
forms|lemmas` (TSV), `--pos`, `--lemma` (repeatable), `--out FILE`.

`generate` options: `--case` (Nom Acc Gen Dat Ins Loc Voc), `--number`
(Sing Dual Plur), `--gender` (Masc Fem Neut; adjectives, pronouns, numerals,
l-participles, and checked against the lemma for nouns), `--definite`
(Ind Def; adjectives), `--person` (1 2 3; pronoun rows, finite verbs),
`--tense` (Pres Past Aor Impf Perf Plup), `--mood` (Ind Imp), `--voice`
(Act Pass), `--verb-form` (Fin Inf Part Conv), `--layer` (early late; M4),
`--all` (include secondary variants), `--json`. Values are accepted
case-insensitively. `analyze`, `paradigm`, `phrase` and `lexicon` also take
`--json`; `paradigm` also takes `--layer`.

`phrase` builds the analytic perfect and pluperfect: `--tense Perf` (l-participle
+ present of `быти`) or `--tense Plup` (l-participle + imperfect of `быти`),
with `--person`, `--number` and `--gender` for the auxiliary and the l-participle
agreement.

```python
from oldrus import (Case, Number, Definite, Gender, Morph, Tense, Person, Mood,
                    Voice, VerbForm, Aspect, generate, generate_all, analyze,
                    periphrastic)

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # 'вълцѣ'
generate("рука", case=Case.DAT, number=Number.SING)           # 'руцѣ'
generate("вълкъ", case=Case.LOC, number=Number.SING)          # 'вълцѣ' (keyword form)
generate("вълкъ", {"Case": "Loc", "Number": "Sing"})          # UD-style mapping
generate("добръ", case=Case.NOM, number=Number.SING,
         gender=Gender.FEM, definite=Definite.DEF)            # 'добрая'

generate("нести", tense=Tense.PRES, person=Person.THIRD,
         number=Number.PLUR, mood=Mood.IND, verb_form=VerbForm.FIN)   # 'несуть'
generate("ходити", tense=Tense.IMPF, person=Person.THIRD,
         number=Number.SING, mood=Mood.IND)                           # 'хожаше'
generate("нести", tense=Tense.PAST, verb_form=VerbForm.PART,
         voice=Voice.ACT, number=Number.SING, gender=Gender.MASC)     # 'неслъ'

periphrastic("нести", "Perf", 1, "Sing", "Masc")   # 'неслъ есмь'
periphrastic("нести", "Plup", 3, "Plur", "Fem")    # 'неслы бѣаша'

[f.form for f in generate_all("домъ", case=Case.DAT, number=Number.SING)]
# ['домови', 'дому']

hits = analyze("вълцѣ")
hits[0].lemma, hits[0].features.to_slot(), hits[0].paradigm, hits[0].rule
# ('вълкъ', 'Case=Loc|Number=Sing', 'o-m', 'velar2')

len(analyze("вълкъ"))    # 3: Nom.Sg, Acc.Sg, Gen.Pl (same surface form)
len(analyze("хожаше"))   # 2 lines: aorist rule iv_1 and imperfect rule iv_impf

# M3: evaluation and exports
from oldrus import evaluate, format_report, export_json, export_tsv_forms

report = evaluate("eval_data/UD_Old_East_Slavic-Birchbark")   # dict, JSON-serialisable
print(format_report(report))                                  # human-readable summary
report["coverage"]["rate"], report["generation"]["accuracy"]  # 0.1686, 0.5858

payload = export_json(pos=["VERB"])        # {"format": "oldrus-export/1", "entries": [...]}
tsv = export_tsv_forms(lemmas=["вълкъ"])   # "lemma\tpos\tparadigm\tform\tslot\tprimary\trule\tsource\n..."

# M4: Havlík's law and the late phonological layer
from oldrus import yer_fall, apply_layer, LAYERS
yer_fall("вълкъ")                                          # 'волк'
yer_fall("дьнь")                                           # 'ден'
yer_fall("отьць")                                          # 'отец'
yer_fall("сълньце")                                        # 'солнце'
apply_layer("вълкъ", "late")                               # 'волк' ('early' is the identity)
generate("вълкъ", case=Case.NOM, number=Number.SING, layer="late")   # 'волк'
[f.form for f in generate_all("вълкъ", case=Case.NOM, layer="late")]  # ['влка', 'влци', 'волк']
```

Errors are explicit: unknown lemma, unknown feature/value, a feature that
does not apply to the lexeme, or an ambiguous query (the message says which
features to add) all raise `GenerationError` (CLI exit code 2). `phrase`
raises `KeyError` for unknown lemmas and `ValueError` for a tense other than
`Perf`/`Plup`.

## Lexicon coverage (M2)

- **371 lemmas**: 206 nouns, 21 adjectives, 11 pronouns, 4 numerals, 129 verbs.
- **Nouns** in the 14 historical classes (`o-m`, `o-n`, `jo-m`, `jo-n`,
  `a-f`, `ja-f`, `i-f`, `i-m`, `u-m`, `n-n`, `r-f`, `t-n`, `v-f`, `s-n`) —
  all three numbers and, where the class has one, the vocative.
- **Adjectives**: hard stems (`добръ`) and the soft type (`синь`), short
  (`Definite=Ind`) and long (`Definite=Def`) forms, all genders/numbers/cases.
- **Pronouns** (`онъ`, `сь`, `тъ`, `мои`, `твои`, `свои`, `нашь`, `вашь`,
  `къто`, `чьто`, `оба`) and **numerals 1–4** (`единъ` declines adjectivally;
  `дъва`, `трие`, `четыре` are tabulated).
- **Verbs** in six regular classes plus irregulars: `verb-1` e-present
  consonant stems (нести, вести, печи, мощи, сѣсти, пасти, чьсти …; 23 lemmas),
  `verb-2` nǫ-stems (двигнути, съхнути, тонути …; 11), `verb-3t` j-present
  vowel stems (знати, писати, глаголати, вѣровати, бити …; 44), `verb-3n`
  same with past passive `-нъ` (разумѣти; 1), `verb-4` i-conjugation
  (ходити, любити, просити, учити, красити, правити …; 45), and 5 `irr`
  athematic/mixed verbs (быти, ити, поити, речи, хотѣти) tabulated by explicit
  forms. Verbs carry an `aspect` (`Imp`/`Perf`, 82/47), reflexive lemmas ending
  `ся` add `ся` to every form, and aspect pairs are listed (e.g.
  `съставитися` / `съставлꙗтися`).
- **Why East Slavic spellings**: templates on English Wiktionary render OCS-ish
  forms (uncontracted imperfect, `-тъ`, `-шя`); `oldrus` emits Old Russian
  contracted `-ахъ/-яхъ`, `-ть`, `-ша`, and builds the imperfect of `verb-4`
  and `verb-2` from the present stem, as described in `docs/design.md` rule 8.
- **Provenance**: every table row cites `WIKT-ORV` (English Wiktionary Old
  East Slavic declension and `orv-conj` conjugation templates, extracted
  2026-12-23, CC BY-SA 4.0) or `IVANOV-1990` (regular class assignment;
  individually unverified at extraction time — see `docs/references.md`).
  The engine never accesses the network.

**Known M2 limits**: the lexicon tables are written in the early
(yer-preserving) layer; lemmas that would need stem-internal yer deletion in
their paradigm are still excluded. Since M4 a *late* layer applies Havlík's
law to any generated form (`layer="late"`), but the lexicon itself is not
re-encoded in it. No accentuation, no analytic passive, no conditional mood
and no infinitive-derived secondary forms beyond those tabulated; class
assignments (especially `IVANOV-1990`) are curated core, not a full
dictionary. `единъ` is standardised on the adjectival paradigm (the East
Slavic variant `одинъ` is not listed separately). The late layer models the
rule as stated: regular outcomes (`влком`, `кде`, `любов`), not analogical
attested forms (`волком`, `где`, `любовь`), and it leaves `ѣ` untouched.
Limitations are discussed in [`docs/design.md`](docs/design.md).

## Quality checks

```bash
python -m pytest tests -q        # 153 tests
oldrus info
oldrus features --demo
python scripts/fetch_eval.py && oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark

# Lean 4 model (M4): requires elan / Lean 4.37.1
cd lean && lake build && lake env lean --run HavlikVectors.lean && lake env lean --run HavlikExhaustive.lean && cd ..
```

Tests cover the feature model, orthographic folds, structural validation of
every table (with deliberate corruption cases), examples for each nominal and
verbal class, irregulars, reflexives, periphrastic perfect/pluperfect,
generation errors, analysis syncretism/homography and provenance, the full
generate → analyse round trip over all 13 536 forms, the CLI, the evaluation
harness (UD parsing, normalisation, UD→engine mapping, metrics on a toy
treebank, error categories), the JSON/TSV exports, and (M4) Havlík's law:
the rule, `apply_layer`, the late layer in `generate`/`generate_all`/CLI and
agreement with the 7 618 Lean golden vectors in `lean/havlik_vectors.json`
(covering every form of the lexicon), the 3 905 exhaustive vectors in
`lean/havlik_exhaustive.json` (every word of length 1..5 over `а о ъ ь к`),
the parity form of the rule on all of them, and the Lean `#guard` table.

## Roadmap

| Milestone | Version | Scope |
| --- | --- | --- |
| **M0** ✅ | 0.0.1 | Design record, prior-art survey, feature model, CLI stub, CI |
| **M1** ✅ | 0.1.0 | Nouns, adjectives, pronouns, numerals 1–4; 242-lemma lexicon; `analyze` / `generate` / `paradigm` / `lexicon` |
| **M2** ✅ | 0.2.0 | Verbs: present, imperative, aorist, imperfect, perfect/pluperfect, participles, dual; athematic verbs; 129 verb lemmas; aspect pairs |
| **M3** ✅ | 0.3.0 | Evaluation on UD Old East Slavic Birchbark (`oldrus eval`, report in `docs/eval-birchbark.md`); JSON/TSV exports; packaging for PyPI |
| **M4** ✅ | 0.4.0 | Late-orthography layer (Havlík's law: `yer_fall`, `--layer late`); Lean 4 model in `lean/` with proved idempotence and 10 more headline theorems (21 with lemmas); 78 golden vectors cross-checked with Python; CI job `lean` |
| **M4.1** ✅ | 0.4.1 | Lean extension: declarative specification `spec` proved equivalent to the operational pass (`havlik_spec`), length bound (`havlik_length`), `#guard` checks, golden vectors for the whole lexicon (7 618 vectors) |
| **M4.2** ✅ | 0.4.2 | Lean strengthening: composition law (`havlik_append`), conservation (`havlik_length_add`, `havlik_length_eq_iff`), skeleton/subsequence invariants (`havlik_filter_cons`, `havlik_sublist_filter_notYer`), embedded yer runs (`havlik_yerRun_even/odd`), string-level theorems (`late_late`, `late_of_noYerString`, `late_noYerString`), `#guard` facts restated as `by decide` theorems |
| **M4.3** ✅ | 0.4.3 | Lean parity form (`weakNext_eq_true_iff`, `weakNext_eq_false_iff`, `havlik_yer_strong_iff`), yer-free prefix transparency (`havlik_append_prefix`), exhaustive vectors over `а о ъ ь к` length 1..5 (`HavlikExhaustive.lean` → `havlik_exhaustive.json`, 3 905 words), CI regenerates and diffs both vector files |

Details, scope boundaries and acceptance criteria: [`docs/design.md`](docs/design.md).
Release notes: [`docs/releases/`](docs/releases/).

## Documentation

- [Design record](docs/design.md) — scope, orthography conventions, feature
  model, executable-grammar format, evaluation and Lean plan, milestones.
- [Evaluation report](docs/eval-birchbark.md) — results on UD Old East Slavic
  (Birchbark): coverage, analysis/generation accuracy, feature F1, strata,
  error analysis, limitations, follow-ups.
- [Prior art survey](docs/research/prior-art.md) — existing Old Russian / Old
  Church Slavonic morphology resources, licences, and the gap.
- [References](docs/references.md) — citation keys with verification status.
- [Grammar tables](grammar/README.md) — column formats, semantics of
  `rule`/`primary`, operator list, conventions, validation.
- [Lean 4 model](lean/README.md) — Havlík's law formalisation: theorems,
  golden vectors, how to build, and what is *not* machine-checked.

## Related work

Old Russian and Old Church Slavonic morphology is not an empty field, and
`oldrus` is deliberately narrow. Existing resources (surveyed 2026-12-23;
see the [survey](docs/research/prior-art.md) for licences and caveats):

- **Treebanks**: UD Old East Slavic **Birchbark** (CC BY-SA 4.0), TOROT
  (CC BY-NC-SA 4.0), RNC (Middle Russian); UD Old Church Slavonic PROIEL
  (OCS, CC BY-NC-SA 4.0). The first is our evaluation target; none is bundled.
- **Corpora / web**: `manuscripts.ru` (Old Russian corpus with an analyzer,
  attribution-permitted materials, no installable package), `gramoty.ru`
  (birchbark editions, © HSE / Institute of Slavic Studies RAS).
- **Software**: `oldrus_morf` (Old Russian analyzer for the NooJ platform,
  GPL-2.0); neural taggers/lemmatizers for historical Slavic and OCS
  (`lstmtagger`, OldSlavNet, CLTK OCS models, OldChurchSlavonicFST); various
  annotation tools and model hubs. None is an MIT, pip-installable,
  bidirectional Old Russian engine with sourced paradigm tables.

The gap `oldrus` addresses is therefore **transparent, cited, dual-direction
Old Russian morphology** — generation *and* analysis from one small rule
inventory — plus a formally checked fragment of the phonology. It does not
aim to beat neural taggers on raw accuracy; the value is transparency,
offline use, provenance, and teachability.

## License

- Code (`src/`, `tests/`): **MIT** — see [`LICENSE`](LICENSE).
- Grammar tables (`grammar/`) and documentation (`docs/`, this README):
  **CC BY 4.0**; rows marked `WIKT-ORV` are derived from English Wiktionary
  declension and conjugation templates (CC BY-SA 4.0) — see
  `docs/references.md`.
- Third-party evaluation data is never redistributed and keeps its own licence.

## 中文摘要

`oldrus` 是一个**古俄语（11–14 世纪，含古诺夫哥罗德方言）形态学引擎**：
用可实现、可引用来源的规则库，从词元与特征生成屈折形式，也能反向分析形式
（归属、格、数、性、时态、式、体等，与 Universal Dependencies 的特征集对齐）。
定位是**透明的开源作品集工具**：纯 Python、MIT、无需模型权重与训练语料；
每一条词尾与交替规则都标注文献来源；M3 在开放许可的 UD Old East Slavic
Birchbark 树库上做可复现评测（数据用脚本下载，不随仓库分发）；M4 用 Lean 4
形式化并机器验证哈夫利克定律（弱化元音脱落）片段。

现状：**M4（v0.4.3）——音系层次（哈夫利克定律）+ Lean 4 形式化**。在 M1 名词性
词形（名词 206、形容词 21、代词 11、数词 4；16 个范式 513 行）、M2 动词引擎
（129 个动词、6 个动词范式文件 194 行，13 536 个生成形式）与 M3 评测/导出之上，
新增：
① 晚期音系层 `yer_fall` / `apply_layer`：按哈夫利克定律删除弱化元音（ъ/ь）、
强化元音发声（ъ→о，ь→е），如 `вълкъ→волк`、`дьнь→ден`、`отьць→отец`、
`сълньце→солнце`；`ѣ` 在该层保持不变；`generate(..., layer="late")` 与
`oldrus generate ... --layer late`、`paradigm --layer late` 可直接输出晚期形式。
② Lean 4 模型（`lean/`，Lean 4.37.1，仅用核心库）：`lake build` 机器验证
`havlik (havlik w) = havlik w`（幂等）、输出不含弱化元音、右侧局部性、
完整元音为分段边界、纯弱化元音链中每隔一个发声，v0.4.1 的**声明式规格** `spec`
（只读输入词判定弱化元音强弱）与操作式过程等价（`havlik_spec`）、过程不会加长词
（`havlik_length`），v0.4.2 的拼接律 `havlik_append`、守恒律
`havlik_length_add`（删掉的恰好是弱化元音）、辅音骨架不变
`havlik_filter_cons` / 非弱化元音段按序保留 `havlik_sublist_filter_notYer`、
任意位置的弱化元音链"每隔一个发声" `havlik_yerRun_even/odd`、字符串级幂等
`late_late`，以及 v0.4.3 新增的**奇偶形式**（一个弱化元音发声当且仅当它与下一个
完整元音之间（或到词尾）有奇数个弱化元音：`weakNext_eq_true_iff`、
`weakNext_eq_false_iff`、`havlik_yer_strong_iff`）与无弱化元音前缀透明性
`havlik_append_prefix` 等 27 条主要定理（连同引理共 77 条，另 8 条 `by decide`
检查；v0.4.2 说明中的"67 条"多算了一条文档字符串，实际为 66 条，此处一并更正），
构建期还有 `#guard` 词表检查；Lean 模型算出的
7 618 组金标准向量（`lean/havlik_vectors.json`，含词库全部 7 558 个形式）与
3 905 组穷举向量（`lean/havlik_exhaustive.json`，字母表 `а о ъ ь к`、长度
1..5 的全部词）由 `tests/test_havlik.py` 与 Python 实现逐一比对（另用独立实现的
奇偶形式交叉验证），并检查 `lean/lexicon_words.txt` 与词库同步；CI `lean` 作业
重新生成两份向量文件并与已提交文件比对。
需要说明：定理针对的是规则在段序列上的 Lean 模型，Python 实现靠差分测试绑定，
不声称覆盖类比、方言与历时变异（模型给出规则结果 `влком`、`кде`、`любов`，
而非文献/现代的 `волком`、`где`、`любовь`）。
M3 部分：`oldrus eval` 对 UD Old East Slavic (Birchbark) 树库（29 676 词次、
1 197 篇文书，脚本按提交哈希下载并校验 SHA-256，不随仓库分发）计算覆盖率、
分析召回、生成准确率、特征 micro-F1，并按年代/词类/格/数/变格类分层，附错误
分类与最常缺失词元；在 2 399 个被覆盖词次上生成准确率 58.6 %、特征 F1 93.7 %
（首选候选 75.7 %），树库覆盖率 16.9 %（不含专名 20.6 %）——瓶颈在词库规模；
完整报告见 [`docs/eval-birchbark.md`](docs/eval-birchbark.md)。`oldrus export`
可把词库与全部形式导出为 JSON 或 TSV（forms / lemmas 两张表），按词类、词元过滤。
命令示例：`oldrus generate нести --tense Pres --person 3 --number Plur`（→ `несуть`）、
`oldrus generate вълкъ --case nom --number sing --layer late`（→ `волк`）、
`oldrus phrase нести --tense Perf --person 1 --number Sing --gender Masc`
（→ `неслъ есмь`）、`oldrus analyze несоша`（→ 不定过去时 3 复）、
`oldrus lexicon --stats`、`python scripts/fetch_eval.py` + `oldrus eval`、
`oldrus export --format tsv --lemma вълкъ`。
尚未覆盖：词干内部弱化元音脱落尚未写回词库表（晚期层是输出端的投影）、口音与
条件式、古诺夫哥罗德方言词尾变体、PyPI 上传（等待仓库所有者令牌）。
范式数据来自英文维基词典古东斯拉夫语变格/变位模板与历史语法（每行有 `source`）。
维基模板输出的是古教会斯拉夫语式拼写，本引擎按东斯拉夫语拼写输出缩约的
未完成过去时 `-ахъ/-яхъ`、`-ть`、`-ша`，并依历史语法从现在时词干构造
i-变位与 ну-动词的未完成过去时；这些系统性差异在 `docs/design.md` 规则 8 中
列明。古教会斯拉夫语（OCS）工具很多，但它们不是古俄语；现有古俄语工具要么
绑定网站或 NooJ 平台，要么没有明确许可证，因此这里选择做小而透明、可 pip
安装、双向且有出处的一环。详见 [`docs/design.md`](docs/design.md) 与
[`docs/research/prior-art.md`](docs/research/prior-art.md)。
