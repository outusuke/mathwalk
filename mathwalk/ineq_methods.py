"""Quadratic inequalities solved two more ways: by the parabola's graph and by completing the square."""
from __future__ import annotations

import sympy as sp

from . import verify as V
from .inequality import _FLIP, _LATEX, _OPS, _finish, _rel, R, set_ineq_text
from .models import Solution, Step, fmt, fmt_latex, sub
from .quadratic import _abc_substeps, _disc_substeps
from .walks import ineq_answer_frame, ineq_shift_walk, ineq_square_walk, standard_walk
from .walkthrough import balance_walk, board_frame, result as green, tex_frame

METHODS = (("sign_table", "Using a sign table"), ("parabola", "Using the parabola graph"),
           ("square", "By completing the square"))


def _mk(rule, why, before, after, ok, subs=None, walk=None):
    both = lambda o: o if isinstance(o, tuple) else (fmt(o), fmt_latex(o))
    (bt, bl), (at, al) = both(before), both(after)
    return Step(rule, why, bt, at, bl, al, bool(ok), subs or [], walk=walk or [])


def _ineq(s, x):
    return set_ineq_text(s, x), set_ineq_text(s, x, latex=True)


def _opening(a):
    return "upward (a U shape)" if a > 0 else "downward (an upside-down U)"


def _move_step(sol, l, op, r, x, f, truth):
    cur, std = _rel(l, op, r), _rel(f, op, 0)
    if fmt(cur) != fmt(std):
        sol.steps.append(_mk("move_to_one_side", "Move everything to the left so the other side is 0.", cur, std,
                             V.same_set(sp.solveset(_OPS[op](f, 0), x, R), truth),
                             [sub(f"Subtract ({fmt(r)}) from both sides and combine like terms.")],
                             walk=standard_walk(l, r, f, _LATEX[op])))
    return std


def _parabola(l, op, r, x, truth, problem, f, a, b, c):
    sol = Solution(problem=problem, type="polynomial_inequality")
    cur = _move_step(sol, l, op, r, x, f, truth)
    D = sp.expand(b**2 - 4*a*c)
    rts = sorted([sp.simplify((-b - sp.sqrt(D)) / (2*a)), sp.simplify((-b + sp.sqrt(D)) / (2*a))], key=lambda v: float(sp.N(v))) if D >= 0 else []
    rts = rts[:1] if len(rts) == 2 and rts[0] == rts[1] else rts
    zeros = [sp.Eq(x, v, evaluate=False) for v in rts]
    sol.steps.append(_mk("parabola_zeros", f"The graph of y = {fmt(f)} crosses the x-axis where y = 0, so solve {fmt(f)} = 0.",
                         cur, fmt(zeros) if zeros else "no real zeros (D < 0)",
                         V.same_set(sp.FiniteSet(*rts), sp.solveset(f, x, R)),
                         [_abc_substeps(a, b, c)] + _disc_substeps(a, b, c, D)
                         + [sub("Quadratic formula: x = (−b ± √D) / (2a).", r"x = \frac{-b \pm \sqrt{D}}{2a}")]))
    h = -b / (2*a)
    sol.steps.append(_mk("parabola_direction", f"The coefficient of x² is a = {fmt(a)}, so the parabola opens {_opening(a)}.",
                         (f"y = {fmt(f)}", f"y = {fmt_latex(f)}"), ("opens upward" if a > 0 else "opens downward", r"\text{opens upward}" if a > 0 else r"\text{opens downward}"),
                         sp.simplify(f.subs(x, h + 1) - f.subs(x, h)) == a and (a > 0) == (sp.simplify(f.subs(x, h + 1) - f.subs(x, h)) > 0),
                         [sub("If a > 0 the graph is a U shape: it is lowest at its vertex and rises on both sides."),
                          sub("If a < 0 the graph is an upside-down U: it is highest at its vertex and falls on both sides.")]))
    closed, up, below = op in ("<=", ">="), a > 0, op in ("<", "<=")
    inside = below == up
    if D > 0:
        r1, r2 = rts
        result = (sp.Interval(r1, r2, not closed, not closed) if inside else
                  sp.Union(sp.Interval(-sp.oo, r1, True, not closed), sp.Interval(r2, sp.oo, not closed, True)))
        where = (f"between the zeros, x = {fmt(r1)} and x = {fmt(r2)}" if inside else
                 f"outside the zeros, to the left of x = {fmt(r1)} and to the right of x = {fmt(r2)}")
    elif D == 0:
        r1 = rts[0]
        result = ((sp.FiniteSet(r1) if closed else sp.S.EmptySet) if inside else
                  (R if closed else sp.Union(sp.Interval.open(-sp.oo, r1), sp.Interval.open(r1, sp.oo))))
        where = f"only at the vertex x = {fmt(r1)}, where the graph touches the axis" if inside else "everywhere except possibly at the vertex"
    else:
        result = R if below != up else sp.S.EmptySet
        where = "everywhere" if below != up else "nowhere"
    side = "below" if below else "above"
    note = (f"We want the expression {'<' if op == '<' else '≤' if op == '<=' else '>' if op == '>' else '≥'} 0, "
            f"so we look for where the graph is {side} the x-axis{' or on it' if closed else ''}: {where}.")
    sol.steps.append(_mk("parabola_read", note, ", ".join(fmt(z) for z in zeros) or "no real zeros", _ineq(result, x),
                         V.same_set(result, truth),
                         [sub("Above the x-axis the expression is positive, below it is negative, and on the axis it is 0."),
                          sub(("Round brackets: the zeros themselves are not included." if not closed else "The inequality has '=', so the zeros are included."))],
                         walk=[tex_frame(f"y = {fmt_latex(f)}", f"The graph is a parabola opening {_opening(a)}."),
                               ineq_answer_frame(result, note), tex_frame(_ineq(result, x)[1], f"In inequality form: {_ineq(result, x)[0]}.")]))
    return _finish(sol, result, x)


def _square(l, op, r, x, truth, problem, f, a, b, c):
    sol = Solution(problem=problem, type="polynomial_inequality")
    cur = _move_step(sol, l, op, r, x, f, truth)
    p, q = sp.simplify(b / a), sp.simplify(c / a)
    op2 = _FLIP[op] if a < 0 else op
    same = lambda rel: V.same_set(sp.solveset(rel, x, R), truth)
    if a != 1:
        new = _rel(x**2 + p*x + q, op2, 0)
        why = f"Divide both sides by {fmt(a)} so that x² has coefficient 1."
        subs = [sub(f"Divide every term by {fmt(a)}.")]
        if a < 0:
            why += " Dividing by a negative number flips the inequality sign."
            subs.append(sub(f"{fmt(a)} is negative, so '{op}' becomes '{op2}'.", rf"{_LATEX[op]} \;\to\; {_LATEX[op2]}"))
        sol.steps.append(_mk("divide_both_sides", why, cur, new, same(_OPS[op2](x**2 + p*x + q, 0)), subs,
                             walk=balance_walk(fmt_latex(cur), sp.latex(cur.lhs), sp.latex(cur.rhs), "/", sp.latex(a), fmt_latex(new.lhs),
                                               "0", why, "Every term is divided by the number.", rel=_LATEX[op],
                                               rel_after=_LATEX[op2] if a < 0 else None, green="l")))
        cur = new
    half = sp.simplify(p / 2)
    m = sp.simplify(half**2 - q)
    base = x + half
    if p != 0:
        new = _rel(base**2 - m, op2, 0)
        sol.steps.append(_mk("complete_square", f"Complete the square: add and subtract (p/2)² = ({fmt(half)})² = {fmt(half**2)}.", cur, new,
                             sp.expand(base**2 - m - (x**2 + p*x + q)) == 0 and same(_OPS[op2](base**2 - m, 0)),
                             [sub("Half of the x coefficient, squared, completes the square."),
                              sub(f"{fmt(x**2 + p*x + q)} = ({fmt(base)})² − {fmt(m)}.")],
                             walk=ineq_square_walk(cur, x, p, q, new, _LATEX[op2], half)))
        cur = new
    sq = sp.Pow(base, 2, evaluate=False)
    new = _rel(sq, op2, m)
    if fmt(new) != fmt(cur):
        sol.steps.append(_mk("move_constant", (f"Move the constant to the right side: add {fmt(m)} to both sides." if m > 0 else
                              f"Move the constant to the right side: subtract {fmt(-m)} from both sides."), cur, new,
                             same(_OPS[op2](base**2, m)), [sub("Now a square is compared with a number.")],
                             walk=balance_walk(fmt_latex(cur), sp.latex(cur.lhs), "0", "+" if m > 0 else "-", sp.latex(abs(m)), sp.latex(sq),
                                               sp.latex(m), f"Move the constant to the right side.", "The constant cancels on the left and moves to the right.",
                                               rel=_LATEX[op2], green="r")))
        cur = new
    closed, greater = op2 in ("<=", ">="), op2 in (">", ">=")
    if m > 0:
        s = sp.sqrt(m)
        new = _rel(sp.Abs(base), op2, s)
        sol.steps.append(_mk("square_root", "Take the square root of both sides. The square root of a square is an absolute value.", cur, new,
                             same(_OPS[op2](sp.Abs(base), s)),
                             [sub(f"√({fmt(m)}) = {fmt(s)}", rf"\sqrt{{{sp.latex(m)}}} = {sp.latex(s)}"),
                              sub("√(A²) = |A|, so the left side becomes |" + fmt(base) + "|.")]))
        lo_op, hi_op = ("<=" if closed else "<"), (">=" if closed else ">")
        if greater:
            pieces = sp.Union(sp.solveset(_OPS[lo_op](base, -s), x, R), sp.solveset(_OPS[hi_op](base, s), x, R))
            split = (f"{fmt(base)} {lo_op} {fmt(-s)}   or   {fmt(base)} {hi_op} {fmt(s)}",
                     rf"{sp.latex(base)} {_LATEX[lo_op]} {sp.latex(-s)} \quad\text{{or}}\quad {sp.latex(base)} {_LATEX[hi_op]} {sp.latex(s)}")
            why = "|A| is bigger than a number when A is below its negative or above the number: split into two inequalities."
        else:
            pieces = sp.Intersection(sp.solveset(_OPS[">=" if closed else ">"](base, -s), x, R), sp.solveset(_OPS[op2](base, s), x, R))
            split = (f"{fmt(-s)} {op2} {fmt(base)} {op2} {fmt(s)}", rf"{sp.latex(-s)} {_LATEX[op2]} {sp.latex(base)} {_LATEX[op2]} {sp.latex(s)}")
            why = "|A| is smaller than a number when A lies between its negative and the number: write one double inequality."
        sol.steps.append(_mk("split_absolute", why, new, split, V.same_set(pieces, truth),
                             [sub("|A| measures the distance of A from 0, so a condition on |A| is a condition on how far A is from 0.")],
                             walk=[board_frame(fmt_latex(new), why), board_frame(green(split[1]), "Split it.")]))
        result = pieces
        if half != 0:
            sol.steps.append(_mk("solve_for_x", f"Subtract {fmt(half)} from every part to get x." if half > 0 else f"Add {fmt(-half)} to every part to get x.",
                                 split, _ineq(result, x), V.same_set(result, truth),
                                 walk=ineq_shift_walk(split[1], base, half, s, _LATEX[lo_op] if greater else _LATEX[op2],
                                                      _LATEX[hi_op] if greater else _LATEX[op2], greater, _ineq(result, x)[1])))
    else:
        if m < 0:
            result = R if greater else sp.S.EmptySet
            why = (f"A square is never negative, so it is always bigger than {fmt(m)}: the inequality is always true." if greater else
                   f"A square is never negative, so it can never be smaller than {fmt(m)}: the inequality is never true.")
        else:
            h0 = -half
            result = (R if closed else R - sp.FiniteSet(h0)) if greater else (sp.FiniteSet(h0) if closed else sp.S.EmptySet)
            why = {(">", False): f"A square is 0 only when {fmt(base)} = 0, and positive otherwise: every x except {fmt(h0)}.",
                   (">", True): "A square is never negative: always true.",
                   ("<", False): "A square is never less than 0: never true.",
                   ("<", True): f"A square is at most 0 only when it equals 0, so only x = {fmt(h0)}."}[(">" if greater else "<", closed)]
        sol.steps.append(_mk("square_sign", why, cur, _ineq(result, x), V.same_set(result, truth),
                             [sub("A number squared is 0 or positive, never negative.")]))
    return _finish(sol, result, x)


def quadratic_methods(sol, l, op, r, x, truth, problem):
    f = sp.expand(l - r)
    if f.free_symbols != {x}:
        return
    a, b, c = sp.Poly(f, x).all_coeffs()
    alts = {"parabola": _parabola(l, op, r, x, truth, problem, f, a, b, c),
            "square": _square(l, op, r, x, truth, problem, f, a, b, c)}
    if not all(s.verified for s in alts.values()):
        return
    for key, title in METHODS:
        alt = (sol if key == "sign_table" else alts[key]).finalize()
        sol.methods.append({"key": key, "title": title, "default": key == "sign_table", "steps": alt.steps,
                            "answer": alt.answer, "answer_latex": alt.answer_latex, "check": alt.check})
