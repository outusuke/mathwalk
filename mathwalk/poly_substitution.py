"""Equations like x^4 - 5x^2 + 4 = 0 (only x^2k, x^k and a constant) solved by substituting u = x^k."""
from __future__ import annotations

import sympy as sp

from . import verify as V
from .advanced import _check_step, _closed_form_roots, _eq, _finish, _inner
from .models import Solution, fmt, fmt_latex, make_step, sub
from .walks import let_walk, put_back_walk, roots_walk


def disguised_quadratic(poly, x):
    """(k, a, b, c) when poly = a·x^2k + b·x^k + c with k >= 2, else None."""
    try:
        p = sp.Poly(poly, x)
    except sp.PolynomialError:
        return None
    deg = p.degree()
    if deg < 4 or deg % 2 or len(p.terms()) < 2:
        return None
    k = deg // 2
    if any(m[0] not in (0, k, deg) for m, _c in p.terms()):
        return None
    return k, p.coeff_monomial(x**deg), p.coeff_monomial(x**k), p.coeff_monomial(1)


def solve_by_substitution(eq, x, problem):
    shape = disguised_quadratic(sp.expand(eq.lhs - eq.rhs), x)
    if shape is None:
        return None
    k, a, b, c = shape
    poly = sp.expand(eq.lhs - eq.rhs)
    u = sp.Symbol("t" if x.name == "u" else "u")
    sol = Solution(problem=problem, type="polynomial_equation")
    cur = eq
    if eq.rhs != 0:
        cur = _eq(poly, 0)
        sol.steps.append(make_step("move_terms", "Move everything to one side so the other side is 0.", eq, cur, V.equiv(eq, cur, x)))
    xk = x**k
    quad = _eq(a * u**2 + b * u + c, 0)
    sol.steps.append(make_step(
        "substitute", f"Every power of x here is a power of {fmt(xk)}, because x^{2*k} = ({fmt(xk)})². "
        f"Let {u} = {fmt(xk)} to get a quadratic equation in {u}.", cur, quad,
        sp.expand((a * u**2 + b * u + c).subs(u, xk) - poly) == 0,
        substeps=[sub(f"Let {u} = {fmt(xk)}.", rf"{u} = {sp.latex(xk)}"),
                  sub(f"Then x^{2*k} = ({fmt(xk)})² = {u}².", rf"x^{{{2*k}}} = \left({sp.latex(xk)}\right)^2 = {u}^2")],
        walk=let_walk(fmt_latex(cur), u, xk, fmt_latex(quad))))
    us, subs = _inner(quad, u)
    sol.steps.append(make_step("solve_u", f"Solve the quadratic equation for {u}.", quad,
                               [_eq(u, r) for r in us] or "no solutions", V.roots_are(quad, us, u), substeps=subs,
                               walk=roots_walk(quad, u, us) if us else None))
    cases = [_eq(xk, r) for r in us]
    sol.steps.append(make_step(
        "back_substitute", f"Put {fmt(xk)} back in place of {u}: each value of {u} gives an equation in x.", [_eq(u, r) for r in us], cases,
        V.same_set(sp.Union(*[sp.solveset(xk - r, x, V.CX) for r in us]), sp.solveset(poly, x, V.CX)),
        substeps=[sub(f"Since {u} = {fmt(xk)}, replace {u} by {fmt(xk)} in each answer.")],
        walk=put_back_walk(u, xk, us)))
    roots = []
    for e, r in zip(cases, us):
        found = _closed_form_roots(e, x)
        if found is None:
            return None
        roots += found
        why = ("Take the square root of both sides. Remember the ±: both +√ and −√ work."
               if k == 2 else f"Solve {fmt(e)}.")
        sol.steps.append(make_step("solve_case", why, e, "   or   ".join(f"{x} = {fmt(t)}" for t in found),
                                   V.roots_are(e, found, x), walk=roots_walk(e, x, found)))
    roots = sorted(set(roots), key=lambda r: (sp.im(sp.N(r)) != 0, sp.re(sp.N(r)), sp.im(sp.N(r))))
    _check_step(sol, eq, x, roots)
    return _finish(sol, eq, x, roots, how="complex")


def add_method(sol, eq, x, problem):
    if not any(st.rule == "factor" for st in sol.steps) or not sol.detailed:
        return
    alt = solve_by_substitution(eq, x, problem)
    if alt is None or not alt.verified or alt.answer != sol.answer:
        return
    for key, title, other in (("factoring", "By factoring", sol), ("substitution", "By substitution", alt)):
        other.finalize()
        sol.methods.append({"key": key, "title": title, "default": other is sol, "steps": other.steps,
                            "answer": other.answer, "answer_latex": other.answer_latex, "check": other.check})
