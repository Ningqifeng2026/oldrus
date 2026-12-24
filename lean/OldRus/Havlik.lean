/-!
# Havlík's law (oldrus, milestone M4)

This file formalises the fragment of Old Russian historical phonology that
the `oldrus` package implements as the *late* phonological layer
(`oldrus.phonology.yer_fall`):

* a word is a list of segments `Seg`: full vowels, the two yers (`ъ`, `ь`)
  and consonants;
* a yer is **weak** when the next vowel to its right is a full vowel or there
  is no vowel to its right, and **strong** when the next vowel to its right
  is a weak yer;
* `havlik` performs one right-to-left pass: weak yers are deleted, strong
  yers vocalise (`ъ > о`, `ь > е`), every other segment is copied.

Proved here:

* `havlik_noYer` / `havlik_of_noYer` — the output contains no yers and
  `havlik` is the identity on yer-free words;
* `havlik_idempotent` — `havlik (havlik w) = havlik w`: the law has a
  normal form (running the late layer twice changes nothing);
* `havlik_full`, `havlik_cons`, `havlik_yer_full` — the pass is local from
  the right: a full vowel or a consonant is transparent, and a yer before a
  full vowel is always weak and deleted;
* `havlik_append_full` — a full vowel is a domain boundary: the left and the
  right part of a word are classified independently of each other;
* `havlik_yerSoft_even` / `havlik_yerSoft_odd` (and the `yerHard` versions)
  — in a chain of `n` yers every other yer, counting from the right edge,
  vocalises;
* `havlik_spec` — the operational pass agrees with an independent
  declarative specification `spec` (a yer is weak iff the next vowel to its
  right is a full vowel; the specification looks only at the *input* word,
  never at intermediate states).  The proof goes through the invariant
  `fold_weak` on the `Pass.weak` flag;
* `havlik_length` — the pass never lengthens a word, so the late layer is a
  contraction of the early layer.

Scope and honesty: this is a model of the *rule as stated above*, not a
theorem about attested Old Russian texts.  Analogy (e.g. modern `волком`
for regular `влкомь`), dialectal levelling and the later merger `ѣ > е` are
outside the model.  `lean/OldRus/Checks.lean` evaluates the model at build
time on a curated table of words (`#guard`), `lean/HavlikVectors.lean`
renders the golden vector set (curated words plus every form of the whole
lexicon), and `tests/test_havlik.py` checks the Python implementation
against that set, so the two implementations are tied together on every
vector while the theorems hold for the Lean model alone.
-/

namespace OldRus

/-- A segment of the model alphabet.  Only the two yers are distinguished;
full vowels keep their letter, and every other character is a consonant. -/
inductive Seg where
  /-- A full vowel (`а е и о у ы ѣ ю я ѧ ѫ ѭ`). -/
  | full (c : Char)
  /-- The hard yer `ъ`. -/
  | yerHard
  /-- The soft yer `ь`. -/
  | yerSoft
  /-- A consonant (or any other non-vowel letter). -/
  | cons (c : Char)
  deriving DecidableEq, Repr

/-- The full vowels of the early alphabet.  `ѣ` stays `ѣ` in the late layer:
the layer models only the fall of the yers. -/
def fullVowels : List Char :=
  ['а', 'е', 'и', 'о', 'у', 'ы', 'ѣ', 'ю', 'я', 'ѧ', 'ѫ', 'ѭ']

/-- Classify a letter. -/
def Seg.ofChar (c : Char) : Seg :=
  if c = 'ъ' then .yerHard
  else if c = 'ь' then .yerSoft
  else if fullVowels.contains c then .full c
  else .cons c

/-- The letter of a segment. -/
def Seg.toChar : Seg → Char
  | .full c => c
  | .yerHard => 'ъ'
  | .yerSoft => 'ь'
  | .cons c => c

/-- Is the segment a yer? -/
def Seg.isYer : Seg → Bool
  | .yerHard => true
  | .yerSoft => true
  | _ => false

/-- The segments of a word written in the early (yer-preserving) layer. -/
def segsOfString (s : String) : List Seg := s.toList.map Seg.ofChar

/-- Render segments back to a string. -/
def stringOfSegs (w : List Seg) : String := String.ofList (w.map Seg.toChar)

/-- A list of segments that contains no yer. -/
def NoYer : List Seg → Prop
  | [] => True
  | s :: l => Seg.isYer s = false ∧ NoYer l

/-- State of the right-to-left pass.  `weak` records whether the next vowel
to the right of the segment about to be processed is a weak yer; `out` is
the output built so far, in the original left-to-right order. -/
structure Pass where
  weak : Bool
  out : List Seg

/-- The initial state: there is no vowel to the right yet, which counts as
"not a weak yer", so a word-final yer is weak. -/
def Pass.init : Pass := { weak := false, out := [] }

/-- One step of the pass: process the segment `s` that stands immediately
to the left of the already processed suffix. -/
def step (s : Seg) (st : Pass) : Pass :=
  match s with
  | .yerHard =>
      if st.weak then { weak := false, out := .full 'о' :: st.out }
      else { weak := true, out := st.out }
  | .yerSoft =>
      if st.weak then { weak := false, out := .full 'е' :: st.out }
      else { weak := true, out := st.out }
  | .full c => { weak := false, out := .full c :: st.out }
  | .cons c => { weak := st.weak, out := .cons c :: st.out }

/-- Havlík's law: one right-to-left pass over the word. -/
def havlik (w : List Seg) : List Seg := (w.foldr step Pass.init).out

/-- The late-layer form of a word written in the early layer. -/
def late (s : String) : String := stringOfSegs (havlik (segsOfString s))

/-! ### The pass never emits a yer -/

theorem step_noYer (s : Seg) (st : Pass) (h : NoYer st.out) : NoYer (step s st).out := by
  cases s with
  | yerHard =>
      by_cases hw : st.weak = true
      · simp [step, hw, NoYer, Seg.isYer, h]
      · have hw' : st.weak = false := by simpa using hw
        simp [step, hw', h]
  | yerSoft =>
      by_cases hw : st.weak = true
      · simp [step, hw, NoYer, Seg.isYer, h]
      · have hw' : st.weak = false := by simpa using hw
        simp [step, hw', h]
  | full c => exact ⟨rfl, h⟩
  | cons c => exact ⟨rfl, h⟩

theorem foldr_noYer : ∀ (w : List Seg) (st : Pass), NoYer st.out → NoYer (w.foldr step st).out
  | [], _, h => h
  | s :: w, st, h => step_noYer s _ (foldr_noYer w st h)

/-- The late layer never leaves a yer in the output. -/
theorem havlik_noYer (w : List Seg) : NoYer (havlik w) :=
  foldr_noYer w Pass.init trivial

/-! ### On yer-free words the pass is the identity -/

theorem step_out_of_noYer (s : Seg) (st : Pass) (hs : Seg.isYer s = false) :
    (step s st).out = s :: st.out := by
  cases s with
  | full c => rfl
  | cons c => rfl
  | yerHard => simp [Seg.isYer] at hs
  | yerSoft => simp [Seg.isYer] at hs

theorem foldr_out_of_noYer : ∀ (w : List Seg) (st : Pass), NoYer w →
    (w.foldr step st).out = w ++ st.out
  | [], st, _ => rfl
  | s :: w, st, h => by
      rw [List.foldr_cons, step_out_of_noYer s _ h.1, foldr_out_of_noYer w st h.2,
          List.cons_append]

theorem havlik_of_noYer (w : List Seg) (h : NoYer w) : havlik w = w := by
  unfold havlik
  rw [foldr_out_of_noYer w Pass.init h]
  exact List.append_nil w

/-- **Main theorem**: Havlík's law is idempotent — applying the late layer to
an already late form changes nothing. -/
theorem havlik_idempotent (w : List Seg) : havlik (havlik w) = havlik w :=
  havlik_of_noYer _ (havlik_noYer w)

/-! ### Locality from the right -/

/-- A full vowel is transparent: what stands to its left is processed exactly
as if the full vowel were not there. -/
theorem havlik_full (c : Char) (w : List Seg) :
    havlik (.full c :: w) = .full c :: havlik w := rfl

/-- A consonant is transparent as well. -/
theorem havlik_cons (c : Char) (w : List Seg) :
    havlik (.cons c :: w) = .cons c :: havlik w := rfl

/-- A yer directly before a full vowel is always weak and is deleted. -/
theorem havlik_yer_full (y : Seg) (hy : Seg.isYer y = true) (c : Char) (w : List Seg) :
    havlik (y :: .full c :: w) = .full c :: havlik w := by
  cases y with
  | yerHard => rfl
  | yerSoft => rfl
  | full _ => simp [Seg.isYer] at hy
  | cons _ => simp [Seg.isYer] at hy

/-! ### A full vowel is a domain boundary -/

theorem step_append (s : Seg) (w0 : Bool) (o o' : List Seg) :
    step s { weak := w0, out := o ++ o' }
      = { weak := (step s { weak := w0, out := o }).weak,
          out := (step s { weak := w0, out := o }).out ++ o' } := by
  cases s with
  | full c => rfl
  | cons c => rfl
  | yerHard =>
      by_cases hw : w0 = true
      · simp [step, hw]
      · have hw' : w0 = false := by simpa using hw
        simp [step, hw']
  | yerSoft =>
      by_cases hw : w0 = true
      · simp [step, hw]
      · have hw' : w0 = false := by simpa using hw
        simp [step, hw']

theorem foldr_append : ∀ (w : List Seg) (w0 : Bool) (o o' : List Seg),
    w.foldr step { weak := w0, out := o ++ o' }
      = { weak := (w.foldr step { weak := w0, out := o }).weak,
          out := (w.foldr step { weak := w0, out := o }).out ++ o' }
  | [], w0, o, o' => rfl
  | s :: w, w0, o, o' => by
      rw [List.foldr_cons, List.foldr_cons, foldr_append w w0 o o',
          step_append s (w.foldr step { weak := w0, out := o }).weak
            (w.foldr step { weak := w0, out := o }).out o']

/-- The right part of a word after a full vowel and the part before it are
classified independently: `havlik (w ++ full c :: u) = havlik w ++ full c :: havlik u`. -/
theorem havlik_append_full (w : List Seg) (c : Char) (u : List Seg) :
    havlik (w ++ .full c :: u) = havlik w ++ .full c :: havlik u := by
  unfold havlik
  rw [List.foldr_append, List.foldr_cons]
  have hstep : step (.full c) (u.foldr step Pass.init)
      = { weak := false, out := .full c :: (u.foldr step Pass.init).out } := rfl
  rw [hstep]
  have h := foldr_append w false [] (.full c :: (u.foldr step Pass.init).out)
  simp only [List.nil_append] at h
  rw [h]
  rfl

/-! ### Chains of yers: every other yer vocalises -/

/-- Two consecutive soft yers return the state to what it was and emit one
`е`, whatever the state was. -/
theorem step_yerSoft_pair (w0 : Bool) (o : List Seg) :
    step .yerSoft (step .yerSoft { weak := w0, out := o })
      = { weak := w0, out := .full 'е' :: o } := by
  cases w0 <;> rfl

/-- A run of `2 * k` soft yers from any state emits `k` copies of `е` and
leaves the state unchanged. -/
theorem yerSoft_even_run : ∀ (k : Nat) (w0 : Bool) (o : List Seg),
    (List.replicate (2 * k) .yerSoft).foldr step { weak := w0, out := o }
      = { weak := w0, out := List.replicate k (.full 'е') ++ o }
  | 0, w0, o => rfl
  | k + 1, w0, o => by
      have h : 2 * (k + 1) = (2 * k + 1) + 1 := by omega
      rw [h, List.replicate_succ, List.replicate_succ, List.foldr_cons, List.foldr_cons,
          yerSoft_even_run k w0 o]
      cases w0 <;> simp [step, List.replicate_succ]

/-- A chain of `2 * k` soft yers vocalises every other yer: `k` copies of `е`. -/
theorem havlik_yerSoft_even (k : Nat) :
    havlik (List.replicate (2 * k) .yerSoft) = List.replicate k (.full 'е') := by
  unfold havlik Pass.init
  rw [yerSoft_even_run k false []]
  simp

/-- A chain of `2 * k + 1` soft yers also yields `k` copies of `е`: the
word-final yer is weak and is deleted. -/
theorem havlik_yerSoft_odd (k : Nat) :
    havlik (List.replicate (2 * k + 1) .yerSoft) = List.replicate k (.full 'е') := by
  unfold havlik Pass.init
  rw [List.replicate_succ, List.foldr_cons, yerSoft_even_run k false []]
  simp [step]

theorem step_yerHard_pair (w0 : Bool) (o : List Seg) :
    step .yerHard (step .yerHard { weak := w0, out := o })
      = { weak := w0, out := .full 'о' :: o } := by
  cases w0 <;> rfl

theorem yerHard_even_run : ∀ (k : Nat) (w0 : Bool) (o : List Seg),
    (List.replicate (2 * k) .yerHard).foldr step { weak := w0, out := o }
      = { weak := w0, out := List.replicate k (.full 'о') ++ o }
  | 0, w0, o => rfl
  | k + 1, w0, o => by
      have h : 2 * (k + 1) = (2 * k + 1) + 1 := by omega
      rw [h, List.replicate_succ, List.replicate_succ, List.foldr_cons, List.foldr_cons,
          yerHard_even_run k w0 o]
      cases w0 <;> simp [step, List.replicate_succ]

/-- A chain of `2 * k` hard yers vocalises every other yer: `k` copies of `о`. -/
theorem havlik_yerHard_even (k : Nat) :
    havlik (List.replicate (2 * k) .yerHard) = List.replicate k (.full 'о') := by
  unfold havlik Pass.init
  rw [yerHard_even_run k false []]
  simp

/-- A chain of `2 * k + 1` hard yers also yields `k` copies of `о`. -/
theorem havlik_yerHard_odd (k : Nat) :
    havlik (List.replicate (2 * k + 1) .yerHard) = List.replicate k (.full 'о') := by
  unfold havlik Pass.init
  rw [List.replicate_succ, List.foldr_cons, yerHard_even_run k false []]
  simp [step]

/-! ### A declarative specification and the correctness of the pass

`havlik` is an operational right-to-left fold.  Below is an independent
declarative reading of Havlík's law — `weakNext` classifies the first vowel
of a suffix, `spec` rewrites every yer according to it — and a proof that
the fold computes exactly `spec`. -/

/-- Is the segment a vowel (full vowel or yer)? -/
def Seg.isVowel : Seg → Bool
  | .full _ => true
  | .yerHard => true
  | .yerSoft => true
  | .cons _ => false

/-- `weakNext rest = true` means: the first vowel of `rest` is a full vowel or
there is none, or it is a yer that is itself strong.  Equivalently, a yer
standing immediately before `rest` is **strong** iff `weakNext rest = false`,
i.e. iff the next vowel to its right is a weak yer.  This is the declarative
statement of the rule; it does not mention the pass. -/
def weakNext : List Seg → Bool
  | [] => true
  | .full _ :: _ => true
  | .cons _ :: l => weakNext l
  | .yerHard :: l => !weakNext l
  | .yerSoft :: l => !weakNext l

/-- Declarative specification: rewrite each yer according to `weakNext` of
the suffix to its right (weak → deleted, strong → vocalised). -/
def spec : List Seg → List Seg
  | [] => []
  | s :: rest =>
      match s with
      | .full c => .full c :: spec rest
      | .cons c => .cons c :: spec rest
      | .yerHard => if weakNext rest then spec rest else .full 'о' :: spec rest
      | .yerSoft => if weakNext rest then spec rest else .full 'е' :: spec rest

/-- Invariant of the right-to-left pass: once the suffix `rest` has been
processed, the state records `weak = !weakNext rest`. -/
theorem fold_weak : ∀ (rest : List Seg), (rest.foldr step Pass.init).weak = !weakNext rest
  | [] => rfl
  | .full _ :: _ => rfl
  | .cons _ :: l => fold_weak l
  | .yerHard :: l => by
      cases h : weakNext l <;> simp [step, weakNext, fold_weak l, h]
  | .yerSoft :: l => by
      cases h : weakNext l <;> simp [step, weakNext, fold_weak l, h]

/-- **Correctness of the pass**: the operational fold computes the
declarative specification `spec`.  Together with `weakNext` this fixes the
classification: the strength of a yer depends only on the suffix to its
right (determinism is definitional — both `weakNext` and `spec` are
functions). -/
theorem havlik_spec : ∀ (w : List Seg), havlik w = spec w
  | [] => rfl
  | s :: rest => by
      have ih : (rest.foldr step Pass.init).out = spec rest := havlik_spec rest
      have hw : (rest.foldr step Pass.init).weak = !weakNext rest := fold_weak rest
      cases s with
      | full c => simp [havlik, step, spec, ih]
      | cons c => simp [havlik, step, spec, ih]
      | yerHard =>
          cases h : weakNext rest <;> simp [havlik, step, spec, ih, hw, h]
      | yerSoft =>
          cases h : weakNext rest <;> simp [havlik, step, spec, ih, hw, h]

/-! ### The pass never lengthens a word -/

theorem step_out_length (s : Seg) (st : Pass) :
    (step s st).out.length ≤ st.out.length + 1 := by
  cases s with
  | full c => simp [step]
  | cons c => simp [step]
  | yerHard =>
      by_cases hw : st.weak = true
      · simp [step, hw]
      · have hw' : st.weak = false := by simpa using hw
        simp [step, hw']
  | yerSoft =>
      by_cases hw : st.weak = true
      · simp [step, hw]
      · have hw' : st.weak = false := by simpa using hw
        simp [step, hw']

theorem fold_out_length : ∀ (w : List Seg) (st : Pass),
    (w.foldr step st).out.length ≤ w.length + st.out.length
  | [], st => by simp
  | s :: w, st => by
      have ih := fold_out_length w st
      have hstep := step_out_length s (w.foldr step st)
      simp only [List.foldr_cons, List.length_cons]
      omega

/-- Havlík's law never lengthens a word. -/
theorem havlik_length (w : List Seg) : (havlik w).length ≤ w.length := by
  have h := fold_out_length w Pass.init
  simpa [havlik, Pass.init] using h

/-- A word-final full vowel is outside the domain of the law. -/
theorem havlik_append_full_single (w : List Seg) (c : Char) :
    havlik (w ++ [.full c]) = havlik w ++ [.full c] :=
  havlik_append_full w c []

end OldRus
