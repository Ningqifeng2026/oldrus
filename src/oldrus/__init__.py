"""oldrus — a declarative morphology engine for Old Russian (11th-14th c.).

M1 (v0.1.0): nominal engine. Nouns, adjectives, pronouns and numerals 1-4 are
generated from sourced paradigm tables and analysed back into all candidates.
Verbs land in M2; evaluation against UD Old East Slavic data in M3.

    >>> from oldrus import Morph, Case, Number, generate, analyze
    >>> generate("вълкъ", Morph(case=Case.LOC, number=Number.SING))
    'вълцѣ'
    >>> [f.lemma for f in analyze("вълцѣ")]
    ['вълкъ']
"""
from __future__ import annotations

from .analyze import analyze, analyze_with_normalization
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

__version__ = "0.1.0"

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
    "feature_table",
    "find_grammar_dir",
    "generate",
    "generate_all",
    "load_lexicon",
    "normalize",
    "set_feature_names",
    "stress_index",
    "strip_stress",
]
