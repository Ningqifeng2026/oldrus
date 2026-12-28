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

/-! The same three facts as theorems (checked by `decide`), so that they can be
cited by name and inspected with `#print axioms`. -/

/-- The model gives the expected late form for every checked word. -/
theorem checkWords_sound :
    checkWords.all (fun (w, l) => late w == l) = true := by decide

/-- The late layer is idempotent on the checked words. -/
theorem checkWords_stable :
    checkWords.all (fun (_, l) => late l == l) = true := by decide

/-- The late layer emits no yer on the checked words. -/
theorem checkWords_noYer :
    checkWords.all (fun (_, l) => (segsOfString l).all (fun s => !Seg.isYer s)) = true := by
  decide

/-- Named instances of the check table, for citation. -/
theorem late_volk : late "вълкъ" = "волк" := by decide
theorem late_den : late "дьнь" = "ден" := by decide
theorem late_otec : late "отьць" = "отец" := by decide
theorem late_solnce : late "сълньце" = "солнце" := by decide
theorem late_zemlja : late "землꙗ" = "землꙗ" := by decide

end OldRus
