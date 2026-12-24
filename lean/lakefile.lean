import Lake
open Lake DSL

/-- The Lean 4 model of oldrus (M4): Havlík's law.
No dependencies: only the Lean core library is used. -/
package oldrus where
  leanOptions := #[
    ⟨`autoImplicit, false⟩
  ]

@[default_target]
lean_lib OldRus where
  roots := #[`OldRus]
