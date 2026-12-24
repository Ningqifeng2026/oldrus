# Evaluation on UD Old East Slavic (Birchbark)

*Run: 2026-12-24 · engine: oldrus 0.3.0 · lexicon: 371 lemmas (206 NOUN, 21 ADJ,
11 PRON, 4 NUM, 129 VERB) · report produced by `oldrus eval --json`.*

The evaluation is a diagnostic of the declarative engine, not a leaderboard:
the core lexicon is small while the treebank has several thousand lemmas, so
the report answers three questions — *how much of the treebank does the
lexicon cover*, *does the engine analyse and generate the right forms for the
covered tokens*, and *what exactly is missed*.

## Data

| | |
|---|---|
| Treebank | [`UD_Old_East_Slavic-Birchbark`](https://github.com/UniversalDependencies/UD_Old_East_Slavic-Birchbark) (RNC Corpus of Birchbark Letters, 1025–1500) |
| Commit | `4a0032d6194bd9e7489df917868e87e14d94a9c2` (2026-11-10) |
| Licence | CC BY-SA 4.0 (the treebank is not redistributed with `oldrus`) |
| Files | `orv_birchbark-ud-{train,dev,test}.conllu` + `LICENSE.txt` + `README.md` |
| Size | 29 676 tokens, 1 197 documents; train 9 438 / dev 10 114 / test 10 124 tokens |

The data is fetched by `scripts/fetch_eval.py`, which pins the commit and
writes SHA-256 checksums to `eval_data/UD_Old_East_Slavic-Birchbark/MANIFEST.json`
(the directory is ignored by git).  `--verify` re-checks the local copy.

```console
$ python scripts/fetch_eval.py
$ oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark
$ oldrus eval --data eval_data/UD_Old_East_Slavic-Birchbark --json --out report.json
```

## Protocol

The full protocol is documented in the docstring of `src/oldrus/evaluate.py`;
in short:

* **Tokens.** Multi-word ranges and empty nodes are skipped.  Only content
  parts of speech are scored (`NOUN, ADJ, PRON, DET, NUM, VERB, AUX, PROPN`).
  Tokens flagged `Fragment=Yes`/`Typo=Yes`, abbreviations with a titlo
  (`сн҃ъ`) and lacunae with anything other than letters after removing
  editorial brackets/dots/colons are excluded and counted.
* **Normalisation.** Gold FORM and LEMMA are folded with `eval_normalize`
  (a superset of `oldrus.orthography.normalize` that also folds `ѹ/ꙋ→у`,
  `ѡ/ѻ→о`, `ѿ→от`, `ѳ→ф`, `ѕ/ꙅ→з`, `ӏ→и`, `ѣ` kept).  The same function is
  applied to generated forms.
* **Coverage** — share of scored tokens whose gold lemma maps onto a
  core-lexicon lemma: exact after normalisation, or (adjectives, whose gold
  lemma is the long form) after stripping `-ыи/-ии/-ои` and restoring the
  short ending `-ъ/-ь`.
* **UD → engine features.** `Tense=Imp→Impf`, `Tense=Pqp→Plup`,
  `VerbForm=PartRes`→ the l-participle slot (`VerbForm=Part|Tense=Past|Voice=Act`
  with Gender and Number), `Variant=Short→Definite=Ind` and absence of
  `Variant` on an adjective → `Definite=Def`.  Present forms of *быти* and
  imperatives carry no `VerbForm`/`Tense` in the treebank and are treated as
  finite forms.  `Number=Count`, `Mood=Cnd`, `Tense=Fut`, `Voice=Mid` on
  finite verbs, participle agreement (oblique cases), `VerbForm=Conv` and
  comma-separated ambiguous values are **not** modelled and are counted as
  such instead of being scored.  Features the treebank does not annotate are
  *unspecified*: a slot matches when every annotated feature agrees.
* **Analysis** — share of covered tokens whose gold (lemma, slot) is among the
  analyses of the gold FORM (`recall@all`), and the share of the candidate set
  that agrees with the gold (`precision`, ranking-independent).
* **Generation** — share of covered tokens whose gold FORM equals a form the
  engine generates for the gold (lemma, FEATS) pair.
* **Features** — micro P/R/F1 over `Feature=Value` pairs, comparing the gold
  slot with the best candidate (`f1`) and with the first candidate
  (`top1_f1`), restricted to the feature keys the treebank annotates.

## Results

### Token selection

| | tokens |
|---|---:|
| all tokens | 29 676 |
| **scored** | **14 228** |
| excluded: punctuation `PUNCT` | 4 359 |
| excluded: function words (`ADP` 3 694, `CCONJ` 2 052, `PART` 860, `ADV` 392, `SCONJ` 371, `INTJ` 2) | 7 371 |
| excluded: `SYM` 131, `X` 1 833 | 1 964 |
| excluded: lacunae (hyphens, ellipses, digits) | 906 |
| excluded: abbreviations (titlo) | 842 |
| excluded: `Fragment`/`Typo` flags | 0 |
| excluded: no lemma | 6 |

### Coverage

| UPOS | covered / scored | rate |
|---|---:|---:|
| NOUN | 947 / 4 921 | 19.2 % |
| ADJ | 85 / 864 | 9.8 % |
| PRON | 0 / 1 378 | 0.0 % |
| DET | 357 / 720 | 49.6 % |
| NUM | 72 / 650 | 11.1 % |
| VERB | 543 / 2 608 | 20.8 % |
| AUX | 369 / 378 | 97.6 % |
| PROPN | 26 / 2 709 | 1.0 % |
| **all scored** | **2 399 / 14 228** | **16.9 %** |
| without proper nouns | 2 373 / 11 519 | 20.6 % |

Lemma mapping: exact 2 274, adjective long→short 121, yer variant 4, missing
11 829.  Coverage misses are 8 910 lexicon gaps, 2 683 proper names (not
targeted) and 236 orthographic variants (the lemma is in the lexicon only
after folding `ѣ→е` or dropping yers).

### Analysis and generation (covered tokens, 2 233 with a modelled slot)

| metric | value |
|---|---:|
| analysis recall@all | 58.4 % (1 305 / 2 233) |
| analysis recall (slot exists in the paradigm) | 59.2 % (1 305 / 2 206) |
| candidate precision (gold lemma + slot / candidates) | 33.0 % (1 406 / 4 260) |
| lemma precision (gold lemma / candidates) | 98.4 % |
| generation accuracy on gold (lemma, FEATS) | 58.6 % (1 308 / 2 233) |
| features micro-F1, best candidate | 93.7 % (P 94.3 / R 93.0) |
| features micro-F1, first candidate | 75.7 % (P 76.3 / R 75.2) |

Generation by POS: ADJ 64.9 % (50/77), AUX 65.0 % (210/323), DET 71.9 %
(253/352), NOUN 57.6 % (526/914), NUM 55.6 % (40/72), PROPN 46.2 % (12/26),
VERB 46.3 % (217/469).

By case: Nom 63.7 % (188/295), Gen 70.9 % (263/371), Dat 70.2 % (125/178),
Acc 59.2 % (225/380), Ins 21.7 % (15/69), Loc 43.0 % (55/128), Voc 50.0 % (9/18).

By number: Sing 60.7 % (1 106/1 821), Plur 44.9 % (119/265), Dual 55.6 %
(15/27).

By declension class (selected): o-m 55.1 % (136/247), o-n 77.6 % (118/152),
a-f 54.6 % (65/119), ja-f 54.4 % (43/79), jo-m 43.1 % (44/102), i-f 62.2 %
(51/82), i-m 54.5 % (12/22), u-m 58.2 % (32/55), r-f 45.0 % (9/20), s-n 38.5 %
(10/26), n-n 30.4 % (7/23), t-n 75.0 % (3/4), pron 68.8 % (291/423),
irr 57.5 % (288/501), verb-1 46.7 % (14/30), verb-2 0.0 % (0/3),
verb-3t 29.3 % (34/116), verb-4 64.1 % (91/142).

### By period (`# date_created`)

| period | scored tokens | coverage | analysis recall | generation |
|---|---:|---:|---:|---:|
| 11th c. | 256 | 10.2 % | 68.0 % | 68.0 % |
| 12th c. | 5 246 | 15.7 % | 59.5 % | 59.9 % |
| 13th c. | 2 266 | 16.4 % | 52.4 % | 52.4 % |
| 14th c. | 4 448 | 17.7 % | 58.9 % | 58.9 % |
| 15th c. | 2 012 | 19.4 % | 60.1 % | 60.1 % |

Coarse buckets: 11th–12th c. coverage 15.4 %, generation 60.2 %; 13th–14th c.
17.3 %, 56.9 %; 15th c.+ 19.4 %, 60.1 %.  Coverage grows with time (the
lexicon is Early Old Russian), accuracy on covered tokens is flat.

**Find-site stratification is not possible.**  The treebank does not annotate
the excavation site (the `newdoc id` is only a sequence number such as
`texts/birchbark/002`), so the planned "find-site group" stratum is replaced
by a document-level stratum: 1 197 documents, 208 of them with ≥ 20 scored
tokens (median 28), the worst being `texts/birchbark/059` (21 tokens, 19.0 %
coverage, 0 % generation).

### Error categories (generation, 925 failures)

| category | tokens | meaning |
|---|---:|---|
| `stem_alternation` | 386 | stem differs (alternation, different stem vowel, dialectal stem) |
| `ending` | 374 | same stem, different ending |
| `orthographic_variant` | 138 | equal after folding `ѣ→е` and dropping yers |
| `slot_not_generated` | 27 | the slot does not exist in the paradigm (e.g. aorists annotated `Tense=Past`) |

Unmodelled gold features (434 covered tokens): `Tense=Fut` 71, `Number=Count`
21, participle agreement 21, `Mood=Cnd` 10, ambiguous `Case` 9, `PartRes`
without Gender/Number 8, missing Case/Number 7, missing Case/Number/Gender 7,
`VerbForm=None` 5, missing Person/Number 2.

### Most frequent lemmas outside the lexicon

`язъ` (PRON, 441), `гривна` (NOUN, 343), `ты` (PRON, 323), `куна` (NOUN, 242),
`взяти` (VERB, 198), `тотъ` (DET, 176), `и` (PRON, 166), `полъ` (NOUN, 161),
`ся` (PRON, 134), `рожь` (NOUN, 110), `поклонъ` (NOUN, 110), `прислати`
(VERB, 93).

## Findings

1. **The lexicon, not the engine, is the bottleneck.**  83 % of scored tokens
   are uncovered, and 8 910 of the 11 829 misses are pure lexicon gaps (only
   236 are orthographic variants).  Pronouns are at 0 %: `язъ`, `ты`, `и`,
   `ся` alone account for > 1 000 tokens.
2. **On covered tokens the engine gets ~59 % of the forms right.**  The
   remaining errors are split almost evenly between endings (374) and stem
   alternations (386), with 138 orthographic-only differences.  The candidate
   set is large (4 260 candidates for 2 233 tokens, i.e. ~1.9 per token) and
   only a third of it agrees with the gold — ranking is as important as
   recall (best-candidate F1 93.7 % vs first-candidate 75.7 %).
3. **Old Novgorod endings are the single largest ending gap.**  The treebank
   writes Nom sg of o-stems in `-е/-о` (`попе`, `звѣре`, `соколо`, `сино`),
   Acc pl of a-stems in `-ѣ/-е` (`козе`), 3 sg present without `-ть` (`везе`,
   `иде`), 3 pl in `-ѧ` (`приходѧ`), 2 sg `-ши` with `ц` (`хоцьши`) and dual
   in `-е` (`есве`); the engine generates the standard Old Russian forms.
4. **Instrumental singular is systematically different**: the engine writes
   `-ъмь` (`братъмь`, `волосъмь`, `серебръмь`), the treebank `-омь/-омъ`
   (`братомь`, `волосомо`, `серебромъ`) — Ins accuracy is only 21.7 %.
5. **`слово` is generated as an s-stem** (`словеси`, `небесьмь`) while the
   treebank treats `слово`/`небо` as o-stems (`слову`, `небомъ`); the s-n
   class is 38.5 % and n-n 30.4 %.
6. **`быти`**: the enclitic present `е` and the variants `есме/есмо` are not
   generated; `AUX` coverage is 97.6 % but generation is 65.0 %.
7. **Treebank conventions**: 59 aorist forms are annotated
   `Tense=Past|VerbForm=Fin` (`писа`, `каза`, `бꙑ`, `бꙑша`, `дарова`), which
   the engine does not model (27 end up as `slot_not_generated`); imperative
   `бѫди` is annotated `Person=3`.
8. **Orthographic conventions**: the engine inserts yers where the treebank
   does not (`шьло` vs `шло`, `кънигами` vs `книгами`), and `бити` is
   `бию/биеть` in the engine vs `бью/бьѥ` in the treebank.

## Limitations

* Find-site is not annotated upstream (see above).
* Abbreviations (842 tokens with titlo) and lacunae (906) are excluded; the
  evaluation therefore does not cover the hardest spelling layer.
* `Tense=Past|VerbForm=Fin` aorists are counted as unmodelled rather than
  mapped onto `Aor` — this is a treebank convention difference, not an engine
  error, and is reported separately.
* Candidate precision is ranking-independent: a candidate set that contains
  the right analysis plus syncretic alternatives scores the same as one with
  the right analysis alone.

## Follow-ups

* Lexicon: add the pronouns (`язъ`, `ты`, `и`, `ся`, `тотъ`), the frequent
  birchbark nouns (`гривна`, `куна`, `полъ`, `рожь`, `поклонъ`) and verbs
  (`взяти`, `прислати`).
* Paradigms: optional Old Novgorod variants (Nom sg `-е/-о`, Acc pl `-ѣ`,
  3 sg `-е`, 3 pl `-ѧ`), Instrumental sg `-омь` variant, s-stem assignment of
  `слово`/`небо` to be reviewed against the treebank, enclitic `е` of `быти`.
* Evaluation: add a `Tense=Past|VerbForm=Fin` → `Aor` mapping behind a flag so
  the treebank convention can be measured separately.
