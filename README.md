# oldrus

**A declarative morphology engine for Old Russian (11th–14th c.)** — generate
and analyse inflected forms from a small, cited, executable grammar.

[![CI](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)
![Status: M1](https://img.shields.io/badge/status-M1%20nominal%20engine-green.svg)

> **Status: M1 (v0.1.0) — nominal engine.** Nouns, adjectives, pronouns and the
> numerals 1–4 are generated and analysed from sourced paradigm tables: 242
> lexemes, 16 ending paradigms (513 rows), 741 explicit pronoun/numeral forms,
> 7 459 generated forms. **Verbs are not covered yet (M2)**, and there is no
> evaluation on treebank data yet (M3).

## What it does (M1)

| | available | what |
| --- | --- | --- |
| **Generate** | ✅ M1 | lemma + features → inflected form (`вълкъ` + Loc.Sg → `вълцѣ`) |
| **Analyse** | ✅ M1 | form → all candidate (lemma, features, paradigm, rule, source) analyses |
| **Explore** | ✅ M1 | full generated paradigm of any lexicon lemma (`oldrus paradigm конь`) |
| **Normalise input** | ✅ M1 | stress marks stripped, `оу → у`, `ꙗ/ѧ → я`, `ѫ → у`, `ꙑ → ы`, `і → и`; applied folds reported |
| **Verbs** | planned M2 | present, imperative, aorist, imperfect, perfect/pluperfect, participles, dual |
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

$ oldrus analyze вълцѣ
вълцѣ
  вълкъ  NOUN  Case=Loc|Number=Sing  ->  вълцѣ  (o-m, rule velar2, WIKT-ORV)

$ oldrus paradigm конь --number Sing
конь  NOUN  jo-m  [WIKT-ORV]
  Case=Nom|Number=Sing  конь
  Case=Gen|Number=Sing  коня
  ...
  Case=Voc|Number=Sing  коню

$ oldrus paradigm отьць --number Sing
отьць  NOUN  jo-m  [WIKT-ORV]
  Case=Nom|Number=Sing  отьць
  Case=Gen|Number=Sing  отьца  rule jo_other
  Case=Dat|Number=Sing  отьцу  rule jo_other
  ...
  Case=Voc|Number=Sing  отьче  rule jo_voc

$ oldrus lexicon --stats
lemmas: 242
paradigms: 16 (513 rows)
pronoun/numeral rows: 741
generated forms: 7459 (3067 distinct surface forms)
```

`generate` options: `--case` (Nom Acc Gen Dat Ins Loc Voc), `--number`
(Sing Dual Plur), `--gender` (Masc Fem Neut; adjectives, pronouns, numerals,
and checked against the lemma for nouns), `--definite` (Ind Def; adjectives),
`--person` (1 2 3; the personal pronoun `онъ` has both personal and adjectival
rows), `--all` (include secondary variants), `--json`. Values are accepted
case-insensitively. `analyze`, `paradigm` and `lexicon` also take `--json`.

```python
from oldrus import Case, Number, Definite, Gender, Morph, generate, generate_all, analyze

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # 'вълцѣ'
generate("рука", case=Case.DAT, number=Number.SING)           # 'руцѣ'
generate("вълкъ", case=Case.LOC, number=Number.SING)          # 'вълцѣ' (keyword form)
generate("вълкъ", {"Case": "Loc", "Number": "Sing"})          # UD-style mapping
generate("добръ", case=Case.NOM, number=Number.SING,
         gender=Gender.FEM, definite=Definite.DEF)            # 'добрая'

[f.form for f in generate_all("домъ", case=Case.DAT, number=Number.SING)]
# ['домови', 'дому']

hits = analyze("вълцѣ")
hits[0].lemma, hits[0].features.to_slot(), hits[0].paradigm, hits[0].rule
# ('вълкъ', 'Case=Loc|Number=Sing', 'o-m', 'velar2')

len(analyze("вълкъ"))    # 3: Nom.Sg, Acc.Sg, Gen.Pl (same surface form)
```

Errors are explicit: unknown lemma, unknown feature/value, a feature that
does not apply to the lexeme, or an ambiguous query (the message says which
features to add) all raise `GenerationError` (CLI exit code 2).

## Lexicon coverage (M1)

- **242 lemmas**: 206 nouns, 21 adjectives, 11 pronouns, 4 numerals.
- **Nouns** in the 14 historical classes (`o-m`, `o-n`, `jo-m`, `jo-n`,
  `a-f`, `ja-f`, `i-f`, `i-m`, `u-m`, `n-n`, `r-f`, `t-n`, `v-f`, `s-n`) —
  all three numbers and, where the class has one, the vocative.
- **Adjectives**: hard stems (`добръ`) and the soft type (`синь`), short
  (`Definite=Ind`) and long (`Definite=Def`) forms, all genders/numbers/cases.
- **Pronouns** (`онъ`, `сь`, `тъ`, `мои`, `твои`, `свои`, `нашь`, `вашь`,
  `къто`, `чьто`, `оба`) and **numerals 1–4** (`единъ` declines adjectivally;
  `дъва`, `трие`, `четыре` are tabulated).
- **Provenance**: every table row cites `WIKT-ORV` (English Wiktionary Old
  East Slavic declension templates, extracted 2026-12-23, CC BY-SA 4.0) or
  `IVANOV-1990` (regular class assignment; individually unverified at
  extraction time — see `docs/references.md`). The engine never accesses the
  network.

**Known M1 limits**: verbs; stem-internal yer deletion (Havlík's law, M4) —
lemmas needing it are excluded; only five stem-alternation rules; the lexicon
is a curated core, not a full dictionary. `единъ` is standardised on the
adjectival paradigm (the East Slavic variant `одинъ` is not listed
separately). The paradigm data were cross-checked against the rendered
Wiktionary tables: 64 verified noun/adjective lemmas, 1 692 slots, 0
mismatches (dev script, not shipped). Limitations are discussed in
[`docs/design.md`](docs/design.md).

## Quality checks

```bash
python -m pytest tests -q        # 71 tests
oldrus info
oldrus features --demo
```

Tests cover the feature model, orthographic folds, structural validation of
every table (with deliberate corruption cases), examples for each class,
generation errors, analysis syncretism/homography, the full
generate → analyse round trip over all 7 459 forms, and the CLI.

## Roadmap

| Milestone | Version | Scope |
| --- | --- | --- |
| **M0** ✅ | 0.0.1 | Design record, prior-art survey, feature model, CLI stub, CI |
| **M1** ✅ | 0.1.0 | Nouns, adjectives, pronouns, numerals 1–4; 242-lemma lexicon; `analyze` / `generate` / `paradigm` / `lexicon` |
| M2 | 0.2.0 | Verbs: present, imperative, aorist, imperfect, perfect/pluperfect, participles, dual |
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
  declension templates (CC BY-SA 4.0) — see `docs/references.md`.
- Third-party evaluation data is never redistributed and keeps its own licence.

## 中文摘要

`oldrus` 是一个**古俄语（11–14 世纪，含古诺夫哥罗德方言）形态学引擎**：
用可实现、可引用来源的规则库，从词元与特征生成屈折形式，也能反向分析形式
（归属、格、数、性、时态、式、体等，与 Universal Dependencies 的特征集对齐）。
定位是**透明的开源作品集工具**：纯 Python、MIT、无需模型权重与训练语料；
每一条词尾与交替规则都标注文献来源；M3 在开放许可的 UD Old East Slavic
Birchbark 树库上做可复现评测（数据用脚本下载，不随仓库分发）；M4 用 Lean 4
形式化并机器验证哈夫利克定律（弱化元音脱落）片段。

现状：**M1（v0.1.0）——名词性词形引擎**。已覆盖名词（14 个历史变格类）、
形容词（硬/软，短尾/长尾）、代词与 1–4 的数词；词库 242 个词元，16 个变格
范式（513 行），741 行代词/数词显式形式，共生成 7 459 个形式。命令：
`oldrus generate вълкъ --case Loc --number Sing`（→ `вълцѣ`）、
`oldrus analyze вълцѣ`、`oldrus paradigm конь`、`oldrus lexicon --stats`。
尚未覆盖：动词（M2）、词干内部弱化元音脱落（M4）、树库评测（M3）。
范式数据来自英文维基词典古东斯拉夫语变格模板与历史语法（每行有 `source`），
构建时已与维基词典渲染表逐格核对（64 个词元、1692 个格位，0 处不符）。
古教会斯拉夫语（OCS）工具很多，但它们不是古俄语；现有古俄语工具要么绑定
网站或 NooJ 平台，要么没有明确许可证，因此这里选择做小而透明、可 pip
安装、双向且有出处的一环。详见 [`docs/design.md`](docs/design.md) 与
[`docs/research/prior-art.md`](docs/research/prior-art.md)。
