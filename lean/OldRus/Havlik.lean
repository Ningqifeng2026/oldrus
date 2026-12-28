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

@[simp] theorem Seg.isYer_full (c : Char) : (Seg.full c).isYer = false := rfl
@[simp] theorem Seg.isYer_cons (c : Char) : (Seg.cons c).isYer = false := rfl
@[simp] theorem Seg.isYer_yerHard : Seg.yerHard.isYer = true := rfl
@[simp] theorem Seg.isYer_yerSoft : Seg.yerSoft.isYer = true := rfl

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

/-! ### Composition: an arbitrary suffix

`havlik_append_full` splits a word at a full vowel.  The following law holds
for *any* two words and is the semantic content of "the classification of a
yer depends only on the suffix to its right": the right part `v` is processed
from the initial state, and `u` is then processed from the state that `v`
left behind (`weak = !weakNext v`). -/

/-- The state after the pass over `v` records `weak = !weakNext v` and the
output `havlik v`. -/
theorem foldr_pass (v : List Seg) :
    v.foldr step Pass.init = { weak := !weakNext v, out := havlik v } := by
  have hw : (v.foldr step Pass.init).weak = !weakNext v := fold_weak v
  have ho : (v.foldr step Pass.init).out = havlik v := rfl
  cases h : v.foldr step Pass.init with
  | mk w o =>
      have h1 : w = !weakNext v := by
        have h' := hw
        rw [h] at h'
        exact h'
      have h2 : o = havlik v := by
        have h' := ho
        rw [h] at h'
        exact h'
      rw [h1, h2]

/-- **Composition law**: the late layer of a concatenation is the late layer
of the right part preceded by the pass over the left part started from the
classification of the right part.  `havlik_append_full` is the special case
where the right part starts with a full vowel. -/
theorem havlik_append (u v : List Seg) :
    havlik (u ++ v)
      = (u.foldr step { weak := !weakNext v, out := [] }).out ++ havlik v := by
  unfold havlik
  rw [List.foldr_append, foldr_pass v]
  have h := foldr_append u (!weakNext v) [] (havlik v)
  simp only [List.nil_append] at h
  rw [h]

/-- Is the segment a full vowel? -/
def Seg.isFull : Seg → Bool
  | .full _ => true
  | _ => false

@[simp] theorem Seg.isFull_full (c : Char) : Seg.isFull (.full c) = true := rfl
@[simp] theorem Seg.isFull_cons (c : Char) : Seg.isFull (.cons c) = false := rfl
@[simp] theorem Seg.isFull_yerHard : Seg.isFull .yerHard = false := rfl
@[simp] theorem Seg.isFull_yerSoft : Seg.isFull .yerSoft = false := rfl

/-- Processing a yer-free word `u` from any state: `u` is copied out
unchanged, and the flag is `false` if `u` contains a full vowel (else it is
left as it was). -/
theorem foldr_noYer_state : ∀ (u : List Seg), NoYer u → ∀ (w0 : Bool) (o : List Seg),
    u.foldr step { weak := w0, out := o }
      = { weak := (if u.any Seg.isFull then false else w0), out := u ++ o }
  | [], _, w0, o => by simp [List.any]
  | .full c :: rest, hu, w0, o => by
      have ih := foldr_noYer_state rest hu.2 w0 o
      have hany : (Seg.full c :: rest).any Seg.isFull = true := by simp [List.any]
      rw [List.foldr_cons, ih]
      simp [step, hany]
  | .cons c :: rest, hu, w0, o => by
      have ih := foldr_noYer_state rest hu.2 w0 o
      rw [List.foldr_cons, ih]
      simp [step, List.any]
  | .yerHard :: _, hu, _, _ => by simp [NoYer, Seg.isYer] at hu
  | .yerSoft :: _, hu, _, _ => by simp [NoYer, Seg.isYer] at hu

/-- **A yer-free prefix is transparent**: what follows it cannot change it,
and it cannot change what follows.  `havlik_of_noYer` is the special case
`v = []`. -/
theorem havlik_append_prefix (u v : List Seg) (hu : NoYer u) :
    havlik (u ++ v) = u ++ havlik v := by
  rw [havlik_append, foldr_noYer_state u hu (!weakNext v) []]
  simp

/-! ### Conservation: exactly the weak yers are deleted -/

/-- Number of weak yers in a word: yers whose next vowel to the right is a
full vowel or absent (`weakNext rest = true`). -/
def weakYerCount : List Seg → Nat
  | [] => 0
  | s :: rest =>
      match s with
      | .full _ => weakYerCount rest
      | .cons _ => weakYerCount rest
      | .yerHard => (if weakNext rest then 1 else 0) + weakYerCount rest
      | .yerSoft => (if weakNext rest then 1 else 0) + weakYerCount rest

/-- The specification deletes one letter per weak yer and nothing else. -/
theorem spec_length_add : ∀ (w : List Seg),
    (spec w).length + weakYerCount w = w.length
  | [] => rfl
  | .full c :: rest => by
      have ih := spec_length_add rest
      simp [spec, weakYerCount] at ih ⊢
      omega
  | .cons c :: rest => by
      have ih := spec_length_add rest
      simp [spec, weakYerCount] at ih ⊢
      omega
  | .yerHard :: rest => by
      have ih := spec_length_add rest
      cases h : weakNext rest <;> simp [spec, weakYerCount, h] <;> omega
  | .yerSoft :: rest => by
      have ih := spec_length_add rest
      cases h : weakNext rest <;> simp [spec, weakYerCount, h] <;> omega

/-- **Conservation**: the late layer deletes exactly the weak yers,
`|havlik w| + weakYerCount w = |w|`. -/
theorem havlik_length_add (w : List Seg) :
    (havlik w).length + weakYerCount w = w.length := by
  rw [havlik_spec]
  exact spec_length_add w

/-- A suffix whose next vowel is a weak yer contains a weak yer. -/
theorem weakYerCount_pos_of_weakNext_false : ∀ (l : List Seg),
    weakNext l = false → 0 < weakYerCount l
  | [], h => by simp [weakNext] at h
  | .full _ :: _, h => by simp [weakNext] at h
  | .cons _ :: l, h =>
      weakYerCount_pos_of_weakNext_false l (by simpa [weakNext] using h)
  | .yerHard :: l, h => by
      cases hw : weakNext l with
      | true => simp [weakYerCount, hw]; omega
      | false => simp [weakNext, hw] at h
  | .yerSoft :: l, h => by
      cases hw : weakNext l with
      | true => simp [weakYerCount, hw]; omega
      | false => simp [weakNext, hw] at h

/-- A word has no weak yer iff it has no yer at all. -/
theorem weakYerCount_eq_zero_iff_noYer : ∀ (w : List Seg),
    weakYerCount w = 0 ↔ NoYer w
  | [] => by simp [weakYerCount, NoYer]
  | .full c :: rest => by
      have ih := weakYerCount_eq_zero_iff_noYer rest
      simp [weakYerCount, NoYer, ih]
  | .cons c :: rest => by
      have ih := weakYerCount_eq_zero_iff_noYer rest
      simp [weakYerCount, NoYer, ih]
  | .yerHard :: rest => by
      cases hw : weakNext rest with
      | true => simp [weakYerCount, hw, NoYer]
      | false =>
          have hpos := weakYerCount_pos_of_weakNext_false rest hw
          simp [weakYerCount, hw, NoYer]
          omega
  | .yerSoft :: rest => by
      cases hw : weakNext rest with
      | true => simp [weakYerCount, hw, NoYer]
      | false =>
          have hpos := weakYerCount_pos_of_weakNext_false rest hw
          simp [weakYerCount, hw, NoYer]
          omega

/-- The late layer preserves length iff the word has no yer. -/
theorem havlik_length_eq_iff (w : List Seg) :
    (havlik w).length = w.length ↔ NoYer w := by
  rw [← weakYerCount_eq_zero_iff_noYer]
  have hadd := havlik_length_add w
  have hle := havlik_length w
  constructor <;> intro h <;> omega

/-! ### Only yers are touched -/

/-- Is the segment a consonant (neither vowel nor yer)? -/
def Seg.isCons : Seg → Bool
  | .cons _ => true
  | _ => false

@[simp] theorem Seg.isCons_full (c : Char) : Seg.isCons (.full c) = false := rfl
@[simp] theorem Seg.isCons_cons (c : Char) : Seg.isCons (.cons c) = true := rfl
@[simp] theorem Seg.isCons_yerHard : Seg.isCons .yerHard = false := rfl
@[simp] theorem Seg.isCons_yerSoft : Seg.isCons .yerSoft = false := rfl

/-- The specification leaves the consonant skeleton untouched. -/
theorem spec_filter_cons : ∀ (w : List Seg),
    (spec w).filter Seg.isCons = w.filter Seg.isCons
  | [] => rfl
  | .full c :: rest => by
      have ih := spec_filter_cons rest
      simp only [spec, List.filter_cons]
      simp [ih]
  | .cons c :: rest => by
      have ih := spec_filter_cons rest
      simp only [spec, List.filter_cons]
      simp [ih]
  | .yerHard :: rest => by
      have ih := spec_filter_cons rest
      cases h : weakNext rest <;> simp only [spec, h, ite_true, List.filter_cons] <;>
        simp [ih]
  | .yerSoft :: rest => by
      have ih := spec_filter_cons rest
      cases h : weakNext rest <;> simp only [spec, h, ite_true, List.filter_cons] <;>
        simp [ih]

/-- **Consonant skeleton**: the late layer leaves every consonant exactly
where it was. -/
theorem havlik_filter_cons (w : List Seg) :
    (havlik w).filter Seg.isCons = w.filter Seg.isCons := by
  rw [havlik_spec]
  exact spec_filter_cons w

/-- The specification only touches yers: the non-yer segments of the input
survive, in order, as a subsequence of the output (vocalised yers are
inserted among them, never anything else). -/
theorem spec_sublist_filter_notYer : ∀ (w : List Seg),
    List.Sublist (w.filter (fun s => !Seg.isYer s)) (spec w)
  | [] => .slnil
  | .full c :: rest => by
      have ih := spec_sublist_filter_notYer rest
      simp
      exact .cons_cons (.full c) ih
  | .cons c :: rest => by
      have ih := spec_sublist_filter_notYer rest
      simp
      exact .cons_cons (.cons c) ih
  | .yerHard :: rest => by
      have ih := spec_sublist_filter_notYer rest
      cases h : weakNext rest with
      | true =>
          simp [spec, h]
          exact ih
      | false =>
          simp [spec, h]
          exact .cons (.full 'о') ih
  | .yerSoft :: rest => by
      have ih := spec_sublist_filter_notYer rest
      cases h : weakNext rest with
      | true =>
          simp [spec, h]
          exact ih
      | false =>
          simp [spec, h]
          exact .cons (.full 'е') ih

/-- Every non-yer segment of the input occurs, in order, in the late form. -/
theorem havlik_sublist_filter_notYer (w : List Seg) :
    List.Sublist (w.filter (fun s => !Seg.isYer s)) (havlik w) := by
  rw [havlik_spec]
  exact spec_sublist_filter_notYer w

/-! ### Maximal runs of yers

The earlier chain theorems (`havlik_yerSoft_even` …) treat a word made of
yers only.  Here the same "every other yer vocalises" result is proved for a
run of yers standing anywhere in a word, in front of an arbitrary suffix:
a run of `2 * k` yers always contributes `k` vowels, and a run of `2 * k + 1`
yers contributes `k` vowels when the next vowel to the right is a full vowel
(or absent) and `k + 1` when the next vowel is a weak yer. -/

/-- The vowel a yer vocalises to: `ъ > о`, `ь > е`. -/
def Seg.vowelOf : Seg → Seg
  | .yerHard => .full 'о'
  | _ => .full 'е'

/-- What one step does to a yer, in terms of `vowelOf`. -/
theorem step_vowel (y : Seg) (hy : Seg.isYer y = true) (st : Pass) :
    step y st =
      if st.weak then { weak := false, out := Seg.vowelOf y :: st.out }
      else { weak := true, out := st.out } := by
  cases y with
  | yerHard => rfl
  | yerSoft => rfl
  | full _ => simp [Seg.isYer] at hy
  | cons _ => simp [Seg.isYer] at hy

/-- Two consecutive yers, from any state, emit one vowel and restore the
state. -/
theorem step_yer_pair (y : Seg) (hy : Seg.isYer y = true) (w0 : Bool) (o : List Seg) :
    step y (step y { weak := w0, out := o })
      = { weak := w0, out := Seg.vowelOf y :: o } := by
  cases w0 <;> simp [step_vowel y hy]

/-- A run of `2 * k` yers from any state emits `k` vowels and leaves the
state unchanged. -/
theorem yerRun_fold_even (y : Seg) (hy : Seg.isYer y = true) :
    ∀ (k : Nat) (w0 : Bool) (o : List Seg),
    (List.replicate (2 * k) y).foldr step { weak := w0, out := o }
      = { weak := w0, out := List.replicate k (Seg.vowelOf y) ++ o }
  | 0, w0, o => rfl
  | k + 1, w0, o => by
      have h : 2 * (k + 1) = 2 * k + 1 + 1 := by omega
      rw [h, List.replicate_succ, List.replicate_succ, List.foldr_cons, List.foldr_cons,
          yerRun_fold_even y hy k w0 o,
          step_yer_pair y hy w0 (List.replicate k (Seg.vowelOf y) ++ o),
          List.replicate_succ, List.cons_append]

/-- A run of `2 * k + 1` yers from any state emits `k` vowels from a `false`
state and `k + 1` from a `true` state, and flips the state. -/
theorem yerRun_fold_odd (y : Seg) (hy : Seg.isYer y = true) :
    ∀ (k : Nat) (w0 : Bool) (o : List Seg),
    (List.replicate (2 * k + 1) y).foldr step { weak := w0, out := o }
      = { weak := !w0, out := List.replicate (if w0 then k + 1 else k) (Seg.vowelOf y) ++ o }
  | k, w0, o => by
      rw [List.replicate_succ, List.foldr_cons, yerRun_fold_even y hy k w0 o]
      cases w0 <;> simp [step_vowel y hy, List.replicate_succ]

/-- A run of `2 * k` yers anywhere in a word yields `k` vocalised vowels,
whatever follows it. -/
theorem havlik_yerRun_even (y : Seg) (hy : Seg.isYer y = true) (k : Nat) (rest : List Seg) :
    havlik (List.replicate (2 * k) y ++ rest)
      = List.replicate k (Seg.vowelOf y) ++ havlik rest := by
  rw [havlik_append, yerRun_fold_even y hy k (!weakNext rest) []]
  simp

/-- A run of `2 * k + 1` yers yields `k` vowels before a full vowel (or at the
end of the word) and `k + 1` vowels before a weak yer. -/
theorem havlik_yerRun_odd (y : Seg) (hy : Seg.isYer y = true) (k : Nat) (rest : List Seg) :
    havlik (List.replicate (2 * k + 1) y ++ rest)
      = List.replicate (if weakNext rest then k else k + 1) (Seg.vowelOf y) ++ havlik rest := by
  rw [havlik_append, yerRun_fold_odd y hy k (!weakNext rest) []]
  cases h : weakNext rest <;> simp

/-! ### The parity form of the law

The classical statement of Havlík's law counts yers: a yer is strong iff an
odd number of yers stand between it and the next full vowel.  `weakNext`
speaks about "the next vowel to the right" instead; the two readings agree. -/

/-- Number of yers before the first full vowel (all yers if there is no full
vowel; consonants are skipped). -/
def yersBeforeFull : List Seg → Nat
  | [] => 0
  | .full _ :: _ => 0
  | .yerHard :: rest => 1 + yersBeforeFull rest
  | .yerSoft :: rest => 1 + yersBeforeFull rest
  | .cons _ :: rest => yersBeforeFull rest

theorem mod_two_add_one_of_even (k : Nat) (h : k % 2 = 0) : (1 + k) % 2 = 1 := by omega

theorem mod_two_add_one_of_odd (k : Nat) (h : k % 2 = 1) : (1 + k) % 2 = 0 := by omega

/-- The next vowel to the right is a full vowel (or absent) iff an even
number of yers stand before the first full vowel. -/
theorem weakNext_eq_true_iff : ∀ (w : List Seg),
    weakNext w = true ↔ yersBeforeFull w % 2 = 0
  | [] => by simp [weakNext, yersBeforeFull]
  | .full _ :: _ => by simp [weakNext, yersBeforeFull]
  | .cons _ :: rest => by
      simp only [weakNext, yersBeforeFull]
      exact weakNext_eq_true_iff rest
  | .yerHard :: rest => by
      have ih := weakNext_eq_true_iff rest
      simp only [weakNext, yersBeforeFull]
      cases hw : weakNext rest with
      | true =>
          have hk : yersBeforeFull rest % 2 = 0 := ih.mp hw
          simp [mod_two_add_one_of_even _ hk]
      | false =>
          have hk : ¬ yersBeforeFull rest % 2 = 0 := by
            intro hc
            have h' : weakNext rest = true := ih.mpr hc
            rw [hw] at h'
            exact absurd h' (by decide)
          have h1 : yersBeforeFull rest % 2 = 1 := by
            rcases Nat.mod_two_eq_zero_or_one (yersBeforeFull rest) with h0 | h1
            · exact absurd h0 hk
            · exact h1
          simp [mod_two_add_one_of_odd _ h1]
  | .yerSoft :: rest => by
      have ih := weakNext_eq_true_iff rest
      simp only [weakNext, yersBeforeFull]
      cases hw : weakNext rest with
      | true =>
          have hk : yersBeforeFull rest % 2 = 0 := ih.mp hw
          simp [mod_two_add_one_of_even _ hk]
      | false =>
          have hk : ¬ yersBeforeFull rest % 2 = 0 := by
            intro hc
            have h' : weakNext rest = true := ih.mpr hc
            rw [hw] at h'
            exact absurd h' (by decide)
          have h1 : yersBeforeFull rest % 2 = 1 := by
            rcases Nat.mod_two_eq_zero_or_one (yersBeforeFull rest) with h0 | h1
            · exact absurd h0 hk
            · exact h1
          simp [mod_two_add_one_of_odd _ h1]

/-- The next vowel to the right is a weak yer iff an odd number of yers
stand before the first full vowel. -/
theorem weakNext_eq_false_iff (w : List Seg) :
    weakNext w = false ↔ yersBeforeFull w % 2 = 1 := by
  have h := weakNext_eq_true_iff w
  rcases Nat.mod_two_eq_zero_or_one (yersBeforeFull w) with hk | hk
  · have hb : weakNext w = true := h.mpr hk
    simp [hb, hk]
  · have hb : ¬ weakNext w = true := fun hc => by
      have h' := h.mp hc
      rw [hk] at h'
      exact absurd h' (by decide)
    have hb' : weakNext w = false := by
      cases hw : weakNext w <;> simp_all
    simp [hb', hk]

/-- **A yer is vocalised iff an odd number of yers stand between it and the
next full vowel** (the parity form of Havlík's law). -/
theorem havlik_yer_strong_iff (y : Seg) (hy : y.isYer = true) (rest : List Seg) :
    havlik (y :: rest) = Seg.vowelOf y :: havlik rest ↔ yersBeforeFull rest % 2 = 1 := by
  rw [havlik_spec, havlik_spec]
  cases y with
  | full _ => simp [Seg.isYer] at hy
  | cons _ => simp [Seg.isYer] at hy
  | yerHard =>
      cases hw : weakNext rest with
      | false =>
          have h1 : yersBeforeFull rest % 2 = 1 := (weakNext_eq_false_iff rest).mp hw
          simp [spec, hw, Seg.vowelOf, h1]
      | true =>
          have h1 : ¬ yersBeforeFull rest % 2 = 1 := by
            rw [← weakNext_eq_false_iff]
            simp [hw]
          simp only [spec, hw, ite_true]
          constructor
          · intro heq
            have hl := congrArg List.length heq
            simp at hl
          · intro hc; exact absurd hc h1
  | yerSoft =>
      cases hw : weakNext rest with
      | false =>
          have h1 : yersBeforeFull rest % 2 = 1 := (weakNext_eq_false_iff rest).mp hw
          simp [spec, hw, Seg.vowelOf, h1]
      | true =>
          have h1 : ¬ yersBeforeFull rest % 2 = 1 := by
            rw [← weakNext_eq_false_iff]
            simp [hw]
          simp only [spec, hw, ite_true]
          constructor
          · intro heq
            have hl := congrArg List.length heq
            simp at hl
          · intro hc; exact absurd hc h1

/-! ### From segments back to strings -/

/-- `ofChar` and `toChar` are inverse on letters. -/
theorem Seg.toChar_ofChar (c : Char) : (Seg.ofChar c).toChar = c := by
  unfold Seg.ofChar
  by_cases h1 : c = 'ъ'
  · simp [h1, Seg.toChar]
  · by_cases h2 : c = 'ь'
    · simp [h2, Seg.toChar]
    · by_cases h3 : c ∈ fullVowels
      · simp [h1, h2, h3, Seg.toChar]
      · simp [h1, h2, h3, Seg.toChar]

/-- Segmentation of a string and rendering back are inverse. -/
theorem stringOfSegs_segsOfString (s : String) : stringOfSegs (segsOfString s) = s := by
  unfold segsOfString stringOfSegs
  rw [List.map_map]
  have h : (Seg.toChar ∘ Seg.ofChar) = id := funext Seg.toChar_ofChar
  rw [h, List.map_id, String.ofList_toList]

/-- A segment is canonical when it is exactly what `Seg.ofChar` produces for
its own letter.  Every segment that comes from a string is canonical, and so
is every segment of a late form. -/
def isCanonical (x : Seg) : Prop := Seg.ofChar x.toChar = x

theorem isCanonical_ofChar (c : Char) : isCanonical (Seg.ofChar c) := by
  unfold isCanonical
  rw [Seg.toChar_ofChar]

theorem isCanonical_yerHard : isCanonical Seg.yerHard := by unfold isCanonical; decide
theorem isCanonical_yerSoft : isCanonical Seg.yerSoft := by unfold isCanonical; decide
theorem isCanonical_full_o : isCanonical (Seg.full 'о') := by unfold isCanonical; decide
theorem isCanonical_full_e : isCanonical (Seg.full 'е') := by unfold isCanonical; decide

theorem spec_canonical : ∀ (w : List Seg),
    (∀ x ∈ w, isCanonical x) → ∀ x ∈ spec w, isCanonical x := by
  intro w
  induction w with
  | nil => intro _ x hx; cases hx
  | cons s rest ih =>
      intro h x hx
      cases s with
      | full c =>
          simp only [spec, List.mem_cons] at hx
          rcases hx with rfl | hx
          · exact h _ (by simp)
          · exact ih (fun y hy => h y (by simp [hy])) x hx
      | cons c =>
          simp only [spec, List.mem_cons] at hx
          rcases hx with rfl | hx
          · exact h _ (by simp)
          · exact ih (fun y hy => h y (by simp [hy])) x hx
      | yerHard =>
          cases hw : weakNext rest with
          | true =>
              simp [spec, hw] at hx
              exact ih (fun y hy => h y (by simp [hy])) x hx
          | false =>
              simp [spec, hw] at hx
              rcases hx with rfl | hx
              · exact isCanonical_full_o
              · exact ih (fun y hy => h y (by simp [hy])) x hx
      | yerSoft =>
          cases hw : weakNext rest with
          | true =>
              simp [spec, hw] at hx
              exact ih (fun y hy => h y (by simp [hy])) x hx
          | false =>
              simp [spec, hw] at hx
              rcases hx with rfl | hx
              · exact isCanonical_full_e
              · exact ih (fun y hy => h y (by simp [hy])) x hx

/-- Every segment of a segmented string is canonical. -/
theorem segsOfString_canonical (s : String) : ∀ x ∈ segsOfString s, isCanonical x := by
  intro x hx
  unfold segsOfString at hx
  simp only [List.mem_map] at hx
  rcases hx with ⟨c, _, rfl⟩
  exact isCanonical_ofChar c

/-- A canonical word renders back to itself under `segsOfString ∘ stringOfSegs`. -/
theorem segsOfString_stringOfSegs_of_canonical (w : List Seg)
    (h : ∀ x ∈ w, isCanonical x) :
    segsOfString (stringOfSegs w) = w := by
  unfold segsOfString stringOfSegs
  rw [String.toList_ofList, List.map_map]
  induction w with
  | nil => rfl
  | cons a l ih =>
      simp only [List.map_cons, Function.comp_apply]
      have ha : Seg.ofChar a.toChar = a := h a (by simp)
      rw [ha, ih (fun y hy => h y (by simp [hy]))]

/-- The late form of a segmented string consists of canonical segments. -/
theorem havlik_canonical (w : List Seg) (h : ∀ x ∈ w, isCanonical x) :
    ∀ x ∈ havlik w, isCanonical x := by
  rw [havlik_spec]
  exact spec_canonical w h

/-- **Idempotence at the string level**: running the late layer twice changes
nothing. -/
theorem late_late (s : String) : late (late s) = late s := by
  unfold late
  rw [segsOfString_stringOfSegs_of_canonical _ (havlik_canonical _ (segsOfString_canonical s)),
      havlik_idempotent]

/-- On a string without yers the late layer is the identity. -/
theorem late_of_noYerString (s : String) (h : NoYer (segsOfString s)) : late s = s := by
  unfold late
  rw [havlik_of_noYer _ h]
  exact stringOfSegs_segsOfString s

/-- The late form of a string contains no yer. -/
theorem late_noYerString (s : String) : NoYer (segsOfString (late s)) := by
  unfold late
  rw [segsOfString_stringOfSegs_of_canonical _ (havlik_canonical _ (segsOfString_canonical s))]
  exact havlik_noYer _

end OldRus
