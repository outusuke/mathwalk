"""Quadratic equations: factoring when possible, else the quadratic formula.
The other methods (quadratic formula, PQ formula, completing the square) are offered as alternatives.

Each step carries "Show how" sub-steps: identify a, b, c, the discriminant, the
search for two numbers (multiply to c / ac, add to b), and a check of every root.
"""
from __future__ import annotations

import sympy as sp

from .linear import isolate_walk
from .models import Solution, Step, make_step, fmt, fmt_latex, sub
from .verify import solution_set, same_set
from . import walks
from .walkthrough import balance_walk, board_frame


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


def _find_pair(prod, total):
    """Substeps for 'find two numbers that multiply to prod and add to total'."""
    lines, found = [], None
    for p, q in walks.factor_pairs(prod):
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
            out.append(sub(f"The numbers are {p} and {q}, so {fmt(x)}² + ({b}){fmt(x)} + ({c}) = ({fmt(x)} + ({p}))({fmt(x)} + ({q})).",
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


METHODS = (("factoring", "By factoring"), ("formula", "Using quadratic formula"),
           ("pq", "Using PQ formula"), ("square", "By completing the square"))


class _Run:
    def __init__(self, eq, x, problem):
        self.eq, self.x, self.cur, self.cur_tex, self.cur_txt = eq, x, eq, None, None
        self.expected = solution_set(eq, x)
        self.sol = Solution(problem=problem, type="quadratic_equation")

    def push(self, rule, explain, new, before=None, substeps=None, walk=None, ok=None, show=None):
        # show=(text, latex) is displayed instead of `new`, which then only feeds the check
        if ok is None:       # text steps have no equation to compare, so they pass ok=
            ok = same_set(solution_set(new, self.x), self.expected) if not isinstance(new, str) else False
        b = self.cur if before is None else before
        if show is None and self.cur_tex is None:
            step = make_step(rule, explain, b, new, ok, substeps=substeps, walk=walk)
        else:
            b_tex = self.cur_tex if before is None and self.cur_tex else fmt_latex(b)
            a_txt, a_tex = show or (fmt(new), fmt_latex(new))
            b_txt = self.cur_txt if before is None and self.cur_txt else fmt(b)
            step = Step(rule, explain, b_txt, a_txt, b_tex, a_tex, ok, substeps or [], walk=walk or [])
        self.sol.steps.append(step)
        self.cur, self.cur_tex, self.cur_txt = new, (show[1] if show else None), (show[0] if show else None)

    def answer(self, roots):
        x = self.x
        self.sol.answer = "   or   ".join(f"{x} = {fmt(rt)}" for rt in roots)
        self.sol.answer_latex = fmt_latex([_eq(x, rt) for rt in roots])

    def finish(self, roots):
        if len(roots) == 2 and roots[0] == roots[1]:
            roots = roots[:1]
        self.sol.steps.append(_check_step(self.eq, roots, self.x, self.expected))
        self.sol.verified = all(s.verified for s in self.sol.steps)
        return self.sol


def _sorted_roots(roots):
    roots = sorted(roots, key=lambda r: (float(sp.im(r)), float(sp.re(r))))
    return roots[:1] if len(roots) == 2 and roots[0] == roots[1] else roots


def _by_factoring(run, a, b, c, D, std, factors):
    x = run.x
    factored = sp.factor(std)
    run.push("factor", "Factor the quadratic.", _eq(factored, sp.S.Zero),
             substeps=_factor_substeps(a, b, c, x, D), walk=walks.quad_factor_walk(a, b, c, x, std, factored))
    pairs = sorted(((sp.solve(f, x)[0], f) for f, _m in factors), key=lambda t: float(sp.re(t[0])))
    run.push("zero_product", "If a product is 0, at least one factor must be 0. Set each factor equal to 0.",
             [_eq(f, sp.S.Zero) for _r, f in pairs],
             substeps=[sub("Zero-product rule: if A·B = 0 then A = 0 or B = 0.")],
             walk=walks.zero_product_walk(_eq(factored, sp.S.Zero), [_eq(f, sp.S.Zero) for _r, f in pairs]))
    roots = [rt for rt, _f in pairs]
    solve_walk = []
    for rt, f in pairs:
        line = _eq(f, sp.S.Zero)
        solve_walk += isolate_walk(line, x, f"Solve {fmt(f)} = 0.") or [board_frame(fmt_latex(line), f"Solve {fmt(f)} = 0.")]
    run.push("solve_factors", "Solve each simple equation.", [_eq(x, rt) for rt in roots],
             substeps=[sub(f"{fmt(f)} = 0  →  x = {fmt(rt)}") for rt, f in pairs], walk=solve_walk)
    run.answer(roots)
    return roots


def _formula_note(D):
    if D < 0:
        return "D is negative, so there are no real solutions; the solutions are complex."
    if D == 0:
        return "D is zero, so there is one repeated solution."
    if sp.sqrt(D).is_rational:
        return "D is a perfect square, so the roots are rational."
    return "D is positive but not a perfect square, so the roots are irrational."


def _by_formula(run, a, b, c, D, std):
    x = run.x
    run.push("discriminant", "Compute the discriminant D = b² − 4ac.",
             f"D = ({fmt(b)})² − 4·({fmt(a)})·({fmt(c)}) = {fmt(D)}",
             before=f"a = {fmt(a)},  b = {fmt(b)},  c = {fmt(c)}",
             ok=sp.expand(a * x**2 + b * x + c - std) == 0 and sp.expand(D - (b**2 - 4*a*c)) == 0,
             substeps=[_abc_substeps(a, b, c)] + _disc_substeps(a, b, c, D), walk=walks.quad_disc_walk(a, b, c, D))
    f_roots = [sp.simplify((-b - sp.sqrt(D)) / (2*a)), sp.simplify((-b + sp.sqrt(D)) / (2*a))]
    run.push("quadratic_formula", f"{_formula_note(D)} Substitute into x = (−b ± √D) / 2a.",
             f"{x} = (−({fmt(b)}) ± √({fmt(D)})) / (2·{fmt(a)})", before=f"D = {fmt(D)}",
             ok=sp.expand(D - (b**2 - 4*a*c)) == 0 and same_set(run.expected, sp.FiniteSet(*f_roots)),
             substeps=[sub("Quadratic formula: x = (−b ± √D) / (2a).", r"x = \frac{-b \pm \sqrt{D}}{2a}"),
                       sub(f"Substitute a = {fmt(a)}, b = {fmt(b)} and D = {fmt(D)}.")],
             walk=walks.quad_formula_walk(a, b, c, D))
    roots = _sorted_roots(f_roots)
    new = [_eq(x, rt) for rt in roots]
    run.sol.steps.append(make_step("simplify_roots", "Simplify to get both solutions.", run.cur, new,
                                   same_set(solution_set(new, x), run.expected),
                                   substeps=[sub(f"√({fmt(D)}) = {fmt(sp.sqrt(D))}; then take − and + to get the two roots.")],
                                   walk=walks.quad_roots_walk(a, b, D, roots)))
    run.cur = new
    run.answer(roots)
    return roots


def _monic(run, a, b, c, std):
    x = run.x
    p, q = sp.simplify(b / a), sp.simplify(c / a)
    if a != 1:
        cur, new = run.cur, _eq(x**2 + p*x + q, sp.S.Zero)
        walk = balance_walk(fmt_latex(cur), sp.latex(cur.lhs), sp.latex(cur.rhs), "/", sp.latex(a), fmt_latex(new.lhs), fmt_latex(new.rhs),
                            f"Divide both sides by {fmt(a)} so that x² has coefficient 1.",
                            "Every term of the left side is divided by the number; the right side stays 0.", green="l")
        run.push("divide_both_sides", f"Divide both sides by {fmt(a)} so that x² has coefficient 1.",
                 new, walk=walk,
                 substeps=[sub(f"p = b/a = {fmt(b)}/{fmt(a)} = {fmt(p)},  q = c/a = {fmt(c)}/{fmt(a)} = {fmt(q)}.")],
                 ok=sp.expand(a * (x**2 + p*x + q) - std) == 0)
    return p, q


def _by_pq(run, a, b, c, std):
    par = lambda v: rf"\left({sp.latex(v)}\right)" if v < 0 else sp.latex(v)
    x = run.x
    p, q = _monic(run, a, b, c, std)
    half = sp.simplify(p / 2)
    rad = sp.simplify(half**2 - q)
    f_roots = [sp.simplify(-half - sp.sqrt(rad)), sp.simplify(-half + sp.sqrt(rad))]
    w = lambda v: f"({fmt(v)})" if (v < 0 or not v.is_Integer) else fmt(v)
    pe = f"{w(p)}/2"
    run.push("pq_formula", f"For x² + px + q = 0 with p = {fmt(p)} and q = {fmt(q)}, use x = −p/2 ± √((p/2)² − q).",
             f"{x} = −{pe} ± √(({pe})² − {w(q)})",
             ok=sp.expand(a * (x**2 + p*x + q) - std) == 0 and same_set(run.expected, sp.FiniteSet(*f_roots)),
             show=(f"{x} = −{pe} ± √(({pe})² − {w(q)})",
                   rf"x = -\frac{{{par(p)}}}{{2}} \pm \sqrt{{\left(\frac{{{par(p)}}}{{2}}\right)^{{2}} - {par(q)}}}"),
             substeps=[sub("PQ formula: x = −p/2 ± √((p/2)² − q).", r"x = -\frac{p}{2} \pm \sqrt{\left(\frac{p}{2}\right)^2 - q}"),
                       sub(f"Read off p = {fmt(p)} and q = {fmt(q)} from the coefficients of x and the constant.")],
             walk=walks.pq_formula_walk(p, q))
    note = ("The number under the root is negative, so there are no real solutions; the solutions are complex." if rad < 0 else
            "The number under the root is 0, so there is one repeated solution." if rad == 0 else
            "The number under the root is positive, so there are two real solutions.")
    run.push("pq_radicand", f"Work out the number under the root, (p/2)² − q. {note}",
             f"{x} = −{w(half)} ± √({fmt(rad)})",
             ok=sp.simplify(rad - ((p / 2)**2 - q)) == 0 and same_set(run.expected, sp.FiniteSet(*f_roots)),
             show=(f"{x} = −{w(half)} ± √({fmt(rad)})", rf"x = -{par(half)} \pm \sqrt{{{sp.latex(rad)}}}"),
             substeps=[sub(f"p/2 = {fmt(half)}"),
                       sub(f"(p/2)² − q = ({fmt(half)})² − ({fmt(q)}) = {fmt(rad)}")],
             walk=walks.pq_radicand_walk(p, q, half, rad))
    roots = _sorted_roots(f_roots)
    new = [_eq(x, rt) for rt in roots]
    run.push("simplify_roots", "Simplify to get both solutions.", new,
             substeps=[sub(f"√({fmt(rad)}) = {fmt(sp.sqrt(rad))}; then take − and + to get the two roots.")],
             walk=walks.pq_roots_walk(half, rad, roots))
    run.answer(roots)
    return roots


def _by_square(run, a, b, c, std):
    x = run.x
    p, q = _monic(run, a, b, c, std)
    half = sp.simplify(p / 2)
    rhs = sp.simplify(half**2 - q)
    base = x + half
    if q != 0:
        why = (f"Move the constant term to the right side: add {fmt(-q)} to both sides." if q < 0 else
               f"Move the constant term to the right side: subtract {fmt(q)} from both sides.")
        cur = run.cur
        run.push("move_constant", why, _eq(x**2 + p*x, -q),
                 walk=balance_walk(sp.latex(cur), sp.latex(cur.lhs), sp.latex(cur.rhs), "+" if q < 0 else "-", sp.latex(abs(q)),
                                   sp.latex(x**2 + p*x), sp.latex(-q), why, "The constant cancels on the left and moves to the right.",
                                   green="r"))
    if p != 0:
        lhs = x**2 + p*x + half**2
        rhs_txt = fmt(half**2) if q == 0 else f"{fmt(-q)} + {fmt(half**2)}"
        rhs_tex = sp.latex(half**2) if q == 0 else f"{sp.latex(-q)} + {sp.latex(half**2)}"
        why = f"Add (p/2)² = ({fmt(half)})² = {fmt(half**2)} to both sides to complete the square."
        cur = run.cur
        run.push("complete_square", why,
                 _eq(lhs, -q + half**2),
                 walk=balance_walk(sp.latex(cur), sp.latex(cur.lhs), sp.latex(cur.rhs), "+", sp.latex(half**2),
                                   sp.latex(lhs), rhs_tex, why, "The same number is now on both sides.", green="lr"),
                 show=(f"{fmt(lhs)} = {rhs_txt}", f"{sp.latex(lhs)} = {rhs_tex}"),
                 substeps=[sub("Half of the x coefficient, squared, makes the left side a perfect square."),
                           sub(f"p/2 = {fmt(half)}, so (p/2)² = {fmt(half**2)}.")])
        run.push("perfect_square", f"The left side is now ({fmt(base)})², and the right side simplifies.",
                 _eq(sp.Pow(base, 2, evaluate=False), rhs),
                 substeps=[sub(f"{fmt(lhs)} = ({fmt(base)})²."),
                           sub(f"{rhs_txt} = {fmt(rhs)}.")],
                 walk=walks.sq_perfect_walk(lhs, rhs_tex, base, rhs))
    s = sp.sqrt(rhs)
    if rhs == 0:
        eqs, note = [_eq(base, sp.S.Zero)], "The right side is 0, so there is only one solution."
    else:
        eqs = [_eq(base, -s), _eq(base, s)]
        note = ("The right side is negative, so there are no real solutions; the solutions are complex."
                if rhs < 0 else "Take the square root of both sides. Remember the ± : there are two solutions.")
    run.push("square_root", note, eqs, substeps=[sub(f"√({fmt(rhs)}) = {fmt(s)}")], walk=walks.sq_root_walk(base, rhs, eqs))
    roots = _sorted_roots([sp.simplify(-half - s), sp.simplify(-half + s)])
    if half != 0:
        walk = []
        for e in eqs:
            walk += isolate_walk(e, x, f"Solve {fmt(e)}.")
        run.push("solve_for_x", f"Subtract {fmt(half)} from both sides to get x." if half > 0 else
                 f"Add {fmt(-half)} to both sides to get x.", [_eq(x, rt) for rt in roots], walk=walk)
    run.answer(roots)
    return roots


def _solve_by(method, eq, x, problem):
    run = _Run(eq, x, problem)
    std = sp.expand(eq.lhs - eq.rhs)
    if not (eq.lhs == std and eq.rhs == 0):
        run.push("standard_form", "Move every term to one side so the equation equals 0.", _eq(std, sp.S.Zero),
                 walk=walks.standard_walk(eq.lhs, eq.rhs, std),
                 substeps=[sub(f"Subtract ({fmt(eq.rhs)}) from both sides and combine like terms.")
                           if eq.rhs != 0 else sub("Expand and combine like terms.")])
    a, b, c = sp.Poly(std, x).all_coeffs()
    D = sp.expand(b**2 - 4*a*c)
    _, factors = sp.factor_list(std, x)
    factorable = all(sp.Poly(f, x).degree() == 1 for f, _m in factors)
    if method is None:
        method = "factoring" if factorable else "formula"
    if method == "factoring":
        roots = _by_factoring(run, a, b, c, D, std, factors)
    elif method == "formula":
        roots = _by_formula(run, a, b, c, D, std)
    elif method == "pq":
        roots = _by_pq(run, a, b, c, std)
    else:
        roots = _by_square(run, a, b, c, std)
    return run.finish(roots), factorable


def solve_quadratic(eq: sp.Equality, x: sp.Symbol, problem: str, methods: bool = False) -> Solution:
    """Factoring when it factors over the rationals, else the formula; methods=True also lists the other ways."""
    sol, factorable = _solve_by(None, eq, x, problem)
    if not methods:
        return sol
    default = "factoring" if factorable else "formula"
    for key, title in METHODS:
        if key == "factoring" and not factorable:
            continue
        alt = (sol if key == default else _solve_by(key, eq, x, problem)[0]).finalize()
        sol.methods.append({"key": key, "title": title, "default": key == default, "steps": alt.steps,
                            "answer": alt.answer, "answer_latex": alt.answer_latex, "check": alt.check})
    return sol
