# Grammar tables (`grammar/`)

Declarative, citable source of truth for `oldrus` inflection. Nothing here
yet — the skeleton lands in **M1** (see `docs/design.md` §5, §10).

Planned files:

| File | Contents |
| --- | --- |
| `lemmas.tsv` | Core lexicon: `lemma`, `pos`, `paradigm`, `gender`, `aspect`, `gloss_en`, `gloss_zh`, `source`, `notes` |
| `paradigms/<class>.tsv` | `slot` (UD-style, e.g. `Case=Nom|Number=Sing`), `ending`, `rule` (optional alternation id), `source` |
| `alternations.tsv` | `rule_id`, `operator`, `from`, `to`, `condition`, `source` |

Conventions:

- Every row carries a `source` key from `docs/references.md`; tests in M1
  reject rows with an unknown or empty source.
- Tables are UTF-8, tab-separated, NFC; `#` lines are comments.
- The empty string as `ending` means a zero ending.
- Tables are data (CC BY 4.0); the code that reads them is MIT.

Status: **not populated** (M0). Nothing in this directory is a grammar claim yet.
