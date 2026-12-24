import OldRus.Havlik

/-!
# Concrete checks (run by `lake build`)

`#guard` evaluates the Lean model at elaboration time, so `lake build`
checks these concrete outcomes of Havlík's law without any external data.
The same words are in the golden vector file `havlik_vectors.json`, which
`tests/test_havlik.py` compares with the Python implementation
(`oldrus.phonology.yer_fall`).
-/

namespace OldRus

/-- A handful of words with their late-layer forms, covering a word-final
yer, a chain of yers, a yer before a full vowel, `ѣ` and a yer-free word. -/
def checkWords : List (String × String) := [
  ("вълкъ", "волк"), ("дьнь", "ден"), ("отьць", "отец"), ("сълньце", "солнце"),
  ("тьмьница", "темница"), ("пѣсъкъ", "пѣсок"), ("столъ", "стол"), ("землꙗ", "землꙗ"),
  ("крьстъ", "крест"), ("къде", "кде"), ("любъвь", "любов"), ("вьсь", "вес"),
  ("чьто", "что"), ("мъного", "много"), ("пьрва", "прва"), ("дѣвька", "дѣвка")
]

-- the model gives the expected late form for every checked word
#guard checkWords.all (fun (w, l) => late w == l)

-- the late layer is idempotent on the checked words
#guard checkWords.all (fun (_, l) => late l == l)

-- the late layer emits no yer
#guard checkWords.all (fun (_, l) => (segsOfString l).all (fun s => !Seg.isYer s))

end OldRus
