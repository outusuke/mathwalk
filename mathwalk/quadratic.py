"""Quadratic equations: factoring when possible, else the quadratic formula.

Each step carries "Show how" sub-steps: identify a, b, c, the discriminant, the
search for two numbers (multiply to c / ac, add to b), and a check of every root.
"""
from __future__ import annotations

import sympy as sp

from .models import Solution, Step, make_step, fmt, fmt_latex, sub
from .verify import solution_set, same_set
from . import walks


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


def _abc_substeps(a, b, c):
    return sub(f"Identify the coefficients of a·x² + b·x + c = 0:  a = {fmt(a)},  b = {fmt(b)},  c = {fmt(c)}.",
               f"a = {fmt_latex(a)},\\quad b = {fmt_latex(b)},\\quad c = {fmt_latex(c)}")


def _disc_substeps(a, b, c, D):
    w = lambda v: f"({fmt(v)})" if (v < 0 or not v.is_Integer) else fmt(v)
    out = [sub("Discriminant: D = b² − 4ac.", r"D = b^2 - 4ac"),
           sub(f"D = {w(b)}² − 4·{w(a)}·{w(c)} = {fmt(D)}.",
               f"D = \\left({fmt_latex(b)}\\right)^2 - 4\\left({fmt_latex(a)}\\right)\\left({fmt_latex(c)}\\right) = {fmt_latex(D)}")]
    if D < 0:
        out.append(sub("D < 0: there are no real roots (the two roots are complex)."))
    elif D == 0:
        out.append(sub("D = 0: there is exactly one (repeated) real root."))
    else:
        root = sp.sqrt(D)
        if root.is_rational:
            out.append(sub(f"D > 0 and D = {fmt(root)}² is a perfect square: two rational roots, so the quadratic factors."))
        else:
            out.append(sub("D > 0 but not a perfect square: two real irrational roots, so it will not factor over the rationals."))
    return out


def _pairs(n):
    """All integer pairs (p, q), p <= q, with p*q = n (n != 0)."""
    out = []
    for d in range(1, abs(n) + 1):
        if n % d == 0:
            e = n // d
            for p, q in ((d, e), (-d, -e)):
                if p <= q and (p, q) not in out:
                    out.append((p, q))
    return sorted(out)


def _find_pair(prod, total):
    """Substeps for 'find two numbers that multiply to prod and add to total'."""
    lines, found = [], None
    for p, q in _pairs(prod):
        ok = p + q == total
        lines.append(f"{p} × {q} = {prod}, sum {p + q}" + ("  ✓" if ok else ""))
        if ok:
            found = (p, q)
    shown = lines if len(lines) <= 12 else lines[:12] + ["…"]
    return found, sub("Pairs: " + ";   ".join(shown) + ".")


def _factor_substeps(a, b, c, x, D):
    """Explain how the quadratic a x² + b x + c is factored."""
    out = [_abc_substeps(a, b, c)] + _disc_substeps(a, b, c, D)
    if not all(v.is_Integer for v in (a, b, c)):
        out.append(sub("The coefficients are not all whole numbers, so factor using rational numbers."))
        return out
    a, b, c = int(a), int(b), int(c)
    if c == 0:
        out.append(sub(f"c = 0, so every term contains x: factor x out of {fmt(a*x**2 + b*x)}.",
                       f"{fmt_latex(a*x**2 + b*x)} = {fmt_latex(sp.factor(a*x**2 + b*x))}"))
        return out
    ac = a * c
    if a == 1:
        out.append(sub(f"Find two numbers that multiply to c = {c} and add to b = {b}."))
        pair, line = _find_pair(c, b)
        out.append(line)
        if pair:
            p, q = pair
            prod = sp.Mul(x + p, x + q, evaluate=False)
            out.append(sub(f"The numbers are {p} and {q}, so x² + ({b})x + ({c}) = (x + ({p}))(x + ({q})).",
                           f"{fmt_latex(x**2 + b*x + c)} = {sp.latex(prod)}"))
        return out
    out.append(sub(f"a ≠ 1, so use the a·c method: find two numbers that multiply to a·c = {a}·{c} = {ac} "
                   f"and add to b = {b}."))
    pair, line = _find_pair(ac, b)
    out.append(line)
    if pair:
        m, n = pair
        out.append(sub(f"The numbers are {m} and {n}. Split the middle term: {b}x = {m}x + {n}x.",
                       f"{fmt_latex(a*x**2)} + {fmt_latex(m*x)} + {fmt_latex(n*x)} + {fmt_latex(c)}"))
        g1, g2 = sp.factor_terms(a*x**2 + m*x), sp.factor_terms(n*x + c)
        out.append(sub(f"Group and factor each pair: ({fmt(a*x**2 + m*x)}) + ({fmt(n*x + c)}) = {fmt(g1)} + ({fmt(g2)}).",
                       f"{fmt_latex(g1)} + \\left({fmt_latex(g2)}\\right)"))
        out.append(sub("Both groups now share a common bracket; factor it out to get the final factored form."))
    return out


def _check_step(eq, roots, x, expected):
    """'Check each root by substitution' step with one sub-step per root."""
    subs, ok_all, tx, ta = [], True, [], []
    for rt in roots:
        ph = sp.Symbol(f"({fmt(rt)})")
        lt, rtt = fmt(eq.lhs.subs(x, ph)), fmt(eq.rhs.subs(x, ph))
        lv, rv = sp.simplify(sp.expand(eq.lhs.subs(x, rt))), sp.simplify(sp.expand(eq.rhs.subs(x, rt)))
        ok = sp.simplify(lv - rv) == 0
        ok_all &= ok
        mark = "✓" if ok else "✗"
        lhs_l = sp.latex(eq.lhs, symbol_names={x: "\\left(" + sp.latex(rt) + "\\right)"})
        mark_l = r"\checkmark" if ok else r"\times"
        subs.append(sub(f"{x} = {fmt(rt)}:  {lt} = {rtt}  →  {fmt(lv)} = {fmt(rv)}  {mark}",
                        f"{x}={sp.latex(rt)}:\\; {lhs_l} = {sp.latex(eq.rhs)} \\;\\Rightarrow\\; "
                        f"{sp.latex(lv)} = {sp.latex(rv)}\\; {mark_l}"))
        tx.append(f"{x} = {fmt(rt)}: {fmt(lv)} = {fmt(rv)} {mark}")
        ta.append(f"{x}={sp.latex(rt)}:\\ {sp.latex(lv)}={sp.latex(rv)}\\ " + (r"\checkmark" if ok else r"\times"))
    return Step("check", "Check each root: substitute it back into the original equation.",
                fmt(eq), "   and   ".join(tx), fmt_latex(eq), r"\quad ".join(ta), ok_all, subs,
                walk=walks.quad_check_walk(eq, roots, x))


def solve_quadratic(eq: sp.Equality, x: sp.Symbol, problem: str) -> Solution:
    expected = solution_set(eq, x)
    sol = Solution(problem=problem, type="quadratic_equation")
    cur = eq

    def push(rule, explain, new, before=None, substeps=None, walk=None, ok=None):
        nonlocal cur
        if ok is None:       # text steps have no equation to compare, so they pass ok=
            ok = solution_set(new, x) == expected if not isinstance(new, str) else False
        sol.steps.append(make_step(rule, explain, cur if before is None else before, new, ok,
                                   substeps=substeps, walk=walk))
        cur = new

    std = sp.expand(eq.lhs - eq.rhs)
    std_eq = _eq(std, sp.S.Zero)
    if not (eq.lhs == std and eq.rhs == 0):
        push("standard_form", "Move every term to one side so the equation equals 0.", std_eq,
             substeps=[sub(f"Subtract ({fmt(eq.rhs)}) from both sides and combine like terms.")
                       if eq.rhs != 0 else sub("Expand and combine like terms.")])

    a, b, c = sp.Poly(std, x).all_coeffs()
    D = sp.expand(b**2 - 4*a*c)

    # ---- Try factoring over the rationals ---------------------------------
    _, factors = sp.factor_list(std, x)
    if all(sp.Poly(f, x).degree() == 1 for f, _m in factors):
        factored = sp.factor(std)
        push("factor", "Factor the quadratic.", _eq(factored, sp.S.Zero),
             substeps=_factor_substeps(a, b, c, x, D), walk=walks.quad_factor_walk(a, b, c, x, std, factored))
        pairs = sorted(((sp.solve(f, x)[0], f) for f, _m in factors), key=lambda t: float(sp.re(t[0])))
        lin = [f for _r, f in pairs]
        push("zero_product", "If a product is 0, at least one factor must be 0. Set each factor equal to 0.",
             [_eq(f, sp.S.Zero) for f in lin],
             substeps=[sub("Zero-product rule: if A·B = 0 then A = 0 or B = 0.")])
        roots = [rt for rt, _f in pairs]
        push("solve_factors", "Solve each simple equation.", [_eq(x, rt) for rt in roots],
             substeps=[sub(f"{fmt(f)} = 0  →  x = {fmt(rt)}") for rt, f in pairs])
        sol.answer = "   or   ".join(f"{x} = {fmt(rt)}" for rt in roots)
        sol.answer_latex = fmt_latex([_eq(x, rt) for rt in roots])
    else:
        # ---- Quadratic formula ----------------------------------------------
        push("discriminant", "Compute the discriminant D = b² − 4ac.",
             f"D = ({fmt(b)})² − 4·({fmt(a)})·({fmt(c)}) = {fmt(D)}",
             before=f"a = {fmt(a)},  b = {fmt(b)},  c = {fmt(c)}",
             ok=sp.expand(a * x**2 + b * x + c - std) == 0 and sp.expand(D - (b**2 - 4*a*c)) == 0,
             substeps=[_abc_substeps(a, b, c)] + _disc_substeps(a, b, c, D), walk=walks.quad_disc_walk(a, b, c, D))
        if D < 0:
            note = "D is negative, so there are no real solutions; the solutions are complex."
        else:
            note = "D is positive but not a perfect square, so the roots are irrational."
        f_roots = [sp.simplify((-b - sp.sqrt(D)) / (2*a)), sp.simplify((-b + sp.sqrt(D)) / (2*a))]
        push("quadratic_formula", f"{note} Substitute into x = (−b ± √D) / 2a.",
             f"{x} = (−({fmt(b)}) ± √({fmt(D)})) / (2·{fmt(a)})", before=f"D = {fmt(D)}",
             ok=sp.expand(D - (b**2 - 4*a*c)) == 0 and same_set(expected, sp.FiniteSet(*f_roots)),
             substeps=[sub("Quadratic formula: x = (−b ± √D) / (2a).", r"x = \frac{-b \pm \sqrt{D}}{2a}"),
                       sub(f"Substitute a = {fmt(a)}, b = {fmt(b)} and D = {fmt(D)}.")],
             walk=walks.quad_formula_walk(a, b, c, D))
        roots = [sp.simplify((-b - sp.sqrt(D)) / (2*a)), sp.simplify((-b + sp.sqrt(D)) / (2*a))]
        roots = sorted(roots, key=lambda r: (float(sp.im(r)), float(sp.re(r))))
        new = [_eq(x, rt) for rt in roots]
        ok = solution_set(new, x) == expected
        sol.steps.append(make_step("simplify_roots", "Simplify to get both solutions.", cur, new, ok,
                                   substeps=[sub(f"√({fmt(D)}) = {fmt(sp.sqrt(D))}; then take − and + to get the two roots.")],
                                   walk=walks.quad_roots_walk(a, b, D, roots)))
        cur = new
        sol.answer = "   or   ".join(f"{x} = {fmt(rt)}" for rt in roots)
        sol.answer_latex = fmt_latex(new)

    if len(roots) == 2 and roots[0] == roots[1]:
        roots = roots[:1]
    sol.steps.append(_check_step(eq, roots, x, expected))
    sol.verified = all(s.verified for s in sol.steps)
    return sol
