# Grammar tables (`grammar/`)

Declarative, citable source of truth for `oldrus` inflection. The Python
engine in `src/oldrus/` contains only the rule *operators* and lookup logic;
which ending goes with which slot, which lemma belongs to which class and
which alternation applies is data here (`docs/design.md` §5).

Files (M1, v0.1.0):

| File | Columns (tab-separated) | Contents |
| --- | --- | --- |
| `lemmas.tsv` | `lemma`, `pos`, `paradigm`, `gender`, `aspect`, `gloss_en`, `gloss_zh`, `source`, `notes` | 242 M1 lexemes: 206 NOUN, 21 ADJ, 11 PRON, 4 NUM. `pos` is `NOUN`/`ADJ`/`PRON`/`NUM`; `gender` (Masc/Fem/Neut) is filled for NOUN only; `aspect` is reserved for verbs (M2). |
| `paradigms/<class>.tsv` | `slot`, `ending`, `rule`, `primary`, `source` | Ending paradigm of one class: 16 files — 14 nominal (`o-m`, `o-n`, `jo-m`, `jo-n`, `a-f`, `ja-f`, `i-f`, `i-m`, `u-m`, `n-n`, `r-f`, `t-n`, `v-f`, `s-n`) and 2 adjectival (`adj-hard`, `adj-soft`). 513 rows in total. |
| `pronouns.tsv` | `lemma`, `pos`, `slot`, `form`, `primary`, `source` | Explicit closed-class forms (741 rows): personal, demonstrative, possessive, interrogative pronouns and the numerals 1–4; no stem derivation. |
| `alternations.tsv` | `rule_id`, `operator`, `pattern`, `description`, `source` | The five stem-alternation rule ids referenced by `rule` cells: `velar1`, `velar2`, `jo_other`, `jo_voc`, `ja_hush`. `operator` names a Python function in `oldrus.phonology.OPERATORS`. |

## Slot strings

A `slot` is a `|`-separated list of UD feature keys in the canonical order of
`oldrus.features.feature_table()`:

- nouns: `Case=Nom|Number=Sing`
- adjectives (and `единъ`): `Case=Nom|Number=Sing|Gender=Masc|Definite=Ind`
- pronouns/numerals in `pronouns.tsv`: the same keys plus `Person=3` for the
  personal pronoun `онъ`.

The loader parses every slot with `Morph.from_slot`, so an unknown feature
name, unknown value or malformed component aborts loading.

## Semantics

- **Stem.** A noun/adjective lemma is its dictionary form (Nom.Sg, with
  `Gender=Masc|Definite=Ind` for adjectives). The stem is recovered from the
  paradigm's *primary base row* (Nom.Sg) after applying that row's `rule`; the
  row must regenerate the lemma exactly, otherwise loading fails. Example:
  `вълкъ` − `ъ` = `вълк`; `свѣча` with the `ja_hush` base row yields stem `свѣч`
  (ending `я` → written `а`).
- **Form.** Each paradigm row computes `operator(stem, ending)`; a `rule`
  cell may be empty (identity). The five operators act only when their
  condition holds on the stem/ending, so the same row serves stems of
  different final consonants (e.g. `velar2` changes `к/г/х` but leaves `добр`
  alone). Operators are documented in `src/oldrus/phonology.py`.
- **Primary.** Each slot of a paradigm (respectively, each `(lemma, slot)` of
  `pronouns.tsv`) has exactly one `primary=1` row; additional rows with
  `primary=0` are attested secondary variants (`домъ` Dat.Sg `домови` primary,
  `дому` secondary). Generation returns the primary row unless `--all` is
  asked; analysis returns every row, primary first, and prints `[secondary]`.
  The `Form.rule` reported by the engine is empty when the operator made no
  change, even if the row names a conditional rule.
- **Empty ending** (`""` in the `ending` column) would mean a zero ending; no
  current M1 row uses it.
- **Yer deletion inside the stem** (Havlík's law) is **not** modelled in M1:
  lemmas whose oblique forms drop an internal weak yer (e.g. `пѣвець` →
  `пѣвьца`) are deliberately left out of the lexicon and belong to M4. The
  M1 tables keep a fixed stem.

## Conventions

- UTF-8, no BOM, `\n` line endings, NFC; tab-separated, one row per line.
  Blank lines are ignored. There is **no comment syntax**; a line starting
  with `#` in a data file is a malformed row. Every loader error names the
  file and line number.
- The canonical lemma/form alphabet is the lowercase early Old Russian
  alphabet of `oldrus.orthography.ALPHABET` (`а`–`я`, `ѣ`, `ы`, `ъ`, `ь`;
  no stress marks, no capitals, no variant letters). Wiktionary's `ꙗ`, `ѧ`,
  `ѫ`, `ꙑ`, `оу`, `і` were transcribed (`я`, `у`, `ы`, `и`, `у`) when the
  tables were extracted.
- Every row carries a `source` key naming an entry in
  `docs/references.md`. `oldrus.lexicon.SOURCE_KEYS` is the closed set:
  - `WIKT-ORV` — the ending row / form / class was extracted from the
    rendered declension template of the English Wiktionary Old East Slavic
    entry on 2026-12-23 (CC BY-SA 4.0; see `docs/references.md` for what this
    does and does not imply). All 16 paradigm files, `pronouns.tsv` and 78
    lemma rows (`64` nominal/adjectival + `14` pronoun/numeral) carry it.
  - `IVANOV-1990` — regular class assignment following the historical
    grammars; `notes` marks these as **not** individually checked against a
    Wiktionary template at extraction time.
- Tables are data licensed CC BY 4.0; the code that reads them is MIT.
  The dev-time extraction scripts are not part of the package.

## Validation

`oldrus.lexicon.Lexicon.load()` performs structural validation on every load
(columns, slot syntax, source keys, rule ids/operators, unique primary per
slot, base row, stem agreement, pronoun rows matching entries, canonical
lemmas). `tests/test_grammar_tables.py` additionally checks that every
`source` key is documented in `docs/references.md`, and deliberately corrupts
copies of the tables to confirm each error is rejected.

Cross-check performed at build time (dev script, not shipped): all 64
Wiktionary-sourced noun/adjective lemmas (1 692 slots) were compared against
the rendered Wiktionary tables — 0 mismatches.

Status: M1 (v0.1.0): populated and validated.
