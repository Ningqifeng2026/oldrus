# oldrus

**A declarative morphology engine for Old Russian (11th–14th c.)** — generate
and analyse inflected forms from a small, cited, executable grammar.

[![CI](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)
![Status: M2](https://img.shields.io/badge/status-M2%20nominal%20%2B%20verbal%20engine-green.svg)

> **Status: M2 (v0.2.0) — nominal engine + verbal engine.** Nouns, adjectives,
> pronouns, the numerals 1–4, and verbs are generated and analysed from sourced
> paradigm tables: 371 lexemes (242 nominal + 129 verbs), 16 nominal paradigms
> (513 rows), 6 verb paradigm files (194 rows), 741 explicit pronoun/numeral
> forms, 199 explicit irregular verb forms, 13 536 generated forms.
> Evaluation on treebank data is still planned (M3), as is the Lean layer (M4).

## What it does (M2)

| | available | what |
| --- | --- | --- |
| **Generate** | ✅ M1 | lemma + features → inflected form (`вълкъ` + Loc.Sg → `вълцѣ`) |
| **Analyse** | ✅ M1 | form → all candidate (lemma, features, paradigm, rule, source) analyses |
| **Explore** | ✅ M1 | full generated paradigm of any lexicon lemma (`oldrus paradigm конь`) |
| **Verbs** | ✅ M2 | present, imperative (incl. 1du/1pl cohortative), aorist, imperfect, l-participle, participles, dual; athematic irregulars; aspect pairs; analytic perfect/pluperfect (`oldrus phrase`) |
| **Normalise input** | ✅ M1 | stress marks stripped, `оу → у`, `ꙗ/ѧ → я`, `ѫ → у`, `ꙑ → ы`, `і → и`; applied folds reported |
| **Evaluate** | planned M3 | token-level evaluation on UD Old East Slavic Birchbark, with a stated protocol |
| **Verify** | planned M4 | Lean 4 model of Havlík's law (yer fall/vocalisation) + differential tests |

Design principles: deterministic, no model weights, no network access at
runtime; every ending row and lemma row carries a `source` key documented in
[`docs/references.md`](docs/references.md); code MIT, grammar data and docs
CC BY 4.0.

## Install and try

```bash
pip install -e ".[dev]"     # Python ≥ 3.10; or: pip install oldrus (from M3, PyPI)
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
```

`generate` options: `--case` (Nom Acc Gen Dat Ins Loc Voc), `--number`
(Sing Dual Plur), `--gender` (Masc Fem Neut; adjectives, pronouns, numerals,
l-participles, and checked against the lemma for nouns), `--definite`
(Ind Def; adjectives), `--person` (1 2 3; pronoun rows, finite verbs),
`--tense` (Pres Past Aor Impf Perf Plup), `--mood` (Ind Imp), `--voice`
(Act Pass), `--verb-form` (Fin Inf Part Conv), `--all` (include secondary
variants), `--json`. Values are accepted case-insensitively. `analyze`,
`paradigm`, `phrase` and `lexicon` also take `--json`.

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

**Known M2 limits**: stem-internal yer deletion (Havlík's law, M4) — lemmas
needing it are excluded; no accentuation, no analytic passive, no conditional
mood and no infinitive-derived secondary forms beyond those tabulated; class
assignments (especially `IVANOV-1990`) are curated core, not a full
dictionary. `единъ` is standardised on the adjectival paradigm (the East
Slavic variant `одинъ` is not listed separately). Limitations are discussed in
[`docs/design.md`](docs/design.md).

## Quality checks

```bash
python -m pytest tests -q        # 103 tests
oldrus info
oldrus features --demo
```

Tests cover the feature model, orthographic folds, structural validation of
every table (with deliberate corruption cases), examples for each nominal and
verbal class, irregulars, reflexives, periphrastic perfect/pluperfect,
generation errors, analysis syncretism/homography and provenance, the full
generate → analyse round trip over all 13 536 forms, and the CLI.

## Roadmap

| Milestone | Version | Scope |
| --- | --- | --- |
| **M0** ✅ | 0.0.1 | Design record, prior-art survey, feature model, CLI stub, CI |
| **M1** ✅ | 0.1.0 | Nouns, adjectives, pronouns, numerals 1–4; 242-lemma lexicon; `analyze` / `generate` / `paradigm` / `lexicon` |
| **M2** ✅ | 0.2.0 | Verbs: present, imperative, aorist, imperfect, perfect/pluperfect, participles, dual; athematic verbs; 129 verb lemmas; aspect pairs |
| M3 | 0.3.0 | Evaluation on UD Old East Slavic Birchbark; PyPI publication; JSON/TSV exports |
| M4 | 0.4.0 | Lean 4 verification of the Havlík's-law fragment; late-orthography layer |

Details, scope boundaries and acceptance criteria: [`docs/design.md`](docs/design.md).
Release notes: [`docs/releases/`](docs/releases/).

## Documentation

- [Design record](docs/design.md) — scope, orthography conventions, feature
  model, executable-grammar format, evaluation and Lean plan, milestones.
- [Prior art survey](docs/research/prior-art.md) — existing Old Russian / Old
  Church Slavonic morphology resources, licences, and the gap.
- [References](docs/references.md) — citation keys with verification status.
- [Grammar tables](grammar/README.md) — column formats, semantics of
  `rule`/`primary`, operator list, conventions, validation.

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

现状：**M2（v0.2.0）——名词性词形 + 动词引擎**。名词性部分覆盖名词（14 个
历史变格类）、形容词（硬/软，短尾/长尾）、代词与 1–4 的数词；动词部分覆盖
现在时、命令式（含 1 双/复数共同式）、不定过去时、未完成过去时、l-分词、
现在/过去主动与被动分词、双数，以及分析型的完成时与愈过去时（`oldrus phrase`）。
词库 371 个词元（名词 206、形容词 21、代词 11、数词 4、动词 129），16 个名词
范式（513 行）、6 个动词范式文件（194 行）、741 行代词/数词显式形式、199 行
不规则动词显式形式，共生成 13 536 个形式（7 558 个不同表面形式）。命令示例：
`oldrus generate нести --tense Pres --person 3 --number Plur`（→ `несуть`）、
`oldrus generate ходити --tense Impf --person 3 --number Sing`（→ `хожаше`）、
`oldrus phrase нести --tense Perf --person 1 --number Sing --gender Masc`
（→ `неслъ есмь`）、`oldrus paradigm знати --number Sing`、
`oldrus analyze несоша`（→ 不定过去时 3 复）、`oldrus lexicon --stats`。
尚未覆盖：词干内部弱化元音脱落（M4）、树库评测（M3）、口音与条件式。
范式数据来自英文维基词典古东斯拉夫语变格/变位模板与历史语法（每行有 `source`）。
维基模板输出的是古教会斯拉夫语式拼写，本引擎按东斯拉夫语拼写输出缩约的
未完成过去时 `-ахъ/-яхъ`、`-ть`、`-ша`，并依历史语法从现在时词干构造
i-变位与 ну-动词的未完成过去时；这些系统性差异在 `docs/design.md` 规则 8 中
列明。古教会斯拉夫语（OCS）工具很多，但它们不是古俄语；现有古俄语工具要么
绑定网站或 NooJ 平台，要么没有明确许可证，因此这里选择做小而透明、可 pip
安装、双向且有出处的一环。详见 [`docs/design.md`](docs/design.md) 与
[`docs/research/prior-art.md`](docs/research/prior-art.md)。
