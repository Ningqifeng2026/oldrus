"""oldrus — a declarative morphology engine for Old Russian (11th-14th c.).

M4 (v0.4.1): phonological layers.  ``yer_fall`` implements Havlík's law
(weak yers dropped, strong ъ > о, ь > е); ``apply_layer`` projects a word
into the ``early`` (yers kept) or ``late`` layer, and ``generate(...,
layer="late")`` returns late-layer forms.  The rule is formalised in Lean 4
under ``lean/`` — an operational pass, an independent declarative
specification and a proof that the two agree — and cross-checked against this
implementation on golden vectors covering the whole lexicon.

    >>> from oldrus import Morph, Case, Number, generate, analyze, yer_fall
    >>> generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))
    'вълцѣ'
    >>> [f.lemma for f in analyze("вълцѣ")]
    ['вълкъ']
    >>> yer_fall("вълкъ")
    'волк'
    >>> generate("нести", Mood="Ind", Person="1", Number="Sing", Tense="Pres", VerbForm="Fin")
    'несу'
"""
from __future__ import annotations

from .analyze import analyze, analyze_with_normalization
from .evaluate import evaluate, format_report
from .export import export_json, export_tsv_forms, export_tsv_lemmas, write_export
from .features import (
    Aspect,
    Case,
    Definite,
    Degree,
    Gender,
    Mood,
    Morph,
    Number,
    Person,
    SlotError,
    Tense,
    VerbForm,
    Voice,
    feature_table,
    set_feature_names,
)
from .generate import GenerationError, generate, generate_all
from .lexicon import (
    SOURCE_KEYS,
    Entry,
    Form,
    Lexicon,
    TableError,
    find_grammar_dir,
    load_lexicon,
)
from .orthography import Normalized, normalize, stress_index, strip_stress
from .phonology import LAYERS, apply_layer, yer_fall
from .verbal import periphrastic

__version__ = "0.4.1"

__all__ = [
    "Aspect",
    "Case",
    "Definite",
    "Degree",
    "Entry",
    "Form",
    "Gender",
    "GenerationError",
    "LAYERS",
    "Lexicon",
    "Mood",
    "Morph",
    "Normalized",
    "Number",
    "Person",
    "SOURCE_KEYS",
    "SlotError",
    "TableError",
    "Tense",
    "VerbForm",
    "Voice",
    "__version__",
    "analyze",
    "analyze_with_normalization",
    "apply_layer",
    "evaluate",
    "export_json",
    "export_tsv_forms",
    "export_tsv_lemmas",
    "feature_table",
    "find_grammar_dir",
    "format_report",
    "generate",
    "generate_all",
    "load_lexicon",
    "normalize",
    "periphrastic",
    "set_feature_names",
    "stress_index",
    "strip_stress",
    "write_export",
    "yer_fall",
]
