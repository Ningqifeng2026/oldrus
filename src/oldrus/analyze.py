"""Analysis: surface form -> all compatible forms with provenance."""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import orthography
from .lexicon import Form, Lexicon, load_lexicon


def analyze(
    form: str,
    *,
    lexicon: Optional[Lexicon] = None,
) -> List[Form]:
    """Return every analysis of ``form`` (deterministic order, may be empty).

    The input is normalised first (stress marks stripped, lowercase, the
    documented folds of :mod:`oldrus.orthography`); a folded input that hits a
    table form is still reported, but callers who need the folds should use
    :func:`analyze_with_normalization`. Homographs across lemmas and syncretic
    slots are all returned; ``primary`` flags the canonical entry of a slot.
    """
    return analyze_with_normalization(form, lexicon=lexicon)[1]


def analyze_with_normalization(
    form: str,
    *,
    lexicon: Optional[Lexicon] = None,
) -> Tuple[orthography.Normalized, List[Form]]:
    """Like :func:`analyze` but also returns what normalisation was applied."""
    lex = lexicon or load_lexicon()
    normalized = orthography.normalize(form)
    if not normalized.form:
        return normalized, []
    return normalized, list(lex.index().get(normalized.form, ()))
