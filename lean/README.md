# Lean 4 model of Havlík's law (M4)

This directory holds the Lean 4 formalisation of the *late* phonological
layer of `oldrus` (`oldrus.phonology.yer_fall`): weak yers are dropped,
strong yers vocalise (`ъ → о`, `ь → е`).

- `OldRus/Havlik.lean` — the model (`Seg`, `step`, `havlik`, `late`) and the
  theorems: `havlik_noYer`, `havlik_of_noYer`, `havlik_idempotent`,
  `havlik_full`, `havlik_cons`, `havlik_yer_full`, `havlik_append_full`,
  `havlik_yerSoft_even/odd`, `havlik_yerHard_even/odd`.
- `HavlikVectors.lean` — the golden word list; running it writes
  `havlik_vectors.json` (format `oldrus-havlik-vectors/1`) with the Lean
  model's output for each word.
- `havlik_vectors.json` — committed, checked by `tests/test_havlik.py`
  against `oldrus.phonology.yer_fall` (78 vectors).
- `lean-toolchain` — pinned Lean version (`leanprover/lean4:v4.37.1`); no
  dependencies beyond the Lean core library.

## Build and regenerate

```sh
# toolchain: https://github.com/leanprover/elan  (elan 4.x)
cd lean
lake build                                  # checks every theorem
lake env lean --run HavlikVectors.lean      # rewrites havlik_vectors.json
```

CI (`.github/workflows/ci.yml`, job `lean`) runs both and fails if the
regenerated vector file differs from the committed one.

## Scope (what is and is not machine-checked)

- Machine-checked: the theorems in `OldRus/Havlik.lean` hold for the Lean
  model of the rule on segment lists.
- Machine-checked: the Lean model and the Python function agree on the 78
  golden vectors.
- **Not** claimed: that the Python implementation is verified in general
  (the link is differential testing on the vectors), nor that the rule as
  stated covers analogy, dialectal or chronological variation — the model
  yields the regular outcomes (`влкомь`, `кде`, `любов`), not the attested
  or modern analogical forms (`волком`, `где`, `любовь`).
