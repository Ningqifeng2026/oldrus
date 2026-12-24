# oldrus

**A declarative morphology engine for Old Russian (11th–14th c.)** — generate
and analyse inflected forms from a small, cited, executable grammar.

[![CI](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml/badge.svg)](https://github.com/Ningqifeng2026/oldrus/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)
![Status: M0](https://img.shields.io/badge/status-M0%20skeleton-orange.svg)

> **Status: M0 (skeleton, v0.0.1).** The design record and the UD-aligned
> feature model exist; **grammar tables, generation and analysis are not
> implemented yet** (M1–M2). Nothing in this README's "planned" sections is
> a claim about current behaviour.

## What it will do

| | planned release | what |
| --- | --- | --- |
| **Generate** | M1–M2 (v0.1–0.2) | lemma + features → inflected form (`вълкъ` + Loc.Sg → `вълцѣ`) |
| **Analyse** | M1–M2 | form → all candidate (lemma, features, source) analyses |
| **Explore** | M1 | full paradigm of any lexicon lemma (`oldrus paradigm вълкъ`) |
| **Evaluate** | M3 | token-level evaluation on UD Old East Slavic Birchbark, with a stated protocol |
| **Verify** | M4 | Lean 4 model of Havlík's law (yer fall/vocalisation) + differential tests |

Design principles: deterministic, no model weights, no training data apart
from the grammar tables; every ending and alternation row carries a
bibliographic source key; code MIT, grammar data and docs CC BY 4.0.

## Roadmap

| Milestone | Version | Scope |
| --- | --- | --- |
| **M0** ✅ | 0.0.1 | Design record, prior-art survey, feature model, CLI stub, CI |
| M1 | 0.1.0 | Nouns, adjectives, pronouns, numerals 1–4; core lexicon (~200 lemmas); `analyze` / `generate` / `paradigm` CLI |
| M2 | 0.2.0 | Verbs: present, imperative, aorist, imperfect, perfect/pluperfect, participles, dual |
| M3 | 0.3.0 | Evaluation on UD Old East Slavic Birchbark; PyPI publication; JSON/TSV exports |
| M4 | 0.4.0 | Lean 4 verification of the Havlík's-law fragment; late-orthography layer |

Details, scope boundaries and acceptance criteria: [`docs/design.md`](docs/design.md).

## Try the current skeleton

```bash
pip install -e ".[dev]"     # Python ≥ 3.10
oldrus --version
oldrus info
oldrus features --demo
python -m pytest tests -q
```

## Planned usage (not available at M0)

```python
from oldrus import analyze, generate, Morph, Case, Number

generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))   # → "вълцѣ"
analyze("вълцѣ")
# → [Analysis(lemma="вълкъ", pos="N", features=Morph(case=Case.LOC, number=Number.SING,
#               gender=Gender.MASC), source=...), ...]
```

## Documentation

- [Design record](docs/design.md) — scope, orthography conventions, feature
  model, executable-grammar format, evaluation and Lean plan, milestones.
- [Prior art survey](docs/research/prior-art.md) — what already exists for
  Old Russian / Old Church Slavonic morphology, licences, and the gap.
- [References](docs/references.md) — citation keys with verification status.
- [Grammar tables](grammar/README.md) — planned table formats (empty at M0).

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

- Code (`src/`, `scripts/`, `tests/`): **MIT** — see [`LICENSE`](LICENSE).
- Grammar tables (`grammar/`) and documentation (`docs/`, this README):
  **CC BY 4.0**.
- Third-party evaluation data is never redistributed and keeps its own licence.

## 中文摘要

`oldrus` 是一个**古俄语（11–14 世纪，含古诺夫哥罗德方言）形态学引擎**：
用可实现、可引用来源的规则库，从词元与特征生成屈折形式，也能反向分析形式
（归属、格、数、性、时态、式、体等，与 Universal Dependencies 的特征集对齐）。
定位是**透明的开源作品集工具**：纯 Python、MIT、无需模型权重与训练语料；
每一条词尾与交替规则都标注文献来源；M3 在开放许可的 UD Old East Slavic
Birchbark 树库上做可复现评测（数据用脚本下载，不随仓库分发）；M4 用 Lean 4
形式化并机器验证哈夫利克定律（弱化元音脱落）片段。

现状：**M0 骨架**（v0.0.1）——已完成设计文档、既有工作调研、特征模型、
CLI 骨架与 CI；语法表、生成与分析尚未实现（M1–M2）。古教会斯拉夫语（OCS）
工具很多，但它们不是古俄语；现有古俄语工具要么绑定网站或 NooJ 平台，要么
没有明确许可证，因此这里选择做小而透明、可 pip 安装、双向且有出处的一环。
详见 [`docs/design.md`](docs/design.md) 与
[`docs/research/prior-art.md`](docs/research/prior-art.md)。
