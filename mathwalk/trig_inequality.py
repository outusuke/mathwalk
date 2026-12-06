"""Inequalities with one sin, cos or tan of a linear argument, e.g. sin(x) > 0 or 2cos(3x - 1) <= 1.
SymPy returns only one turn of the answer for these, so it is built here from the unit circle
and proved with exact arithmetic (verify.trig_ineq_proof)."""
from __future__ import annotations

import sympy as sp
from .errors import SOFT_ERRORS

from . import verify as V
from .inequality import _FLIP, _rel
from .models import Solution, make_step, fmt, fmt_latex, sub
from .transcendental import _split_trig


def _claim(fn, c, op):
    """One turn of the answer for fn(u) op c: "none", "all" or (lo, hi, lo_open, hi_open). None if undecided."""
    P = V.TRIG_PERIOD[fn]
    up, strict = op in (">", ">="), op in ("<", ">")
    if fn is sp.tan:
        s = sp.atan(c)
        if up:
            return s, sp.pi / 2, strict, True
        return sp.pi / 2, s + sp.pi, True, strict
    above, below = V.exact_sign(c - 1), V.exact_sign(c + 1)
    if above is None or below is None:
        return None
    if above > 0 or below < 0:
        return "all" if (below < 0) == up else "none"
    if fn is sp.sin:
        s = sp.asin(c)
        lo, hi = (s, sp.pi - s) if up else (sp.pi - s, s + P)
    else:
        s = sp.acos(c)
        lo, hi = (P - s, P + s) if up else (s, P - s)
    width = V.exact_sign(hi - lo)
    if width is None:
        return None
    if width == 0:                      # |c| = 1: touches c once per turn
        if strict:
            return "none"
        pt = s if V.exact_sign(lo - (s + P)) == 0 else lo
        return pt, pt, False, False
    if not strict and V.exact_sign(hi - lo - P) == 0:
        return "all"
    return lo, hi, strict, strict


def _interval(lo, hi, lo_open, hi_open, shift=0) -> str:
    return (f"{'(' if lo_open else '['}{fmt(sp.expand(lo + shift))}, "
            f"{fmt(sp.expand(hi + shift))}{')' if hi_open else ']'}")


def _proven(sol):
    """The Solution, or None if any step failed its check: an answer without a proof is not returned."""
    sol.verified = all(s.verified for s in sol.steps)
    return sol if sol.verified else None


def solve_trig_inequality(l, op, r, x, problem):
    """A proven Solution for  coef*trig(a*x + b) + rest  op 0  with numbers coef, rest, a, b. None for any
    other shape, or when a check fails."""
    l, r = sp.nsimplify(l, rational=True), sp.nsimplify(r, rational=True)
    try:
        parts = _split_trig(sp.Eq(l, r, evaluate=False), x)
    except SOFT_ERRORS:
        return None
    if parts is None:
        return None
    coef, fn, arg, c, a, b = parts
    csign, asign = V.exact_sign(coef), V.exact_sign(a)
    if (fn not in V.TRIG_PERIOD or any(v.free_symbols or v.is_real is False for v in (coef, c, a, b))
            or csign in (None, 0) or asign in (None, 0)):
        return None
    op2 = op if csign > 0 else _FLIP[op]
    claim = _claim(fn, c, op2)
    arcs = V.trig_arcs(fn, c)
    if claim is None or arcs is None:
        return None

    name = fn.__name__
    P = V.TRIG_PERIOD[fn]
    per_txt = "2π" if P == 2 * sp.pi else "π"
    k = sp.Symbol("k" if x.name == "n" else "n", integer=True)
    sol = Solution(problem=problem, type="trig_inequality")
    cur = _rel(l, op, r)
    iso = _rel(fn(arg), op2, c)
    if fmt(cur) != fmt(iso):
        why = f"Get {name}({fmt(arg)}) by itself."
        if csign < 0:
            why += " Dividing by a negative number flips the inequality sign."
        sol.steps.append(make_step("isolate_trig", why, cur, iso, V.trig_isolate_ok(l, op, r, fn(arg), op2, c)))

    if claim in ("none", "all"):
        text = "All real numbers" if claim == "all" else "No solution"
        sol.steps.append(make_step(
            "out_of_range", f"{name} only takes values between −1 and 1, and {fmt(c)} is outside that range.",
            iso, text.lower(), V.trig_ineq_proof(fn, c, op2, claim)))
        sol.answer = sol.answer_latex = text
        return _proven(sol)

    lo, hi, lo_open, hi_open = claim
    point = V.exact_sign(hi - lo) == 0
    roots = arcs["roots"]
    kind = fmt(arg)
    sol.steps.append(make_step(
        "critical_angles",
        f"Find where {name}({kind}) = {fmt(c)} on one period; the inequality can only change sign there."
        + (f" {name} is undefined at {fmt(arcs['poles'][0])}, so that angle is never included." if arcs["poles"] else ""),
        sp.Eq(fn(arg), c, evaluate=False), [sp.Eq(arg, q, evaluate=False) for q in roots],
        all(V.is_zero(fn(q) - c) for q in roots),
        substeps=[sub(f"First pretend the inequality is an equation: where does {name}({kind}) equal {fmt(c)}? "
                      "Those angles are the only places where the answer can switch between 'true' and 'false'.",
                      rf"\{name}({sp.latex(arg)}) = {sp.latex(c)}"),
                  sub("Look at ONE full turn of the unit circle (one period) and find every angle that works.",
                      ", \\; ".join(rf"{sp.latex(arg)} = {sp.latex(q)}" for q in roots)),
                  sub("These angles cut the circle into arcs. Next we test one angle inside each arc.")]))
    subs = []
    for p, q, t, sign in arcs["arcs"]:
        good = ((sign > 0) if op2 in (">", ">=") else (sign < 0))
        subs.append(sub(f"({fmt(p)}, {fmt(q)}): test θ = {fmt(t)} → {name}(θ) − {fmt(c)} = {fmt(sp.simplify(fn(t) - c))} "
                        f"({'+' if sign > 0 else '−'}) {'✓ matches' if good else '✗'}"))
    one_turn = (f"{kind} = {fmt(lo)}" if point else _interval(lo, hi, lo_open, hi_open))
    sol.steps.append(make_step(
        "test_arcs",
        f"Test one angle in each arc to see where {name}({kind}) is {'above' if op2 in ('>', '>=') else 'below'} {fmt(c)}.",
        [sp.Eq(arg, q, evaluate=False) for q in roots], one_turn, V.trig_ineq_proof(fn, c, op2, claim),
        substeps=subs))
    u = sp.Symbol("u", real=True)
    with_n = (f"{kind} = {fmt(sp.expand(lo + P * k))}" if point else _interval(lo, hi, lo_open, hi_open, P * k))
    sol.steps.append(make_step(
        "add_periods", f"{name} repeats every {per_txt}, so add {per_txt}·{k} ({k} = any integer) to the angle.",
        one_turn, with_n, V.is_zero(fn(u + P) - fn(u)),
        substeps=[sub(f"After one full turn around the unit circle ({per_txt}) we are back at the same point, so {name} has the same value again.",
                      rf"\{name}(\theta + {sp.latex(P)}) = \{name}(\theta)"),
                  sub(f"So every angle in our answer can be shifted by {per_txt}, {per_txt}·2, {per_txt}·3, ... and also backwards. "
                      f"We write that as + {per_txt}·{k}, where {k} is any whole number (…, −2, −1, 0, 1, 2, …).")]))

    xlo, xhi, xlo_open, xhi_open = (lo - b) / a, (hi - b) / a, lo_open, hi_open
    Px = P / a
    if asign < 0:
        xlo, xhi, xlo_open, xhi_open, Px = xhi, xlo, hi_open, lo_open, -Px
    if not (a == 1 and b == 0):
        x_text = (f"{fmt(x)} = {fmt(sp.expand(xlo + Px * k))}" if point
                  else _interval(xlo, xhi, xlo_open, xhi_open, Px * k))
        ends = ((xlo, lo if asign > 0 else hi), (xhi, hi if asign > 0 else lo))
        back = all(V.is_zero(a * xe + b - ue) for xe, ue in ends)
        if b == 0:
            how = f"Divide by {fmt(a)}."
        else:
            how = f"Solve for {fmt(x)}: {'subtract ' + fmt(b) if b > 0 else 'add ' + fmt(-b)}"
            how += f", then divide by {fmt(a)}." if a != 1 else "."
        if asign < 0:
            how += " Dividing by a negative number swaps the two ends."
        sol.steps.append(make_step("solve_for_x", how, with_n, x_text,
                                   back and V.exact_sign(xhi - xlo) in (0, 1)))
    xl, xh = sp.expand(xlo + Px * k), sp.expand(xhi + Px * k)
    note = f"({k} = any integer)"
    if point:
        sol.answer = f"{fmt(x)} = {fmt(xl)}   {note}"
        sol.answer_latex = f"{fmt_latex(x)} = {fmt_latex(xl)}" + rf"\quad ({k}\in\mathbb{{Z}})"
    else:
        le = r"\le"
        sol.answer = (f"{fmt(xl)} {'<' if xlo_open else '<='} {fmt(x)} {'<' if xhi_open else '<='} {fmt(xh)}   {note}")
        sol.answer_latex = (f"{fmt_latex(xl)} {'<' if xlo_open else le} {fmt_latex(x)} "
                            f"{'<' if xhi_open else le} {fmt_latex(xh)}" + rf"\quad ({k}\in\mathbb{{Z}})")
        sol.alt_forms = [f"Interval notation: {_interval(xlo, xhi, xlo_open, xhi_open, Px * k)}, {k} = any integer"]
    return _proven(sol)
