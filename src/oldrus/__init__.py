"""oldrus — a declarative morphology engine for Old Russian (11th-14th c.).

M3 (v0.3.0): evaluation and exports.  ``evaluate`` scores the engine against
the UD Old East Slavic (Birchbark) treebank (coverage, analysis, generation,
feature F1, error categories); ``export_json`` / ``export_tsv_forms`` /
``export_tsv_lemmas`` export the lexicon for downstream tools.

    >>> from oldrus import Morph, Case, Number, generate, analyze
    >>> generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))
    'вълцѣ'
    >>> [f.lemma for f in analyze("вълцѣ")]
    ['вълкъ']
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
from .verbal import periphrastic

__version__ = "0.3.0"

__all__ = [
    "Aspect",
    "Case",
    "Definite",
    "Degree",
    "Entry",
    "Form",
    "Gender",
    "GenerationError",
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
]
