"""Simplify a rational expression by factoring and cancelling common factors,
e.g. (x^2-4)/(x-2) -> (x-2)(x+2)/(x-2) -> x+2 (x != 2)."""
from __future__ import annotations

import sympy as sp

from .limit_walks import cancel_lines
from .models import Solution, make_step, fmt, fmt_latex, sub, Ratio
from .verify import same_expr
from .walkthrough import board_frame, result as green


def _frac(n, d):
    return Ratio(n, d)


def factor_hint(p, x):
    """Name the factoring rule that applies to polynomial p (or None)."""
    p = sp.expand(p)
    f = sp.factor(p)
    if f == p:
        return None
    try:
        poly = sp.Poly(p, x)
    except sp.PolynomialError:
        return None
    cs = poly.all_coeffs()
    if poly.degree() == 2 and len(cs) == 3 and cs[1] == 0 and cs[0] * cs[2] < 0 \
            and sp.sqrt(abs(cs[0])).is_rational and sp.sqrt(abs(cs[2])).is_rational:
        return ("Difference of squares: a² − b² = (a − b)(a + b)",
                r"a^2-b^2=(a-b)(a+b)")
    if poly.degree() == 2 and sp.discriminant(poly) == 0:
        return ("Perfect-square trinomial: a² ± 2ab + b² = (a ± b)²", r"a^2\pm 2ab+b^2=(a\pm b)^2")
    g = sp.gcd_list(cs)
    if poly.degree() >= 1 and (g != 1 or p.subs(x, 0) == 0):
        return ("Take out the common factor.", "")
    if poly.degree() == 2:
        return ("Find two numbers that multiply to c and add to b, then write (x + m)(x + n).", "")
    return ("Factor the polynomial.", "")


def simplify_rational(expr, problem) -> Solution | None:
    """Return a Solution, or None when there is nothing to cancel."""
    syms = sorted(expr.free_symbols, key=lambda s: s.name)
    if len(syms) != 1:
        return None
    x = syms[0]
    tog = sp.together(expr)
    num, den = sp.fraction(tog)
    if not den.has(x):
        return None
    try:
        if sp.Poly(den, x).degree() < 1:
            return None
        sp.Poly(num, x)
    except sp.PolynomialError:       # sin(x)/cos(x), e^x/(e^x+1): not a ratio of polynomials in x
        return None
    g = sp.gcd(num, den)
    if g.is_number:                       # nothing to cancel
        return None

    sol = Solution(problem=problem, type="simplify_rational")
    cur = expr
    if expr.is_Add:                       # sum of fractions -> one fraction first
        one = _frac(sp.expand(num), sp.expand(den))
        sol.steps.append(make_step("common_denominator", "Put everything over a common denominator.",
                                   expr, one, same_expr(expr, one.expr)))
        cur = one
    fn, fd = sp.factor(num), sp.factor(den)
    subs = []
    for label, p in (("numerator", num), ("denominator", den)):
        h = factor_hint(p, x)
        if h:
            subs.append(sub(f"{label.capitalize()} {fmt(sp.expand(p))}: {h[0]}", h[1]))
    factored = _frac(fn, fd)
    sol.steps.append(make_step("factor", "Factor the numerator and the denominator.",
                               cur, factored, same_expr(getattr(cur, 'expr', cur), factored.expr), substeps=subs,
                               walk=[board_frame(fmt_latex(cur), "Start from this."),
                                     board_frame(r"\begin{gathered}" + rf"\text{{top: }}{sp.latex(sp.expand(num))} = {green(sp.latex(fn))}"
                                                 + r" \\ " + rf"\text{{bottom: }}{sp.latex(sp.expand(den))} = {green(sp.latex(fd))}" + r"\end{gathered}",
                                                 "Factor each one."),
                                     board_frame(green(fmt_latex(factored)), "Put the factors back in the fraction.")]))

    result = sp.cancel(tog)
    bad = sorted(sp.solve(den, x), key=lambda r: sp.re(sp.N(r)))
    cancelled = sp.factor(g)
    factored_tex, struck_tex, _ = cancel_lines(num, den, x)
    note = f"{x} ≠ {', '.join(fmt(b) for b in bad)}" if bad else ""
    sol.steps.append(make_step(
        "cancel_common_factor",
        f"Cancel the common factor {fmt(cancelled)} from the top and the bottom."
        + (f" (This is only allowed when {note}.)" if note else ""),
        factored, result, same_expr(factored.expr, result),
        substeps=[sub("A factor that appears in both numerator and denominator divides to 1: (a·b)/a = b.")],
        walk=[board_frame(factored_tex, "Factor the top and the bottom."),
              board_frame(struck_tex, f"Both contain the factor {fmt(cancelled)}: cross it out."),
              board_frame(green(fmt_latex(result)), "What is left.")]))
    sol.answer = fmt(result) + (f"   ({note})" if note else "")
    sol.answer_latex = fmt_latex(result) + (rf"\quad ({x} \neq {', '.join(fmt_latex(b) for b in bad)})" if bad else "")
    sol.verified = all(s.verified for s in sol.steps)
    return sol
