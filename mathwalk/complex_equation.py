"""Equations in one unknown whose constants are not real, e.g. x + e^(i*pi/3) = 1. Every root is exact and checked."""
from __future__ import annotations

import sympy as sp

from .errors import SOFT_ERRORS
from .models import Solution, fmt, fmt_latex, make_step


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


def _clean(c):
    return sp.simplify(sp.expand_complex(c))


def _tidy(r):
    """sqrt(I) reads better as sqrt(2)/2 + sqrt(2)*I/2, but only when the expanded form has plain radicands."""
    if r.has(sp.sin, sp.cos, sp.exp):
        return r
    flat = sp.simplify(sp.expand_complex(r))
    plain = not flat.has(sp.sin, sp.cos, sp.exp) and all(p.base.is_Rational for p in flat.atoms(sp.Pow) if p.exp.is_Rational and not p.exp.is_Integer)
    return flat if plain else r


def _order(r):
    return (sp.im(sp.N(r)) != 0, sp.re(sp.N(r)), sp.im(sp.N(r)))


def solve_complex_equation(eq, x, problem):
    """None if the equation is not a polynomial in x or its roots have no closed form."""
    diff = eq.lhs - eq.rhs
    if not diff.is_polynomial(x):
        return None
    try:
        coeffs = [_clean(c) for c in sp.Poly(sp.expand(diff), x).all_coeffs()]
        poly = sum(c * x**k for k, c in enumerate(reversed(coeffs)))
        found = sp.roots(sp.Poly(poly, x)) if poly != 0 else {}
    except (sp.PolynomialError, *SOFT_ERRORS):
        return None
    degree = sp.degree(poly, x) if poly != 0 else 0
    if sum(found.values()) != degree:
        return None
    multiplicity = {_tidy(r): m for r, m in found.items()}
    roots = sorted(multiplicity, key=_order)

    sol = Solution(problem=problem, type="equation")
    std = _eq(poly, 0)
    sol.steps.append(make_step(
        "move_terms", "Write i as the imaginary unit, evaluate its powers of e, and move everything to one side.",
        eq, std, sp.simplify(sp.expand_complex(diff - poly)) == 0))
    if poly == 0:
        sol.answer = sol.answer_latex = "All real numbers"
        sol.verified = all(s.verified for s in sol.steps)
        return sol
    if degree == 0:
        sol.answer = sol.answer_latex = "No solution"
        sol.verified = all(s.verified for s in sol.steps)
        return sol

    shown = "   or   ".join(f"{fmt(x)} = {fmt(r)}" for r in roots)
    sol.steps.append(make_step(
        "solve_polynomial", f"Solve this degree {degree} equation. Counting repeated roots, it has {degree} roots, and these are all of them.",
        std, shown, _clean(sp.expand(coeffs[0] * sp.prod([(x - r)**m for r, m in multiplicity.items()]) - poly)) == 0))
    parts, ok = [], True
    for r in roots:
        gap = _clean(diff.subs(x, r))
        ok = ok and gap == 0
        parts.append(f"{fmt(x)} = {fmt(r)}: {'✓' if gap == 0 else '✗'}")
    sol.steps.append(make_step("check", "Check each answer in the original equation.", eq, "   and   ".join(parts), ok))
    sol.answer = shown
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{fmt_latex(x)} = {fmt_latex(r)}" for r in roots)
    sol.verified = all(s.verified for s in sol.steps)
    return sol
