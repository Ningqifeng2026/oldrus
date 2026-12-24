# Grammar tables

Declarative, citable source of truth for `oldrus` inflection. The Python
engine in `src/oldrus/` contains only the rule *operators* and lookup logic;
which ending goes with which slot, which lemma belongs to which class and
which alternation applies is data here (`docs/design.md` §5).

Files (M2, v0.2.0):

| File | Columns (tab-separated) | Contents |
| --- | --- | --- |
| `lemmas.tsv` | `lemma`, `pos`, `paradigm`, `gender`, `aspect`, `gloss_en`, `gloss_zh`, `source`, `notes` | 242 M1 nominal lexemes: 206 NOUN, 21 ADJ, 11 PRON, 4 NUM. `pos` is `NOUN`/`ADJ`/`PRON`/`NUM`; `gender` (Masc/Fem/Neut) is filled for NOUN only; `aspect` is empty for nominal lemmas. |
| `paradigms/<class>.tsv` | `slot`, `ending`, `rule`, `primary`, `source` | Ending paradigm of one nominal class: 16 files — 14 nominal (`o-m`, `o-n`, `jo-m`, `jo-n`, `a-f`, `ja-f`, `i-f`, `i-m`, `u-m`, `n-n`, `r-f`, `t-n`, `v-f`, `s-n`) and 2 adjectival (`adj-hard`, `adj-soft`). 513 rows in total. |
| `pronouns.tsv` | `lemma`, `pos`, `slot`, `form`, `primary`, `source` | Explicit closed-class forms (741 rows): personal, demonstrative, possessive, interrogative pronouns and the numerals 1–4; no stem derivation. |
| `verbs.tsv` | `lemma`, `pos`, `paradigm`, `aspect`, `stem_past`, `stem_pres`, `stem_lpart`, `gloss_en`, `gloss_zh`, `source`, `notes` | 129 M2 verb lemmas (23 `verb-1`, 11 `verb-2`, 44 `verb-3t`, 1 `verb-3n`, 45 `verb-4`, 5 `irr`). `pos` is `VERB`; `aspect` is `Imp` (82) or `Perf` (47); the three stem columns are the past (infinitive/aorist/imperfect) stem, the present stem (e.g. `двигн`, `пиш` is derived) and the optional l-participle stem; `irr` verbs leave `stem_past` and `stem_pres` empty but must give `stem_lpart`. Reflexive lemmas end in `ся`. |
| `verb_paradigms/<class>.tsv` | `slot`, `stem`, `ending`, `rule`, `primary`, `source` | Regular conjugation endings: `verb-1`, `verb-2`, `verb-3t`, `verb-3n`, `verb-4` (each 37 rows: 36 primary slots + 1 secondary imperfect 3pl `-хуть`) and `lpart.tsv` (9 rows, `Number`×`Gender` of the l-participle, shared by every verb). 194 rows in total. `stem` names one of `past`, `pres`, `lpart`; the stem value `lpart` is allowed only in `lpart.tsv`. |
| `verb_forms.tsv` | `lemma`, `slot`, `form`, `primary`, `source` | Explicit forms of the 5 irregular verbs (`быти` 55 rows, `ити` 35, `поити` 35, `речи` 37, `хотѣти` 37; 199 rows in total): the athematic present, imperative and past system plus non-l-participle forms. Irregular verbs must have rows here and must leave `stem_past`/`stem_pres` empty; regular verbs must not have rows here. |
| `alternations.tsv` | `rule_id`, `operator`, `pattern`, `description`, `source` | The 14 stem-alternation rule ids referenced by `rule` cells: nominal `velar1`, `velar2`, `jo_other`, `jo_voc`, `ja_hush`; verbal `velar1_v`, `ja_velar`, `jot`, `iv_1`, `iv_3`, `iv_impf`, `iv_ppp`, `yat_impf`, `nu_ppp`. `operator` names a Python function in `oldrus.phonology.OPERATORS`. |

## Slot strings

A `slot` is a `|`-separated list of UD feature keys in the canonical order of
`oldrus.features.feature_table()`:

- nouns: `Case=Nom|Number=Sing`
- adjectives (and `единъ`): `Case=Nom|Number=Sing|Gender=Masc|Definite=Ind`
- pronouns/numerals in `pronouns.tsv`: the same keys plus `Person=3` for the
  personal pronoun `онъ`.
- verb finite forms: `Number=Sing|Person=1|Tense=Pres|Mood=Ind|VerbForm=Fin`
  (aorist `Tense=Aor`, imperfect `Tense=Impf`, imperative
  `Number=Plur|Person=2|Mood=Imp|VerbForm=Fin`, incl. the 1st-person
  cohortative `Number=Dual|Person=1|Mood=Imp|VerbForm=Fin`).
- participles: `Tense=Pres|Voice=Act|VerbForm=Part` (present active),
  `Tense=Pres|Voice=Pass|VerbForm=Part`, `Tense=Past|Voice=Act|VerbForm=Part`
  (past active; the l-participle adds `Number` and `Gender`), and the past
  passive `Tense=Past|Voice=Pass|VerbForm=Part`.
- The infinitive is the lemma itself (`VerbForm=Inf`) and is not stored in a
  table. Every form of a reflexive verb gets `ся` appended.

The loader parses every slot with `Morph.from_slot`, so an unknown feature
name, unknown value or malformed component aborts loading.

## Semantics

- **Stem (nominal).** A noun/adjective lemma is its dictionary form (Nom.Sg,
  with `Gender=Masc|Definite=Ind` for adjectives). The stem is recovered from
  the paradigm's *primary base row* (Nom.Sg) after applying that row's `rule`;
  the row must regenerate the lemma exactly, otherwise loading fails. Example:
  `вълкъ` − `ъ` = `вълк`; `свѣча` with the `ja_hush` base row yields stem `свѣч`
  (ending `я` → written `а`).
- **Stems (verbal).** Each of the 36 regular slots selects `past`, `pres` or
  `lpart` (`verb-4` builds its imperative, present participles and imperfect
  from the present stem, its aorist and past participles from the past stem).
  `lpart.tsv` rows select `lpart`, which for most verbs equals
  the past stem and for a few is listed explicitly (`вести` l-part `велъ`,
  `плести` → `плелъ`); the l-participle stem defaults to `stem_past` when
  `stem_lpart` is empty.
- **Form.** Each paradigm row computes `operator(stem, ending)`; a `rule`
  cell may be empty (identity). Operators act only when their condition holds
  on the stem/ending, so the same row serves stems of different final
  consonants (e.g. `velar2` changes `к/г/х` but leaves `добр` alone).
  Operators are documented in `src/oldrus/phonology.py`.
- **Primary.** Each slot of a paradigm (respectively, each `(lemma, slot)` of
  `pronouns.tsv` or `verb_forms.tsv`) has exactly one `primary=1` row;
  additional rows with `primary=0` are attested secondary variants (`домъ`
  Dat.Sg `домови` primary, `дому` secondary; imperfect 3pl `-ху` primary,
  `-хуть` secondary). Generation returns the primary row unless `--all` is
  asked; analysis returns every row, primary first, and prints `[secondary]`.
  The `Form.rule` reported by the engine is empty when the operator made no
  change, even if the row names a conditional rule.
- **Empty ending** (`""` in the `ending` column) means a zero ending (e.g.
  aorist 2sg/3sg `несе`, 3pl ``; `быти` `бы`).
- **L-participle and analytic tenses.** The l-participle is generated from
  `lpart.tsv` (9 Number×Gender rows). The perfect (`l-participle + present of
  быти`) and pluperfect (`l-participle + imperfect of быти`) are composed by
  `oldrus.verbal.periphrastic` / `oldrus phrase`, from the same tables.
- **Yer deletion inside the stem** (Havlík's law) is **not** modelled:
  lemmas whose oblique forms drop an internal weak yer (e.g. `пѣвець` →
  `пѣвьца`) are deliberately left out of the lexicon and belong to M4. The
  tables keep a fixed stem.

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
  - `WIKT-ORV` — the row/form/lemma was extracted from the rendered Wiktionary
    Old East Slavic declension or `orv-conj` conjugation template on
    2026-12-23 (CC BY-SA 4.0; see `docs/references.md` for what this does and
    does not imply). All 16 nominal paradigm files, `pronouns.tsv`, 78 nominal
    lemma rows (64 noun/adjective + 14 pronoun/numeral), 29 verb lemma rows
    and all 199 explicit irregular verb form rows carry it.
  - `IVANOV-1990` — regular class assignment and the regular verb ending
    tables (`verb_paradigms/*.tsv`, `lpart.tsv`) following the historical
    grammars; `notes` marks class assignments as **not** individually checked
    against a Wiktionary template at extraction time. 100 verb lemma rows and
    the 9 verbal alternation rules carry it.
- Tables are data licensed CC BY 4.0; the code that reads them is MIT.
  The dev-time extraction scripts are not part of the package.

## Validation

`oldrus.lexicon.Lexicon.load()` performs structural validation on every load
(columns, slot syntax, source keys, rule ids/operators, unique primary per
slot, base row, stem agreement, pronoun rows matching entries, canonical
lemmas). Verb tables add: `verbs.tsv` one row per lemma, `pos=VERB`, known
paradigm, `aspect` ∈ `{Imp, Perf}`, stems required for regular verbs and
forbidden for `irr`; `verb_paradigms` known stem names, `lpart` stem only in
`lpart.tsv`, `lpart.tsv` rows carrying `Gender`; `verb_forms.tsv` rows only
for `irr` verbs and each row carrying `VerbForm`. `tests/test_grammar_tables.py`
additionally checks that every `source` key is documented in
`docs/references.md`, and deliberately corrupts copies of the tables to
confirm each error is rejected.

Cross-check performed at build time (dev scripts, not shipped):
- M1: all 64 Wiktionary-sourced noun/adjective lemmas (1 692 slots) compared
  against the rendered Wiktionary tables — 0 mismatches.
- M2: 61 Old East Slavic verb pages were inspected during extraction; all 29
  template-backed verbs in `verbs.tsv` (24 regular + 5 irregular) were
  compared on their 36 core slots (1 028 slot comparisons) — 828 (80.5 %)
  match the template's primary variant, 12 verbs match on all 36 slots; the
  17 others differ only systematically (East Slavic contracted imperfect,
  present-stem i/ну imperfect, `-ть`, `-ша`, dual variant ordering, hushing
  orthography) or on individual template quirks recorded in `notes`. The
  breakdown is in `docs/design.md` (M2 data outcome) and
  `docs/releases/v0.2.0.md`.

Status: M2 (v0.2.0): nominal and verbal tables populated and validated.
