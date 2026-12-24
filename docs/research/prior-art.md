# Prior art and positioning — Old Russian morphology tooling

- Survey date: **2026-12-23**
- Question: is there already an open, pip-installable, rule-based engine for
  Old Russian (11th–14th c.) that both **generates** and **analyses**
  inflected forms from a citable grammar? If not, where does `oldrus` fit and
  what must it avoid re-building?
- Method: GitHub / PyPI / web survey for Old Russian and Old Church Slavonic
  morphology tools, corpora and treebanks; repository licence files and
  dataset pages checked on the date above unless marked *to verify*.
- Raw findings are summarised here; counts and licences drift — re-check
  before citing.

## Bottom line

1. **No permissively licensed, pip-installable Old Russian
   generation+analysis engine was found.** The closest resources are
   (a) linguistic treebanks under CC BY-SA / CC BY-NC-SA, (b) web corpora
   with custom terms, (c) research prototypes with NooJ dependency, no
   licence, or an OCS (not Old Russian) target.
2. Existing **Old Russian** tools are either site-bound (`manuscripts.ru`),
   tied to the NooJ platform under GPL-2.0 (`oldrus_morf`), or research
   code without a clear licence. None exposes a small, cited, executable
   paradigm inventory usable from Python in one `pip install`.
3. **OCS is not Old Russian.** Many "Old Slavic" NLP models (PROIEL, CLTK,
   OldSlavNet, OldChurchSlavonicFST, OCS lemmatizers) target Old Church
   Slavonic, whose inflection differs in the details that matter for a
   generator. They are comparison points, not substitutable prior art.
4. Therefore the gap is real but narrow: a **small, transparent, MIT,
   rule-based Old Russian engine with per-paradigm provenance**, evaluated
   honestly on the one openly licensed Old Russian treebank, plus a
   machine-checked fragment of the phonology (Havlík's law) in Lean 4.
   Value is in transparency, teachability, provenance and formal sharpness —
   not in beating neural taggers on raw accuracy.

## 1. Treebanks and evaluation data

| Resource | Content | Size (shown 2026-12-23) | Licence | Use in `oldrus` |
| --- | --- | --- | --- | --- |
| [UD Old East Slavic Birchbark](https://github.com/UniversalDependencies/UD_Old_East_Slavic-Birchbark) | Birchbark letters, Old Russian / Old Novgorod, 11th–15th c. | 3,399 sentences / 29,676 tokens | CC BY-SA 4.0 | **Primary evaluation set (M3)**, fetched by script, never bundled |
| [UD Old East Slavic TOROT](https://github.com/UniversalDependencies/UD_Old_East_Slavic-TOROT) | Old East Slavic (Old Russian) corpus | 26,496 sentences / 246,850 tokens | CC BY-NC-SA 4.0 | Local non-commercial sanity checks only |
| [UD Old East Slavic RNC](https://github.com/UniversalDependencies/UD_Old_East_Slavic-RNC) | Middle Russian (RNC historical subcorpus) | 6,047 sentences / 168,064 tokens | CC BY-SA 4.0 *(verify in repo)* | Out of period; not a primary source |
| [UD Old Church Slavonic PROIEL](https://github.com/UniversalDependencies/UD_Old_Church_Slavonic-PROIEL) | Old Church Slavonic (Codex Marianus etc.) | 22,628 sentences / 198,843 tokens | CC BY-NC-SA 4.0 | Comparison only; OCS |

Consequence: the only openly licensed, period-appropriate, *and* commercially
usable gold data is Birchbark (CC BY-SA 4.0 — attribution and share-alike
apply to derived annotation material; aggregate metrics are fine). The treebank
is one genre and skewed to Old Novgorod: this limitation is stated in
`docs/design.md` §8 and must appear in every evaluation report.

## 2. Corpora and web resources

| Resource | What it is | Licence / terms (checked 2026-12-23) | Consequence |
| --- | --- | --- | --- |
| [manuscripts.ru](https://manuscripts.ru/) — Древнерусский корпус | Old Russian text corpus with a morphological analyzer; funded by РГНФ/РФФИ | Site states that materials may be freely copied **with attribution and a link**; no open-source code licence found; the analyzer is not offered as an installable package | Reference and manual cross-check only; do not copy analyzer code or data tables |
| [gramoty.ru](https://gramoty.ru/) | Complete editions of birchbark letters with translations, НИУ ВШЭ / Институт славяноведения РАН | © 2023 per site footer; no open licence | Citation / manual check only; never bundled |
| [RNC](https://ruscorpora.ru/) | National Corpus of Russian, historical subcorpora | Access terms restrict bulk reuse | Not used for bundling |

## 3. Software and models

| Tool | Language / task | Dependency | Licence (checked 2026-12-23) | Relation to `oldrus` |
| --- | --- | --- | --- | --- |
| [kamivao/oldrus_morf](https://github.com/kamivao/oldrus_morf) | Old Russian morphological analyzer for the NooJ platform | NooJ (external desktop platform) | GPL-2.0 (repo) | Closest Old Russian prior art; not pip-installable; GPL-2.0 code must **not** be copied into MIT `oldrus` — reimplement from cited grammars |
| [yvesscherrer/lstmtagger](https://github.com/yvesscherrer/lstmtagger) | Neural POS/morph tagging + lemmatization for historical Slavic | Python + trained models | **No licence file found** → all rights reserved | Idea only; no code or weights reused |
| [Innokentii-Smirnov/OldChurchSlavonicFST](https://github.com/Innokentii-Smirnov/OldChurchSlavonicFST) | Finite-state morphology for Old Church Slavonic | FST runtime | *to verify* (repo) | OCS, not Old Russian; shows FST approach exists for the sister language |
| [npedrazzini/OldSlavNet](https://github.com/npedrazzini/OldSlavNet) | Neural lemmatization/tagging for Old Church Slavonic | Python + models | MIT *(verify in repo)* | OCS; not Old Russian |
| [usmannawaz01/Old-Church-Slavonic-Lemmatizer](https://github.com/usmannawaz01/Old-Church-Slavonic-Lemmatizer) | OCS lemmatizer | Python | *to verify* | OCS; small project (0 stars on survey date) |
| [cltk/old_church_slavonic_ccmh](https://github.com/cltk/old_church_slavonic_ccmh) | CLTK models/corpus for OCS | CLTK | NOASSERTION on GitHub | OCS corpus/models inside CLTK; not Old Russian |
| [pod-o-mart/slavic_diachronic_glossword](https://github.com/pod-o-mart/slavic_diachronic_glossword) | Diachronic Slavic glossing/annotation tool | own stack | *to verify* | Annotation aid, not an inflection engine |
| [eduard-schaf/VarangianRus](https://github.com/eduard-schaf/VarangianRus) | Research repository on early Rus text (2017) | — | *to verify* | Not an installable morphology engine |
| [vintagentleman/scat-toolkit](https://github.com/vintagentleman/scat-toolkit) | Annotation tooling for Slavic/historical text | — | *to verify* | Not an inflection engine |
| [Maximkou1/birchbark-restoration](https://github.com/Maximkou1/birchbark-restoration) | Birchbark text restoration | Python | Apache-2.0 | Orthographic restoration, not morphology; different task |
| [npedrazzini/PreModernSlavic-NLP](https://github.com/npedrazzini/PreModernSlavic-NLP) | Model collection for pre-modern Slavic NLP | Python | *to verify* | Model hub; neural, not rule-based; inspect for evaluation comparability only |
| UT Austin LRC, *Introduction to Old Russian* (online textbook) | Teaching grammar with paradigms and vocabulary | web | © UT Austin; not a dataset | Cross-check for textbook paradigm descriptions; not copied wholesale |

"*to verify*" means the repository was found and inspected on the surface but
the licence file was not confirmed on the survey date; no reuse is planned
from any such repository.

## 4. What is missing (the gap `oldrus` fills)

- An **Old Russian** (not OCS) morphological engine that is:
  - installable from PyPI, pure Python, no desktop platform (unlike NooJ);
  - **permissively licensed** (MIT) for code, with grammar data under CC BY 4.0;
  - **bidirectional**: generation *and* analysis from the same paradigm tables;
  - **provenanced**: every ending/alternation row cites a scholarly source
    (a feature absent from the tools found);
  - evaluated against openly licensed Old Russian gold data with a stated
    protocol and limitations;
  - carrying a **machine-checked** core (Lean 4 Havlík model) — no surveyed
    tool does this.
- Existing assets remain useful: UD Birchbark for evaluation, `manuscripts.ru`
  and `gramoty.ru` for manual checks (within their terms), the NooJ analyzer
  and neural taggers as qualitative comparison points in related work.

## 5. Design consequences adopted

1. Evaluate on **UD Old East Slavic Birchbark**, downloaded by
   `scripts/fetch_eval.py`; never bundle treebank files; respect CC BY-SA
   attribution/share-alike for anything derived from annotations.
2. TOROT / PROIEL: local-only sanity checks, non-commercial, never bundled.
3. Do **not** copy code/tables from `oldrus_morf` (GPL-2.0), CLTK, or
   unlicensed repositories; write paradigms from cited grammars and cite keys.
4. Avoid the term "Old Slavic" for `oldrus`; always say **Old Russian
   (11th–14th c.)** and explicitly distinguish OCS.
5. Include a Related work section (README + docs) listing what exists, its
   licence and why `oldrus` differs — the portfolio value is in the honest map
   of the field.
6. Re-verify licences and repository claims before any public release note
   that names a third party; mark unverified items as such.
