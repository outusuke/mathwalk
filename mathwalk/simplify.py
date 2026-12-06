"""Pick a genuinely simpler form of an expression, or report that there is none."""
from __future__ import annotations

import sympy as sp
from .errors import SOFT_ERRORS

from .models import fmt


def _realify(e):
    """(e with every letter replaced by a real dummy, the map back)."""
    fwd = {s: sp.Dummy(s.name, real=True) for s in e.free_symbols}
    return e.xreplace(fwd), {v: k for k, v in fwd.items()}


def same_expr_real(a, b) -> bool:
    """Equal for every real value of the letters (the solver only works with real numbers)."""
    try:
        fwd = {s: sp.Dummy(s.name, real=True) for s in a.free_symbols | b.free_symbols}
        ra, rb = a.xreplace(fwd), b.xreplace(fwd)
        return sp.simplify(ra - rb) == 0 or sp.simplify(sp.factor(ra) - sp.factor(rb)) == 0
    except SOFT_ERRORS:
        return False


def simpler_form(cur, real=False):
    """Return a strictly shorter equivalent of `cur`, or None if nothing is simpler.

    Tries several simplifiers and keeps the one with the shortest plain-text form.
    Equal length counts as 'not simpler', so e.g. x^2*cos(x) + 2*x*sin(x) is kept as is
    instead of being rewritten as x*(x*cos(x) + 2*sin(x)).
    """
    base = len(fmt(cur))
    best, best_len = None, base
    work, back = _realify(cur) if real else (cur, {})
    for fn in (sp.simplify, sp.factor, sp.expand, sp.trigsimp, sp.cancel, sp.together):
        try:
            cand = fn(work).xreplace(back)
        except SOFT_ERRORS:
            continue
        n = len(fmt(cand))
        if cand != cur and n < best_len:
            best, best_len = cand, n
    return best
