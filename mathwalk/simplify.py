"""Pick a genuinely simpler form of an expression, or report that there is none."""
from __future__ import annotations

import sympy as sp
from .errors import SOFT_ERRORS

from .models import fmt


def simpler_form(cur):
    """Return a strictly shorter equivalent of `cur`, or None if nothing is simpler.

    Tries several simplifiers and keeps the one with the shortest plain-text form.
    Equal length counts as 'not simpler', so e.g. x^2*cos(x) + 2*x*sin(x) is kept as is
    instead of being rewritten as x*(x*cos(x) + 2*sin(x)).
    """
    base = len(fmt(cur))
    best, best_len = None, base
    for fn in (sp.simplify, sp.factor, sp.expand, sp.trigsimp, sp.cancel, sp.together):
        try:
            cand = fn(cur)
        except SOFT_ERRORS:
            continue
        n = len(fmt(cand))
        if cand != cur and n < best_len:
            best, best_len = cand, n
    return best
