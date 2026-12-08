from __future__ import annotations

import sympy as sp

from . import verify as V
from .errors import SOFT_ERRORS
from .models import Solution, make_step, fmt, fmt_latex, sub
from .teach import linear_solve_subs

_RULES = {
    sp.sin: ("Two angles have the same sine when they reach the same height on the unit circle. "
             "That happens when the angles are equal, or mirror images of each other across the vertical axis (A and π − B).",
             r"\sin A = \sin B \;\Rightarrow\; A = B + 2\pi n \;\text{ or }\; A = \pi - B + 2\pi n"),
    sp.cos: ("Two angles have the same cosine when they reach the same horizontal position on the unit circle. "
             "That happens when the angles are equal or opposite (A and −B).",
             r"\cos A = \cos B \;\Rightarrow\; A = B + 2\pi n \;\text{ or }\; A = -B + 2\pi n"),
    sp.tan: ("The tangent repeats every half turn (π), so two angles have the same tangent when they differ by a multiple of π.",
             r"\tan A = \tan B \;\Rightarrow\; A = B + \pi n"),
}


def _linear(a, x):
    try:
        return sp.Poly(a, x).degree() <= 1 and all(c.is_Rational or c.is_number for c in sp.Poly(a, x).all_coeffs())
    except sp.PolynomialError:
        return False


def solve_trig_equal(eq, x, problem):
    from .transcendental import _eq, n
    from .trig_identity import _merge
    lhs, rhs = eq.lhs, eq.rhs
    if not (isinstance(lhs, (sp.sin, sp.cos, sp.tan)) and isinstance(rhs, (sp.sin, sp.cos, sp.tan))):
        return None
    A, B = lhs.args[0], rhs.args[0]
    if not (_linear(A, x) and _linear(B, x)) or not (A.has(x) or B.has(x)):
        return None
    fl, fr = type(lhs), type(rhs)
    if sp.tan in (fl, fr) and fl is not fr:
        return None
    sol = Solution(problem=problem, type="trig_equation")
    cur = eq
    if fl is not fr:
        if fl is sp.cos:
            A = sp.pi / 2 - A
        if fr is sp.cos:
            B = sp.pi / 2 - B
        eq2 = _eq(sp.sin(A), sp.sin(B))
        sol.steps.append(make_step("cofunction", "Write the cosine as a sine, so both sides are the same function.", cur, eq2,
                                   sp.simplify(sp.cos(lhs.args[0] if fl is sp.cos else rhs.args[0]) - sp.sin(sp.pi / 2 - (lhs.args[0] if fl is sp.cos else rhs.args[0]))) == 0,
                                   substeps=[sub("Cosine and sine are linked: cos θ = sin(π/2 − θ). This is true because the angles π/2 − θ and θ together make a right angle.",
                                                 r"\cos\theta = \sin\left(\frac{\pi}{2}-\theta\right)"),
                                             sub("Replace each cosine in the equation this way.", fmt_latex(eq2))]))
        cur = eq2
        fl = fr = sp.sin
    T = fl
    fams = {sp.sin: [B, sp.pi - B], sp.cos: [B, -B], sp.tan: [B]}[T]
    period = sp.pi if T is sp.tan else 2 * sp.pi
    cases = [_eq(A, f + period * n) for f in fams]
    text, tex = _RULES[T]
    xs = []
    for c in cases:
        val = sp.solve(c, x)
        if len(val) != 1 or sp.expand(val[0]).coeff(n) == 0:
            return None
        xs.append(sp.expand(val[0]))
    angle_ok = all(abs(sp.N(sp.sin(A.subs(x, v.subs(n, k)) - B.subs(x, v.subs(n, k))) if T is sp.tan
                            else sp.sin(A.subs(x, v.subs(n, k))) - sp.sin(B.subs(x, v.subs(n, k))) if T is sp.sin
                            else sp.cos(A.subs(x, v.subs(n, k))) - sp.cos(B.subs(x, v.subs(n, k))))) < 1e-9
                   for v in xs for k in range(-5, 6))
    sol.steps.append(make_step("equal_angles", "When two sines/cosines/tangents are equal, compare the ANGLES inside them.", cur, cases, angle_ok,
                               substeps=[sub(text, tex),
                                         sub("Here n is any whole number (…, −2, −1, 0, 1, 2, …): it counts full turns.",
                                             r" \quad\text{or}\quad ".join(fmt_latex(c) for c in cases))]))
    for c, v in zip(cases, xs):
        sol.steps.append(make_step("solve_linear", f"Solve {fmt(c)} for {fmt(x)}.", c, _eq(x, v),
                                   sp.simplify((c.lhs - c.rhs).subs(x, v)) == 0,
                                   substeps=linear_solve_subs(c, x) or [sub(f"{fmt(x)} = {fmt(v)}", fmt_latex(_eq(x, v)))]))
    if T is sp.tan:
        bad = lambda v, k: any(abs(sp.N(sp.cos(ang.subs(x, v.subs(n, k))))) < 1e-9 for ang in (A, B))
        fixed = []
        for v in xs:
            if not any(bad(v, k) for k in range(-12, 13)):
                fixed.append(v)
                continue
            for m in (2, 3, 4, 6):
                good = [r for r in range(m) if not any(bad(v, k) for k in range(-12, 13) if k % m == r)]
                if good and len(good) < m:
                    fixed += [sp.expand(v.subs(n, m * n + r)) for r in good]
                    break
            else:
                return None
        if fixed != xs:
            sol.steps.append(make_step("exclude_undefined", "Remove angles where the tangent does not exist.", [_eq(x, v) for v in xs], [_eq(x, v) for v in fixed],
                                       not any(bad(v, k) for v in fixed for k in range(-12, 13)),
                                       substeps=[sub("tan θ = sin θ / cos θ, so it does not exist where cos θ = 0 (θ = π/2, 3π/2, …). "
                                                     "An angle that makes either side undefined cannot be a solution."),
                                                 sub("Keep only the values of n for which both tangents exist.")]))
            xs = fixed
    xs = list(dict.fromkeys(xs))
    merged = _merge(xs, n)
    pts = lambda L, lo, hi: sorted({round(float(sp.N(v.subs(n, k))), 6) for v in L for k in range(-12, 13)
                                    if lo <= float(sp.N(v.subs(n, k))) < hi})
    if len(merged) < len(xs):
        sol.steps.append(make_step("combine_families", "Two families whose angles are half a period apart can be written as one family with the smaller period.",
                                   [_eq(x, v) for v in xs], [_eq(x, v) for v in merged],
                                   pts(xs, -9, 9) == pts(merged, -9, 9)))
        xs = merged
    ok = True
    for v in xs:
        for k in range(-5, 6):
            val = v.subs(n, k)
            d = sp.N(eq.lhs.subs(x, val) - eq.rhs.subs(x, val))
            if not d.is_finite or abs(d) > 1e-8:
                ok = False
    try:
        ref = sorted({round(float(sp.N(v)), 6) for v in sp.solveset(eq, x, sp.Interval.Ropen(0, 2 * sp.pi))})
    except SOFT_ERRORS:
        ref = None
    ok = ok and ref is not None and pts(xs, 0, float(sp.N(2 * sp.pi)) - 1e-9) == ref
    sol._xs = xs
    sol.answer = "   or   ".join(f"{x} = {fmt(v)}" for v in xs) + "   (n = any integer)"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(v)}" for v in xs) + r"\quad (n\in\mathbb{Z})"
    sol.alt_forms = ["Between 0 and 2π: " + ", ".join(f"{r_:.4f}" for r_ in pts(xs, 0, float(sp.N(2 * sp.pi)) - 1e-9))]
    sol.check = V.sampled(ok)
    sol.verified = all(s.verified for s in sol.steps) and sol.check == "exact"
    return sol
