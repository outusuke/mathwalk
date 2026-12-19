from __future__ import annotations

import sympy as sp

from . import verify as V
from .errors import SOFT_ERRORS
from .models import Solution, make_step, fmt, fmt_latex, sub
from .teach import zero_product_subs
from .walks import standard_walk, zero_product_walk

_COS2 = [("1 − 2sin²x", lambda S, C: 1 - 2 * S ** 2),
         ("2cos²x − 1", lambda S, C: 2 * C ** 2 - 1),
         ("cos²x − sin²x", lambda S, C: C ** 2 - S ** 2)]


def _single_var(e, S, C):
    fs = e.free_symbols
    return fs and (fs == {S} or fs == {C}) and sp.Poly(e, *fs).total_degree() <= 2


def _merge(xs, n):
    out = list(xs)
    while True:
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                pa, pb = out[i].coeff(n), out[j].coeff(n)
                if pa == 0 or sp.simplify(pa - pb) != 0:
                    continue
                gap = sp.simplify(out[j].subs(n, 0) - out[i].subs(n, 0))
                if sp.simplify(gap - pa / 2) == 0 or sp.simplify(gap + pa / 2) == 0:
                    half = pa / 2
                    base = out[i].subs(n, 0)
                    base -= half * sp.floor(sp.N(base / half, 30))
                    out[i] = sp.nsimplify(base) + half * n
                    out.pop(j)
                    break
            else:
                continue
            break
        else:
            return out


def _reverse_double_angle(eq, x, f, S, C, back, double, problem):
    from .transcendental import solve_trig, _eq
    if double:
        return None
    G = sp.expand(f.subs({sp.sin(x): S, sp.cos(x): C}))
    try:
        P = sp.Poly(G, S, C)
    except sp.PolynomialError:
        return None
    a, k = P.coeff_monomial(S * C), P.coeff_monomial(1)
    if a == 0 or k == 0 or set(P.monoms()) - {(1, 1), (0, 0)}:
        return None
    eq2 = _eq(sp.sin(2 * x), sp.nsimplify(-2 * k / a))
    part = solve_trig(eq2, x, fmt(eq2))
    if part is None:
        return None
    ok = sp.simplify(sp.expand_trig(f - (a / 2) * (eq2.lhs - eq2.rhs))) == 0
    sol = Solution(problem=problem, type="trig_equation")
    sol.steps = [make_step("reverse_double_angle", "Spot sin x · cos x and combine it into one sine of the double angle.", eq, eq2, ok,
                           substeps=[sub("The double-angle identity sin 2θ = 2 sin θ cos θ also works backwards: a product sin x · cos x is half of sin 2x.",
                                         r"\sin\theta\cos\theta = \tfrac12\sin 2\theta"),
                                     sub(f"Replace {fmt(sp.expand(a * sp.sin(x) * sp.cos(x)))} by {fmt(a / 2)}·sin(2x), then isolate sin(2x) as usual.",
                                         fmt_latex(eq2))])] + part.steps
    sol.answer, sol.answer_latex, sol.alt_forms, sol.check = part.answer, part.answer_latex, part.alt_forms, part.check
    if hasattr(part, "_xs"):
        sol._xs = part._xs
    sol.verified = all(st.verified for st in sol.steps)
    return sol


def solve_trig_identity(eq, x, problem):
    from .transcendental import solve_trig, _eq, n
    f = sp.expand(eq.lhs - eq.rhs)
    atoms = [t for t in f.atoms(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc) if t.has(x)]
    if not atoms or any(not isinstance(t, (sp.sin, sp.cos)) or t.args[0] not in (x, 2 * x) for t in atoms):
        return None
    double = any(t.args[0] == 2 * x for t in atoms)
    S, C = sp.Dummy("S"), sp.Dummy("C")
    sx, cx = sp.sin(x), sp.cos(x)
    back = {S: sx, C: cx}
    pick = None
    for label, form in (_COS2 if double else [(None, None)]):
        rules = {sp.sin(2 * x): 2 * S * C}
        if form:
            rules[sp.cos(2 * x)] = form(S, C)
        G = sp.expand(f.subs(rules).subs({sx: S, cx: C}))
        if G.has(x):
            continue
        coef, facs = sp.factor_list(G)
        if facs and all(_single_var(b, S, C) for b, _ in facs) and (len(facs) > 1 or double):
            pick = (label, rules, G, coef, facs)
            break
    if pick is None:
        return _reverse_double_angle(eq, x, f, S, C, back, double, problem)
    label, rules, G, coef, facs = pick
    sol = Solution(problem=problem, type="trig_equation")
    cur = eq
    if double:
        new = lambda e: e.subs({k: v.subs(back) for k, v in rules.items()})
        eq1 = _eq(new(eq.lhs), new(eq.rhs))
        ident = []
        if sp.sin(2 * x) in atoms:
            ident.append(sub("Double-angle identity for sine: sin 2θ = 2 sin θ cos θ. Our equation has an angle 2x, so we rewrite it with the angle x.",
                             r"\sin 2\theta = 2\sin\theta\cos\theta"))
        if sp.cos(2 * x) in atoms:
            ident.append(sub("Double-angle identities for cosine: cos 2θ = cos²θ − sin²θ = 1 − 2sin²θ = 2cos²θ − 1. "
                             f"We use {label}, because it leaves a neat equation.",
                             r"\cos 2\theta = \cos^2\theta - \sin^2\theta = 1 - 2\sin^2\theta = 2\cos^2\theta - 1"))
        ident.append(sub("Both forms mean exactly the same thing, so the equation does not change; it just uses the angle x everywhere.", fmt_latex(eq1)))
        ok = sp.simplify(sp.expand_trig(eq.lhs - eq.rhs - (eq1.lhs - eq1.rhs))) == 0
        sol.steps.append(make_step("double_angle", "Use a double-angle identity to write everything with the angle x.", cur, eq1, ok, substeps=ident))
        cur = eq1
    Px = G.subs(back)
    zero = _eq(Px, 0)
    if fmt(cur) != fmt(zero):
        sol.steps.append(make_step("move_to_one_side", "Move everything to the left side so the right side is 0.", cur, zero,
                                   sp.expand(cur.lhs - cur.rhs - Px) == 0,
                                   substeps=[sub("A product can only be solved when it equals 0, so first get 0 on the right (subtract the right side from both sides).",
                                                 fmt_latex(zero))],
                                   walk=standard_walk(cur.lhs, cur.rhs, zero.lhs)))
        cur = zero
    prod = sp.Mul(coef, *[b ** m for b, m in facs]).subs(back)
    if len(facs) == 1 and facs[0][1] == 1:
        parts = [facs[0][0]]
        cases_eq = [cur]
    else:
        gcd_g = sp.gcd_terms(G)
        fsub = [sub("Look for something that appears in every term. Taking it out in front of a bracket turns the sum into a product.",
                    fmt_latex(_eq(Px, prod)))]
        if gcd_g != G:
            fsub.append(sub("Here every term contains the same factor, so take it out.", fmt_latex(_eq(Px, sp.factor_terms(Px)))))
        sol.steps.append(make_step("factor", "Factor: write the left side as a product.", cur, _eq(prod, 0),
                                   sp.expand(Px - prod) == 0, substeps=fsub))
        parts = []
        for b, _ in facs:
            if b not in parts:
                parts.append(b)
        cases_eq = [_eq(b.subs(back), 0) for b in parts]
        sol.steps.append(make_step("zero_product", "If a product is 0, at least one factor is 0. Set each factor to 0.",
                                   _eq(prod, 0), cases_eq, sp.expand(sp.Mul(coef, *[b ** m for b, m in facs]) - G) == 0,
                                   substeps=zero_product_subs([b.subs(back) for b in parts], x),
                                   walk=zero_product_walk(_eq(prod, 0), cases_eq)))
    xs_all, ok_all, proved = [], True, True
    for ce in cases_eq:
        part = solve_trig(ce, x, fmt(ce))
        if part is None:
            return None
        if getattr(part, "_xs", None) is None:
            if part.answer != "No solution":
                return None
            first = True
            for st in part.steps:
                st.explain = (f"For {fmt(ce.lhs)} = 0: " if first else "") + st.explain
                first = False
                sol.steps.append(st)
            continue
        first = True
        for st in part.steps:
            st.explain = (f"For {fmt(ce.lhs)} = 0: " if first else "") + st.explain
            first = False
            sol.steps.append(st)
        ok_all = ok_all and part.check != "none" and part.verified
        proved = proved and part.check == "exact" and part.verified
        xs_all += part._xs
    if not xs_all:
        sol.answer = sol.answer_latex = "No solution"
        sol.verified = all(s.verified for s in sol.steps) and sp.solveset(eq, x, sp.S.Reals) == sp.S.EmptySet
        return sol
    xs_all = list(dict.fromkeys(sp.expand(v) for v in xs_all))
    merged = _merge(xs_all, n)
    if len(merged) < len(xs_all):
        pts = lambda L: sorted({round(float(sp.N(v.subs(n, k))), 6) for v in L for k in range(-8, 9)
                                if -9 < float(sp.N(v.subs(n, k))) < 9})
        sol.steps.append(make_step("combine_families", "Two families whose angles are half a period apart can be written as one family with the smaller period.",
                                   [_eq(x, v) for v in xs_all], [_eq(x, v) for v in merged], pts(xs_all) == pts(merged),
                                   substeps=[sub("For example x = 2πn + π/2 and x = 2πn + 3π/2 are π apart (half of 2π), so together they are x = πn + π/2.")]))
        xs_all = merged
    ok = ok_all
    for v in xs_all:
        for k in range(-6, 7):
            val = v.subs(n, k)
            if abs(sp.N(eq.lhs.subs(x, val) - eq.rhs.subs(x, val))) > 1e-8:
                ok = False
    mine = sorted({round(float(sp.N(v.subs(n, k))), 6) for v in xs_all for k in range(-6, 7)
                   if -1e-9 <= float(sp.N(v.subs(n, k))) < float(sp.N(2 * sp.pi)) - 1e-9})
    try:
        ref = sorted({round(float(sp.N(v)), 6) for v in sp.solveset(eq, x, sp.Interval.Ropen(0, 2 * sp.pi))})
    except SOFT_ERRORS:
        ref = None
    ok = ok and ref is not None and mine == ref
    sol.answer = "   or   ".join(f"{x} = {fmt(v)}" for v in xs_all) + "   (n = any integer)"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(v)}" for v in xs_all) + r"\quad (n\in\mathbb{Z})"
    sol.alt_forms = ["Between 0 and 2π: " + ", ".join(f"{r_:.4f}" for r_ in mine)]
    if not (ok and proved):
        sol.check = V.sampled(ok)
    sol.verified = all(s.verified for s in sol.steps)
    return sol
