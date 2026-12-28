import OldRus.Havlik

/-!
# Exhaustive differential vectors for Havlík's law

`lake env lean --run HavlikExhaustive.lean` evaluates the Lean model
(`OldRus.late`) on *every* word of length 1..5 over the five-letter alphabet
`аоъьк` (full vowels `а`, `о`; yers `ъ`, `ь`; one consonant `к`) and writes
`havlik_exhaustive.json` (format `oldrus-havlik-exhaustive/1`).

The words are listed by increasing length and, within a length, in the order
induced by the alphabet, so the list is a deterministic function of the
alphabet and the bound.  `tests/test_havlik.py` checks that
`oldrus.phonology.yer_fall` agrees with every vector and that the word list
is exactly the exhaustive one.
-/

open OldRus

/-- The alphabet of the exhaustive vectors: full vowels `а`, `о`, yers `ъ`,
`ь`, and one consonant `к`. -/
def alphabet : List Char := ['а', 'о', 'ъ', 'ь', 'к']

/-- All tuples of length `n` over `alphabet`, in lexicographic order. -/
def wordsOfLength : Nat → List (List Char)
  | 0 => [[]]
  | n + 1 => alphabet.flatMap (fun c => (wordsOfLength n).map (fun tail => c :: tail))

/-- All words of length `1 .. maxLen` over `alphabet`. -/
def exhaustiveWords (maxLen : Nat) : List String :=
  (List.range maxLen).flatMap (fun i => (wordsOfLength (i + 1)).map String.ofList)

-- the exhaustive list is duplicate-free and has the expected size
#guard ((exhaustiveWords 5).eraseDups).length == (exhaustiveWords 5).length
#guard (exhaustiveWords 5).length == 3905

-- the model is idempotent on every exhaustive word
#guard (exhaustiveWords 5).all (fun w => late (late w) == late w)

-- every exhaustive output is yer-free
#guard (exhaustiveWords 5).all (fun w => (segsOfString (late w)).all (fun s => !Seg.isYer s))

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
  "  \"format\": \"oldrus-havlik-exhaustive/1\",\n" ++
  "  \"description\": \"Exhaustive vectors for Havlik's law computed by the Lean 4 model " ++
  "(OldRus.late in lean/OldRus/Havlik.lean): every word of length 1..5 over the " ++
  "alphabet (a, o, hard yer, soft yer, k). tests/test_havlik.py checks " ++
  "oldrus.phonology.yer_fall against this file.\",\n" ++
  "  \"alphabet\": \"" ++ String.ofList alphabet ++ "\",\n" ++
  "  \"maxLength\": 5,\n" ++
  "  \"vectors\": [\n" ++
  intercalate ",\n" (words.map vectorJson) ++ "\n" ++
  "  ]\n" ++
  "}\n"

def main : IO Unit := do
  let words := exhaustiveWords 5
  IO.FS.writeFile "havlik_exhaustive.json" (renderJson words)
  IO.println s!"wrote havlik_exhaustive.json ({words.length} vectors over alphabet {String.ofList alphabet}, length 1..5)"
