"""Linear equations: a1*x + b1 = a2*x + b2."""
from __future__ import annotations

import math

import sympy as sp
from .errors import SOFT_ERRORS

from .balance import balance
from .models import Solution, make_step, fmt, fmt_latex, sub
from .walkthrough import balance_walk, check_board, long_division, strike
from .verify import is_zero, same_set, solution_set


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


def _mark(expr, pick, cls="hl-old") -> str:
    """LaTeX of a sum with the terms chosen by `pick` wrapped in \\htmlClass{cls}{...}."""
    terms = expr.as_ordered_terms() if expr.is_Add else [expr]
    out = ""
    for i, t in enumerate(terms):
        neg = t.could_extract_minus_sign()
        body = sp.latex(-t if neg else t)
        s = ("-" if neg else "") + body if i == 0 else (" - " if neg else " + ") + body
        out += rf"\htmlClass{{{cls}}}{{{s}}}" if pick(t) else s
    return out


def _shift_walk(cur, new, v, side, explain):
    """Balance method for 'subtract/add v on both sides': show the term, write it under both sides, simplify."""
    neg = v.could_extract_minus_sign()
    pick_l = (lambda t: t == v) if side == "l" else (lambda t: False)
    pick_r = (lambda t: t == v) if side == "r" else (lambda t: False)
    return balance_walk(f"{_mark(cur.lhs, pick_l)} = {_mark(cur.rhs, pick_r)}", sp.latex(cur.lhs), sp.latex(cur.rhs),
                        "+" if neg else "-", sp.latex(-v if neg else v), fmt_latex(new.lhs), fmt_latex(new.rhs), explain,
                        "Simplify: the terms on one side cancel, and we combine the other side.",
                        green="r" if side == "l" else "l")


def divide_walk(cur, new, a, explain, rel="=", rel_after=None):
    """Balance method for 'divide both sides by a'; also used for inequalities (rel_after is the flipped sign)."""
    k = sp.latex(a)
    struck = calc = None
    margin = ""
    if cur.lhs == a * new.lhs and a.is_Integer and abs(a) != 1:
        struck = (rf"\dfrac{{{strike(k)}\,{sp.latex(new.lhs)}}}{{{strike(k)}}} {rel_after or rel} "
                  rf"\dfrac{{{sp.latex(cur.rhs)}}}{{{k}}}")
    if a.is_Integer and a > 1 and cur.rhs.is_Integer and cur.rhs > 0 and cur.rhs % a == 0:
        calc = long_division(int(cur.rhs), int(a))["frames"][-1:]
    if a.is_Integer and cur.rhs.is_Integer and abs(a) > 1 and cur.rhs % a == 0:
        margin = f"{fmt(cur.rhs)} ÷ {fmt(a)} = {fmt(new.rhs)}"
    return balance_walk(fmt_latex(cur), fmt_latex(cur.lhs), fmt_latex(cur.rhs), "/", k, fmt_latex(new.lhs), fmt_latex(new.rhs),
                        explain, (f"On the left the {fmt(a)} cancels, leaving {fmt(new.lhs)}" if struck else f"On the left {fmt(cur.lhs)} ÷ {fmt(a)} leaves {fmt(new.lhs)}")
                        + f"; on the right {fmt(cur.rhs)} ÷ {fmt(a)} = {fmt(new.rhs)}.",
                        rel, rel_after, struck=struck, calc=calc, margin=margin)


def isolate_walk(cur, x, explain):
    """Board for a*x + b = c: move b across, then divide by a. Empty when cur has another shape."""
    try:
        p = sp.Poly(cur.lhs, x)
    except sp.PolynomialError:
        return []
    if p.degree() != 1 or cur.rhs.has(x) or not all(c.is_number for c in p.all_coeffs()):
        return []
    a, b = p.all_coeffs()
    frames, now = [], cur
    if b != 0:
        now = _eq(a * x, cur.rhs - b)
        frames = _shift_walk(cur, now, b, "l", explain)
    if a != 1:
        w = divide_walk(now, _eq(x, now.rhs / a), a, f"Divide both sides by {fmt(a)}." if frames else explain)
        frames += w[1:] if frames else w
    return frames


def solve_for_walk(cur, v, expr, explain):
    """Board for a*v + (one other term) = c: move the other term across, then divide by a."""
    a = cur.lhs.coeff(v)
    rest = sp.expand(cur.lhs - a * v)
    if a == 0 or rest == 0 or rest.is_Add:
        return []
    now = _eq(a * v, sp.expand(cur.rhs - rest))
    frames = _shift_walk(cur, now, rest, "l", explain)
    if a != 1:
        frames += divide_walk(now, _eq(v, expr), a, f"Divide both sides by {fmt(a)}.")[1:]
    return frames


def _check_walk(eq, x, v, ph, lv, rv):
    """Substitute, evaluate each side with the arithmetic engine, compare."""
    from .arithmetic import solve_arithmetic
    from .parser import parse
    ls, rs = fmt(eq.lhs.subs(x, ph)), fmt(eq.rhs.subs(x, ph))
    chains = []
    for s, val in ((ls, lv), (rs, rv)):
        chain = [sp.latex(parse(s, evaluate=False), order="none")]
        try:
            chain += [st.after_latex for st in solve_arithmetic(s).steps]
        except SOFT_ERRORS:
            chain.append(sp.latex(val))
        chains.append(chain)
    n = max(map(len, chains))
    lines = [tuple(c[min(i, len(c) - 1)] for c in chains) for i in range(n)]
    if lines[-1] != (sp.latex(lv), sp.latex(rv)):
        lines.append((sp.latex(lv), sp.latex(rv)))
    ok = is_zero(lv - rv)
    return check_board(lines, ok, f"Replace x with {fmt(v)} in the original equation.",
                       "Both sides are equal, so the answer is correct." if ok else "The sides differ, so this is not a solution.")


def solve_linear(eq: sp.Equality, x: sp.Symbol, problem: str) -> Solution:
    expected = solution_set(eq, x)
    sol = Solution(problem=problem, type="linear_equation")
    cur = eq

    def both(op, v):   # "(2x + 3) - 3 = (11) - 3"
        w = lambda e: f"({fmt(e)})" if e.is_Add else fmt(e)
        return [sub(f"Do the same to both sides:  {w(cur.lhs)} {op} {fmt(v)} = {w(cur.rhs)} {op} {fmt(v)}")]

    def push(rule, explain, new, substeps=None, walk=None, balanced=True):
        nonlocal cur
        ok = same_set(solution_set(new, x), expected) and balanced
        sol.steps.append(make_step(rule, explain, cur, new, ok, substeps=substeps, walk=walk))
        cur = new

    l, r = sp.expand(eq.lhs), sp.expand(eq.rhs)
    if (l, r) != (eq.lhs, eq.rhs):
        push("simplify_sides", "Expand brackets and combine like terms on each side.", _eq(l, r))

    pl, pr = sp.Poly(l, x), sp.Poly(r, x)
    hl = sum((t for t in l.as_ordered_terms() if sp.degree(t, x) > 1), sp.S.Zero)
    hr = sum((t for t in r.as_ordered_terms() if sp.degree(t, x) > 1), sp.S.Zero)
    if hl == hr != 0:       # e.g. x^2 on both sides: it cancels, which is why this is still linear
        new_l, new_r = sp.expand(l - hl), sp.expand(r - hr)
        said, bal = balance(cur, _eq(new_l, new_r), "-", hl)
        ex = f"{said}; the same power of x is on both sides, so it cancels."
        push("cancel_higher_terms", ex, _eq(new_l, new_r), balanced=bal, substeps=both("-", hl),
             walk=balance_walk(fmt_latex(cur), fmt_latex(cur.lhs), fmt_latex(cur.rhs), "-", sp.latex(hl), fmt_latex(new_l), fmt_latex(new_r),
                               ex, "Simplify: the terms cancel.", green="lr"))
        l, r = new_l, new_r
        pl, pr = sp.Poly(l, x), sp.Poly(r, x)
    dens = [c.q for c in (*pl.all_coeffs(), *pr.all_coeffs()) if c.is_Rational]
    lcd = sp.Integer(math.lcm(*map(int, dens)))
    if lcd > 1:
        new_l, new_r = sp.expand(l * lcd), sp.expand(r * lcd)
        said, bal = balance(cur, _eq(new_l, new_r), "*", lcd)
        ex = f"{said}, the least common denominator, to clear the fractions."
        push("clear_fractions", ex, _eq(new_l, new_r), balanced=bal,
             walk=balance_walk(fmt_latex(cur), fmt_latex(cur.lhs), fmt_latex(cur.rhs), "*", sp.latex(lcd), fmt_latex(new_l), fmt_latex(new_r),
                               ex, "Multiply every term and cancel the denominators.", green="lr"),
             substeps=[sub(f"The denominators are {', '.join(str(d) for d in sorted(set(dens)) if d > 1)}; their LCD is {lcd}."),
                                 sub(f"Multiply every term on both sides by {lcd}.")])
        l, r = new_l, new_r
        pl, pr = sp.Poly(l, x), sp.Poly(r, x)
    a1, b1 = pl.coeff_monomial(x), pl.coeff_monomial(1)
    a2, b2 = pr.coeff_monomial(x), pr.coeff_monomial(1)
    a = a1 - a2

    if a2 != 0:
        new_l = a * x + b1 if a != 0 else b1
        new_eq = _eq(new_l, b2)
        said, bal = balance(cur, new_eq, "-", a2 * x)
        ex = f"{said} so the x terms are on one side."
        push("subtract_variable_term", ex, new_eq, both("-", a2 * x), balanced=bal,
             walk=_shift_walk(cur, new_eq, a2 * x, "r", ex))

    if a == 0:  # x cancelled -> identity or contradiction
        if b1 == b2:
            push("identity", "Both sides are always equal, so every value of x works.", _eq(b1, b2))
            sol.answer = "All real numbers (infinitely many solutions)"
        else:
            push("contradiction", "The two sides can never be equal, so there is no solution.", _eq(b1, b2))
            sol.answer = "No solution"
        sol.answer_latex = sol.answer
    else:
        if b1 != 0:
            new_eq = _eq(a * x, b2 - b1)
            said, bal = balance(cur, new_eq, "-" if b1 > 0 else "+", abs(b1))
            ex = f"{said} to isolate the x term."
            push("subtract_constant", ex, new_eq, both("-" if b1 > 0 else "+", abs(b1)), balanced=bal,
                 walk=_shift_walk(cur, new_eq, sp.Integer(b1), "l", ex))
        if a != 1:
            new_eq = _eq(x, (b2 - b1) / a)
            said, bal = balance(cur, new_eq, "/", a)
            push("divide_both_sides", f"{said}.", new_eq,
                 [sub(f"Do the same to both sides:  ({fmt(cur.lhs)}) / {fmt(a)} = ({fmt(cur.rhs)}) / {fmt(a)}")],
                 walk=divide_walk(cur, new_eq, a, f"{said}."), balanced=bal)
        sol.answer, sol.answer_latex = fmt(cur), fmt_latex(cur)
        v = cur.rhs                      # check by substituting back into the ORIGINAL equation
        ph = sp.Symbol(f"({fmt(v)})")
        lv, rv = eq.lhs.subs(x, v), eq.rhs.subs(x, v)
        sol.steps.append(make_step(
            "check", "Check the answer: substitute it back into the original equation.",
            f"{fmt(eq.lhs.subs(x, ph))} = {fmt(eq.rhs.subs(x, ph))}",
            f"{fmt(lv)} = {fmt(rv)}  {'✓' if is_zero(lv - rv) else '✗'}", is_zero(lv - rv),
            walk=_check_walk(eq, x, v, ph, lv, rv)))

    sol.verified = all(s.verified for s in sol.steps)
    return sol
