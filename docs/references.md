# References

Keys used in `grammar/` `source` columns and in `docs/design.md`.
Entries marked **†** were compiled from memory of the standard literature
and have **not** been checked against a library catalogue or the printed
page — verify edition, year and page before citing in a publication or
putting page numbers into grammar tables. Repository/URL entries were checked
on 2026-12-23 unless noted.

## Grammars and handbooks (candidates for paradigm sourcing)

- **[ZALIZNYAK-2004]** † Зализняк А. А. *Древненовгородский диалект*. —
  2-е изд., перераб. с учётом находки 1995–2004 гг. — М.: Языки славянской
  культуры, 2004. — Old Novgorod dialect, including accentology; the main
  modern reference for birchbark morphology.
- **[ZALIZNYAK-1967]** † Зализняк А. А. *Русское именное словоизменение*. —
  М.: Наука, 1967. — Inflection classes and accent paradigms of Russian
  nominals; used for class terminology.
- **[IVANOV-1990]** † Иванов В. В. *Историческая грамматика русского языка*.
  — 3-е изд., перераб. и доп. — М.: Просвещение, 1990. — Standard textbook
  for Old Russian nominal/verbal inflection and sound changes.
- **[BORKOVSKY-KUZNETSOV-1963]** † Борковский В. И., Кузнецов П. С.
  *Историческая грамматика русского языка*. — М.: Изд-во АН СССР, 1963. —
  Classic historical grammar (edition/year to verify).
- **[KIPARSKY-1967]** † Kiparsky V. *Russische historische Grammatik*.
  Bd. II: *Die Entwicklung des Formensystems*. — Heidelberg: Winter, 1967. —
  Detailed history of the Russian inflectional system.
- **[SCHENKER-1995]** † Schenker A. M. *The Dawn of Slavic: An Introduction
  to Slavic Philology*. — New Haven: Yale University Press, 1995. —
  Historical phonology and morphology of Slavic, including East Slavic.
- **[LUNT-2001]** † Lunt H. G. *Old Church Slavonic Grammar*. — 7th rev.
  ed. — Berlin: Mouton de Gruyter, 2001. — OCS only; used for contrasts
  where Old Russian differs from OCS, never as an Old Russian source.

## Paradigm-table extraction source (secondary)

- **[WIKT-ORV]** English Wiktionary, *Old East Slavic* entries and their
  inflection templates (`Template:orv-decl-noun-*`, `Template:orv-decl-adj*`,
  `Template:orv-decl-pron*`, …). <https://en.wiktionary.org/> — text is
  licensed CC BY-SA 4.0 (checked 2026-12-23). The M1 files
  `grammar/paradigms/*.tsv`, `grammar/pronouns.tsv` and the rows marked
  `WIKT-ORV` in `grammar/lemmas.tsv` were extracted on 2026-12-23 from the
  *rendered* declension tables of the Old East Slavic entries, through the
  MediaWiki API, by a one-off developer script that is **not** part of the
  package (the engine never accesses the network). Wiktionary is a
  community-edited secondary source: forms should be cross-checked against
  the grammars above before scholarly citation. Templates were the only
  practical per-slot source found; see `docs/research/prior-art.md`.
  Lemmas whose class is marked `IVANOV-1990` in `lemmas.tsv` were **not**
  individually found in a Wiktionary template at extraction time and carry a
  regular class assignment only.

## Yer fall (Havlík's law)

- **[HAVLIK]** † Havlík A. (1889) — origin of the law; exact bibliographic
  details (journal, volume, pages) to verify before citing. Descriptive
  statements follow [ZALIZNYAK-2004] and [IVANOV-1990].
- The Lean 4 statement at M4 is an **abstract model** of the rule as given
  in the grammars above; it is not presented as a historical-phonology
  theory of all dialectal outcomes.

## Treebanks and evaluation data (not bundled; see `research/prior-art.md`)

- **[UD-BIRCHBARK]** Universal Dependencies, *UD Old East Slavic Birchbark*
  treebank. <https://github.com/UniversalDependencies/UD_Old_East_Slavic-Birchbark>
  — licence CC BY-SA 4.0 (checked 2026-12-23). Primary evaluation data (M3).
- **[UD-TOROT]** Universal Dependencies, *UD Old East Slavic TOROT*.
  <https://github.com/UniversalDependencies/UD_Old_East_Slavic-TOROT> —
  licence CC BY-NC-SA 4.0 (checked 2026-12-23). Local sanity checks only; not
  bundled, no non-commercial offending use.
- **[UD-PROIEL]** Universal Dependencies, *UD Old Church Slavonic PROIEL*.
  <https://github.com/UniversalDependencies/UD_Old_Church_Slavonic-PROIEL> —
  CC BY-NC-SA 4.0 (checked 2026-12-23). OCS, comparison only.
- **[UD-RNC]** Universal Dependencies, *UD Old East Slavic RNC* —
  RNC-derived historical treebank; check the repository licence before use
  (recorded as CC BY-SA 4.0 in the survey; verify).
- Token/sentence counts recorded in the survey are those shown by the
  respective repositories on 2026-12-23; they change with releases.

## Web corpora and manuscript editions (reference only, not redistributable)

- **[MANUSCRIPTS-RU]** *Древнерусский корпус* on <https://manuscripts.ru/>
  — corpus and morphology for Old Russian; the site permits free copying of
  its materials with attribution and a link (site terms checked 2026-12-23);
  project funded by РГНФ/РФФИ per the site. Not software we can depend on;
  no code licence found.
- **[GRAMOTY-RU]** *Древнерусские берестяные грамоты*,
  <https://gramoty.ru/> — НИУ ВШЭ / Институт славяноведения РАН, © 2023 per
  the site footer (checked 2026-12-23). Manual verification and citation only.
- **[RNC]** Национальный корпус русского языка, <https://ruscorpora.ru/> —
  access terms restrict bulk reuse; not used for bundling.

## Own related projects (ecosystem conventions only)

- `yasno-corpus`, `yasno-drill`, `yasno-reader` — Russian stress/lexicon
  learner tooling by the same author; source of the `stress` column
  convention (1-based character index) and of the MIT + tested-release
  workflow. They are modern Russian / general Russian projects, not Old
  Russian, and are not linguistic sources for Old Russian.
