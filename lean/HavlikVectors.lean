import OldRus.Havlik

/-!
# Golden vectors for Havlík's law

`lake env lean --run HavlikVectors.lean` evaluates the Lean model
(`OldRus.late`) on two word lists and writes `havlik_vectors.json`:

* `vectorWords` — curated words covering the configurations of the rule
  (word-final yers, chains of yers, yers before full vowels, `ѣ`, words
  without yers);
* `lexicon_words.txt` — every distinct surface form of the `oldrus` lexicon
  (written by `scripts/export_havlik_words.py`, one word per line).

The Python implementation `oldrus.phonology.yer_fall` is checked against
that file by `tests/test_havlik.py`, so a change to either implementation
breaks the test unless both are updated and the file is regenerated.
-/

open OldRus

/-- Curated early-layer words covering the configurations of the rule:
word-final yers, chains of yers, yers before full vowels, yers separated by
full vowels, `ѣ` next to yers, words without yers. -/
def vectorWords : List String := [
  "вълкъ", "вълка", "вълкомь", "вълци", "вълкѫ",
  "дьнь", "дьне", "дьньсь", "дьва", "дьвѣ",
  "отьць", "отьца", "отьцемь",
  "сънъ", "съна", "съборъ", "сътъ", "съто",
  "дъска", "тьма", "тьмьница", "тьсть",
  "къто", "чьто", "ничьто", "мъхъ",
  "вьсь", "вьси", "жьньць", "чьрньць", "жьрьць",
  "съзьдати", "възьмѫ", "крьстъ", "крьста",
  "пѣсъкъ", "пѣсъка", "дѣвька",
  "любъвь", "кръвь", "цьркъвь", "сълньце",
  "мъного", "мьнѣ", "кънига", "кънѧзь",
  "пьрвъ", "пьрва", "чьрнъ", "чьрна", "жьртва",
  "къде", "съде", "въчера", "вънукъ",
  "сьрдьце", "сьрдьца", "мьгла", "вьдова",
  "столъ", "стола", "землꙗ", "рабъ", "раба",
  "ръжь", "лъжь", "мьчь", "пьсь", "пьса", "пьсати",
  "дъно", "чьсть", "чьсти", "зьло",
  "сътворити", "сътворь", "въскрѣсити", "въскрьсе"
]

/-- Read `lexicon_words.txt` (one word per line, written by
`scripts/export_havlik_words.py`). -/
def readLexiconWords : IO (List String) := do
  let text ← IO.FS.readFile "lexicon_words.txt"
  return ((text.replace "\r" "").splitOn "\n").filter (fun l => !l.isEmpty)

/-- Minimal JSON string escaping (the vectors contain only letters). -/
def jsonEscape (s : String) : String :=
  (s.replace "\\" "\\\\").replace "\"" "\\\""

def intercalate (sep : String) : List String → String
  | [] => ""
  | [x] => x
  | x :: xs => x ++ sep ++ intercalate sep xs

def vectorJson (w : String) : String :=
  "    {\"word\": \"" ++ jsonEscape w ++ "\", \"late\": \"" ++ jsonEscape (late w) ++ "\"}"

def renderJson (words : List String) : String :=
  "{\n" ++
  "  \"format\": \"oldrus-havlik-vectors/2\",\n" ++
  "  \"description\": \"Golden vectors for Havlik's law computed by the Lean 4 model " ++
  "(OldRus.late in lean/OldRus/Havlik.lean): curated words plus every distinct " ++
  "surface form of the oldrus lexicon (lexicon_words.txt). tests/test_havlik.py " ++
  "checks oldrus.phonology.yer_fall against this file.\",\n" ++
  "  \"vectors\": [\n" ++
  intercalate ",\n" (words.map vectorJson) ++ "\n" ++
  "  ]\n" ++
  "}\n"

def main : IO Unit := do
  let lexWords ← readLexiconWords
  let words := (vectorWords ++ lexWords).eraseDups
  IO.FS.writeFile "havlik_vectors.json" (renderJson words)
  IO.println s!"wrote havlik_vectors.json ({words.length} vectors: {vectorWords.length} curated, {lexWords.length} lexicon forms)"
