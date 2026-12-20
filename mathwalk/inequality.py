"""Inequalities: linear (flip sign when dividing by a negative) and
polynomial / rational (factor -> critical points -> sign table -> intervals)."""
from __future__ import annotations

import re
import sympy as sp
from .errors import SOFT_ERRORS
from sympy.calculus.util import continuous_domain

from .balance import balance
from .linear import divide_walk
from .models import Solution, make_step, fmt, fmt_latex, sub
from . import verify as V
from .parser import ParseError, parse
from .walks import collect_walk, ineq_sign_walk, ineq_answer_frame, ineq_const_walk, standard_walk
from .walkthrough import tex_frame
from .teach import factor_subs

R = sp.S.Reals
_OPS = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
_LATEX = {"<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}
REL_RE = re.compile(r"(<=|>=|≤|≥|<|>)")


class NotInequality(ParseError):
    pass


def parse_inequality(text: str):
    parts = REL_RE.split(text.replace("≤", "<=").replace("≥", ">="))
    if len(parts) != 3:
        raise NotInequality("Expected exactly one inequality sign.")
    return parse(parts[0]), parts[1], parse(parts[2])


def _rel(l, op, r):
    return _OPS[op](l, r, evaluate=False)


def _truth(l, op, r, x):
    return sp.solveset(_OPS[op](l, r), x, R)


# ---------- set formatting ----------
def _pieces(s):
    if isinstance(s, sp.Union):
        return sorted(s.args, key=lambda a: float(sp.N(a.inf if isinstance(a, sp.Interval) else min(a))))
    return [s]


def _end(v):
    return "∞" if v == sp.oo else "-∞" if v == -sp.oo else fmt(v)


def set_interval_text(s) -> str:
    if s == sp.S.EmptySet:
        return "No solution"
    out = []
    for p in _pieces(s):
        if isinstance(p, sp.Interval):
            out.append(f"{'(' if p.left_open else '['}{_end(p.start)}, {_end(p.end)}"
                       f"{')' if p.right_open else ']'}")
        else:
            out.append("{" + ", ".join(fmt(v) for v in p) + "}")
    return " ∪ ".join(out)


def set_ineq_text(s, x, latex=False) -> str:
    if s == sp.S.EmptySet:
        return "No solution"
    if s == R:
        return "All real numbers"
    v = fmt_latex(x) if latex else fmt(x)
    f = fmt_latex if latex else fmt
    lt = {"<": "<", "<=": r"\le" if latex else "<=", ">": ">", ">=": r"\ge" if latex else ">="}
    out = []
    for p in _pieces(s):
        if isinstance(p, sp.Interval):
            lo, hi = p.start, p.end
            a = None if lo == -sp.oo else f"{v} {lt['>' if p.left_open else '>=']} {f(lo)}"
            b = None if hi == sp.oo else f"{v} {lt['<' if p.right_open else '<=']} {f(hi)}"
            out.append(" and ".join(t for t in (a, b) if t))
        else:
            out.append(" or ".join(f"{v} = {f(e)}" for e in p))
    return ("   or   " if not latex else r" \quad\text{or}\quad ").join(out)


def _sign(val):
    val = sp.nsimplify(sp.simplify(val))
    if val.is_positive: return 1
    if val.is_negative: return -1
    if val.is_zero: return 0
    n = float(sp.N(val))
    return 1 if n > 0 else -1 if n < 0 else 0


def _domain(f, x):
    try:
        d = continuous_domain(f, x, R)
    except SOFT_ERRORS:
        return None
    return d if isinstance(d, (sp.Interval, sp.Union)) else None


def _domain_edges(dom):
    pieces = dom.args if isinstance(dom, sp.Union) else [dom]
    return {v for p in pieces for v in (p.start, p.end) if v.is_finite}


def _value(f, x, t):
    try:
        return sp.simplify(f.subs(x, t))
    except SOFT_ERRORS:
        return None


def _is_undefined(val) -> bool:
    return val is not None and (val.is_real is False or val.has(sp.zoo, sp.nan))


def _domain_ok(f, dom, edges, x) -> bool:
    """Each edge and one point between edges, evaluated exactly, are defined where dom says and undefined where not."""
    cuts = sorted(edges, key=lambda v: float(sp.N(v)))
    bounds = [-sp.oo] + cuts + [sp.oo]
    points = [hi - 1 if lo == -sp.oo else lo + 1 if hi == sp.oo else (lo + hi) / 2 for lo, hi in zip(bounds, bounds[1:])]
    for t in points + cuts:
        val, inside = _value(f, x, t), dom.contains(t)
        if inside == sp.true and not (val is not None and val.is_real is True):
            return False
        if inside == sp.false and not _is_undefined(val):
            return False
        if inside not in (sp.true, sp.false):
            return False
    return True


def _same_sign_everywhere(f, s0, x) -> bool:
    try:
        return (s0 > 0 and V.same_set(sp.solveset(f > 0, x, R), R)) or (s0 < 0 and V.same_set(sp.solveset(f < 0, x, R), R))
    except SOFT_ERRORS:
        return False


def _finish(sol, ans_set, x):
    sol.answer = set_ineq_text(ans_set, x)
    sol.answer_latex = set_ineq_text(ans_set, x, latex=True)
    sol.alt_forms = [f"Interval notation: {set_interval_text(ans_set)}"]
    sol.alt_walks = [{"title": "Solution on the number line",
                      "frames": [ineq_answer_frame(ans_set,
                          "There is no solution, so nothing is shaded." if ans_set == sp.S.EmptySet else
                          "Every real number is a solution, so the whole line is shaded." if ans_set == R else
                          f"The solution {sol.answer} drawn on the number line.")]}]
    sol.verified = all(s.verified for s in sol.steps)
    return sol


def _is_poly_deg(e, x, lo):
    try:
        return sp.Poly(sp.expand(e), x).degree() >= lo
    except sp.PolynomialError:
        return False


# ---------- linear ----------
def _collect_subs(l, op, r, x):
    out = []
    try:
        a1, b1 = (sp.Poly(l, x).all_coeffs() + [0])[:2] if sp.degree(l, x) == 1 else (0, l)
        a2, b2 = (sp.Poly(r, x).all_coeffs() + [0])[:2] if sp.degree(r, x) == 1 else (0, r)
        cur_l, cur_r = l, r
        if a2 != 0:
            verb, amt = ("Subtract", a2 * x) if a2 > 0 else ("Add", -a2 * x)
            sgn = "-" if a2 > 0 else "+"
            cur_l, cur_r = sp.expand(cur_l - a2 * x), sp.expand(cur_r - a2 * x)
            out.append(sub(f"There are x-terms on both sides. {verb} {fmt(amt)} on BOTH sides so the right side has no x.",
                           rf"{fmt_latex(l)} {sgn} {sp.latex(sp.Abs(a2) * x)} {_LATEX[op]} {fmt_latex(r)} {sgn} {sp.latex(sp.Abs(a2) * x)}"))
            out.append(sub("Simplify both sides.", fmt_latex(_rel(cur_l, op, cur_r))))
        const_l = sp.expand(cur_l).subs(x, 0)
        if const_l != 0:
            verb = "Subtract" if const_l > 0 else "Add"
            sgn = "-" if const_l > 0 else "+"
            new_l, new_r = sp.expand(cur_l - const_l), sp.expand(cur_r - const_l)
            out.append(sub(f"{verb} {fmt(abs(const_l))} on BOTH sides to get the numbers away from the x-term.",
                           rf"{fmt_latex(cur_l)} {sgn} {sp.latex(abs(const_l))} {_LATEX[op]} {fmt_latex(cur_r)} {sgn} {sp.latex(abs(const_l))}"))
            out.append(sub("Simplify both sides.", fmt_latex(_rel(new_l, op, new_r))))
        out.append(sub("Doing the same thing to both sides keeps the inequality true, and the sign stays the same for adding and subtracting."))
    except SOFT_ERRORS + (ValueError, TypeError):
        return []
    return out


def _solve_linear(l, op, r, x, truth, problem):
    sol = Solution(problem=problem, type="linear_inequality")
    a, b = sp.Poly(sp.expand(l - r), x).all_coeffs() if sp.degree(sp.expand(l - r), x) == 1 else (0, l - r)
    if a == 0:     # x cancelled: true for all or none
        ok = _OPS[op](b, 0) == sp.true
        sol.steps.append(make_step("constant_inequality", "The variable cancels, so this is either always true or never true.",
                                   _rel(l, op, r), _rel(b, op, 0),
                                   verified=V.same_set(truth, R if ok else sp.S.EmptySet)))
        return _finish(sol, R if ok else sp.S.EmptySet, x)
    cur = _rel(l, op, r)
    mid = _rel(a * x, op, -b)
    if fmt(mid) != fmt(cur):
        s = make_step("collect_terms", "Move the x-terms to the left and the numbers to the right (do the opposite operation on both sides).",
                      cur, mid, V.same_set(sp.solveset(mid, x, R), truth),
                      substeps=_collect_subs(l, op, r, x), walk=collect_walk(l, r, mid, x, _LATEX[op]))
        sol.steps.append(s)
        cur = mid
    if a != 1:
        new_op = _FLIP[op] if a < 0 else op
        end = _rel(x, new_op, -b / a)
        said, bal = balance(cur, end, "/", a)
        why = f"{said}."
        subs = [sub(f"The x is multiplied by {fmt(a)}. To undo a multiplication we divide, so divide BOTH sides by {fmt(a)}.",
                    rf"\frac{{{sp.latex(a)}\,{x}}}{{{sp.latex(a)}}} {_LATEX[op]} \frac{{{sp.latex(-b)}}}{{{sp.latex(a)}}}")]
        if a < 0:
            why += " Dividing by a negative number flips the inequality sign."
            subs += [sub(f"Why does the sign flip? Try it with numbers: 2 < 5 is true. Multiply (or divide) both sides by a negative, "
                         f"say −1: we get −2 and −5, and now −2 > −5. The order reversed.",
                         r"2 < 5 \;\Rightarrow\; -2 > -5"),
                     sub(f"{fmt(a)} is negative, so '{op}' becomes '{new_op}'.",
                         rf"{_LATEX[op]} \;\to\; {_LATEX[new_op]}")]
        else:
            subs.append(sub(f"{fmt(a)} is positive, so the inequality sign stays the same ('{op}')."))
        subs.append(sub(f"{fmt(-b)} ÷ {fmt(a)} = {fmt(-b / a)}, so we get {fmt(end)}.", fmt_latex(end)))
        sol.steps.append(make_step("divide_both_sides", why, cur, end,
                                   V.same_set(sp.solveset(end, x, R), truth) and bal, substeps=subs,
                                   walk=divide_walk(cur, end, a, why, _LATEX[op], _LATEX[new_op])))
    return _finish(sol, truth, x)


# ---------- polynomial / rational ----------
def _solve_sign_table(l, op, r, x, truth, problem):
    sol = Solution(problem=problem, type="polynomial_inequality")
    f = sp.together(l - r)
    num, den = sp.fraction(f)
    nz = sp.solveset(num, x, R)
    dz = sp.solveset(den, x, R) if den.has(x) else sp.S.EmptySet
    if not (nz.is_finite_set and dz.is_finite_set):
        return None
    dom = _domain(f, x)
    if dom is None:
        return None
    if sp.Complement(dom, dz) == sp.Complement(R, dz):     # only poles, which the denominator zeros already cover
        dom = R
    edges = _domain_edges(dom) if dom != R else set()
    cur = _rel(l, op, r)
    if r != 0:
        sol.steps.append(make_step("move_to_one_side", "Move everything to the left so the other side is 0.",
                                   cur, _rel(f, op, 0), V.same_set(sp.solveset(_OPS[op](f, 0), x, R), truth),
                                   substeps=[sub("We find where an expression is positive or negative, so we need it compared with 0. "
                                                 f"Subtract ({fmt(r)}) from both sides.",
                                                 rf"{fmt_latex(l)} - \left({fmt_latex(r)}\right) {_LATEX[op]} {fmt_latex(r)} - \left({fmt_latex(r)}\right)"),
                                             sub("Combine like terms on the left. The right side is now 0.", fmt_latex(_rel(f, op, 0)))],
                                   walk=standard_walk(l, r, f, _LATEX[op])))
    if den.has(x):
        # keep it uncancelled so the denominator zero stays visible
        fnum, fden = sp.factor(num), sp.factor(den)
        fac = sp.Mul(fnum, sp.Pow(fden, -1, evaluate=False), evaluate=False)
        fac_ok = (sp.simplify(sp.expand(fnum) * sp.expand(den) - sp.expand(fden) * sp.expand(num)) == 0
                  and V.same_set(sp.solveset(fden, x, R), dz))
    else:
        fac = sp.factor(f)
        fac_ok = sp.solveset(_OPS[op](fac, 0), x, R) == truth
    if fmt(fac) != fmt(f):
        sol.steps.append(make_step("factor", "Factor the expression; the sign can only change at its zeros.",
                                   _rel(f, op, 0), _rel(fac, op, 0), fac_ok,
                                   substeps=[sub("Why factor? A product or fraction can only switch between positive and negative "
                                                 "at a factor that equals 0. Factors show us those places clearly.")]
                                            + (factor_subs(sp.expand(num), x) if _is_poly_deg(num, x, 2) else [])
                                            + ([sub(f"Do the same for the denominator: {fmt(den)} = {fmt(sp.factor(den))}.")]
                                               if den.has(x) and _is_poly_deg(den, x, 1) and sp.factor(den) != den else [])))
    if dom != R:
        sol.steps.append(make_step("domain", f"The expression is only defined where {set_ineq_text(dom, x)}, "
                                   "so nothing outside that can be a solution.", _rel(fac, op, 0),
                                   set_ineq_text(dom, x), _domain_ok(f, dom, edges, x)))
    pts = sorted(set(nz) | set(dz), key=lambda v: float(sp.N(v)))
    ptxt = ", ".join(f"{fmt(x)} = {fmt(p)}" for p in pts) or "none"
    why = "Critical points (where the numerator is 0 or the denominator is 0)."
    num2, den2 = sp.fraction(fac)
    pts_ok = V.same_set(sp.FiniteSet(*pts), sp.Union(sp.solveset(num2, x, R),
                                                     sp.solveset(den2, x, R) if den2.has(x) else sp.S.EmptySet))
    sol.steps.append(make_step("critical_points", why, _rel(fac, op, 0), ptxt, pts_ok,
                               substeps=[sub(f"Zeros of the numerator: {', '.join(fmt(p) for p in sorted(nz, key=lambda v: float(sp.N(v)))) or 'none'}"),
                                         sub(f"Zeros of the denominator (never allowed): {', '.join(fmt(p) for p in dz) or 'none'}")]))
    if not pts and dom == R:
        s0 = _sign(f.subs(x, 0))
        keep = _OPS[op](s0, 0) == sp.true
        sol.steps.append(make_step("sign_check", "There are no critical points, so the sign is the same everywhere. Test x = 0.",
                                   fmt(f.subs(x, 0)), "positive" if s0 > 0 else "negative", _same_sign_everywhere(f, s0, x),
                                   walk=ineq_const_walk(fmt_latex(_rel(f, op, 0)), op, x, f.subs(x, 0), s0, keep),
                                   title="Sign check"))
        return _finish(sol, R if keep else sp.S.EmptySet, x)
    cuts = sorted(set(pts) | edges, key=lambda v: float(sp.N(v)))
    bounds = [-sp.oo] + cuts + [sp.oo]
    want = {"<": -1, "<=": -1, ">": 1, ">=": 1}[op]
    subs, chosen, tests = [], [], []
    for lo, hi in zip(bounds, bounds[1:]):
        t = (hi - 1 if lo == -sp.oo else lo + 1 if hi == sp.oo else (lo + hi) / 2)
        if dom.contains(t) != sp.true:
            subs.append(sub(f"({_end(lo)}, {_end(hi)}): not defined here (not a real number) ✗"))
            continue
        val = sp.nsimplify(sp.simplify(f.subs(x, t)))
        sg = _sign(f.subs(x, t))
        good = sg == want
        tests.append((t, val, sg))
        subs.append(sub(f"{'(' + _end(lo) + ', ' + _end(hi) + ')'}: test {fmt(x)} = {fmt(t)} → "
                        f"{fmt(val)} ({'+' if sg > 0 else '−'}) "
                        f"{'✓ matches' if good else '✗'}"))
        if good:
            chosen.append(sp.Interval.open(lo, hi))
    extra = [p for p in nz if op in ("<=", ">=") and p not in dz and dom.contains(p) == sp.true]
    extra += [e for e in edges if e not in nz and e not in dz and dom.contains(e) == sp.true
              and _OPS[op](_sign(f.subs(x, e)), 0) == sp.true]
    result = sp.Union(*chosen, sp.FiniteSet(*extra)) if (chosen or extra) else sp.S.EmptySet
    walk = ineq_sign_walk(fmt_latex(_rel(fac, op, 0)), op, x, pts, set(dz), tests, want, result) if dom == R else []
    sol.steps.append(make_step("sign_table",
                               f"Test one number in each interval to see where the expression is {'positive' if want > 0 else 'negative'}.",
                               ptxt, " ∪ ".join(set_interval_text(c) for c in chosen) or "no interval",
                               V.same_set(sp.Union(*chosen) if chosen else sp.S.EmptySet,
                                          sp.solveset(f > 0 if want > 0 else f < 0, x, R) - sp.FiniteSet(*edges)),
                               substeps=subs,
                               walk=walk, title="Sign table"))
    note = ("Because the inequality includes '=', keep the zeros of the numerator (square brackets); "
            "never include a value that makes the denominator 0." if op in ("<=", ">=") else
            "The inequality is strict, so the endpoints are not included (round brackets).")
    sol.steps.append(make_step("write_answer", note, " ∪ ".join(set_interval_text(c) for c in chosen) or "no interval",
                               set_interval_text(result), result == truth,
                               substeps=[sub("A round bracket ( ) means the end number is NOT included. A square bracket [ ] means it IS included. "
                                             "∞ always gets a round bracket because it is not a real number."),
                                         sub("The symbol ∪ (union) joins separate pieces: a number is a solution if it is in either piece.")],
                               walk=[ineq_answer_frame(result, note),
                                     tex_frame(set_ineq_text(result, x, latex=True), f"In inequality form: {set_ineq_text(result, x)}.")],
                               title="Write the answer"))
    return _finish(sol, result, x)


def _solve_abs_cases(l, op, r, x, problem):
    """Several |linear| terms: split the line where each one changes sign and solve each piece without bars."""
    bars = sorted((a for a in (l - r).atoms(sp.Abs) if a.has(x)), key=fmt)
    try:
        if not bars or any(sp.Poly(b.args[0], x).degree() != 1 for b in bars):
            return None
        cuts = sorted({sp.solve(b.args[0], x)[0] for b in bars}, key=lambda v: float(sp.N(v)))
    except SOFT_ERRORS:
        return None
    sol = Solution(problem=problem, type="inequality_abs_cases")
    sol.steps.append(make_step("abs_breakpoints", "Each |...| changes form where its inside is 0, so cut the line there.",
                               _rel(l, op, r), ", ".join(f"{x} = {fmt(c)}" for c in cuts),
                               all(any(sp.simplify(b.args[0].subs(x, c)) == 0 for b in bars) for c in cuts)))
    edges = [-sp.oo] + cuts + [sp.oo]
    pieces, notes, ok, lines = [], [], True, []
    for lo, hi in zip(edges, edges[1:]):
        t = hi - 1 if lo == -sp.oo else lo + 1 if hi == sp.oo else (lo + hi) / 2
        seg = sp.Interval(lo, hi)
        sign = {b: sp.sign(b.args[0].subs(x, t)) for b in bars}
        l2, r2 = (e.xreplace({b: sign[b] * b.args[0] for b in bars}) for e in (l, r))
        part = sp.solveset(_OPS[op](sp.expand(l2), sp.expand(r2)), x, seg)
        if isinstance(part, sp.ConditionSet):
            return None
        for probe in (t, t + (hi - t) / 3 if hi != sp.oo else t + 2):
            ok = ok and sp.simplify((l - r).subs(x, probe) - (l2 - r2).subs(x, probe)) == 0
        pieces.append(part)
        lines.append(f"{set_interval_text(seg)}: {set_ineq_text(part, x)}")
        notes.append(sub(f"On {set_interval_text(seg)}: {_rel(sp.expand(l2), op, sp.expand(r2))} gives "
                         f"{set_ineq_text(part, x)}"))
    sol.steps.append(make_step("abs_cases", "On each piece the bars can be dropped (flip the sign of an inside that is negative), then solve.",
                               ", ".join(f"{x} = {fmt(c)}" for c in cuts), "   ;   ".join(lines), ok, substeps=notes))
    result = sp.Union(*pieces)
    sol.steps.append(make_step("combine_pieces", "Combine the pieces.", "   ;   ".join(lines), set_ineq_text(result, x),
                               check=V.sampled(V.ineq_agrees(_OPS[op], l, r, x, result))))
    return _finish(sol, result, x)


def _solve_cancelling(l, op, r, x, problem):
    """A fraction that cancels to a constant against the other side, e.g. (x^2-1)/(x-1) > x + 1."""
    f = sp.together(l - r)
    num, den = sp.fraction(f)
    if not den.has(x):
        return None
    g = sp.cancel(f)
    if g.has(x):
        return None
    dz = sp.solveset(den, x, R)
    if not dz.is_finite_set or dz == sp.S.EmptySet:
        return None
    holds = _OPS[op](g, 0)
    if holds not in (sp.true, sp.false):
        return None
    sol = Solution(problem=problem, type="inequality_cancelling")
    cur = _rel(l, op, r)
    sol.steps.append(make_step("cancel_fraction", "Combine into one fraction and cancel the common factor; only a number is left.",
                               cur, _rel(g, op, 0), sp.simplify(f - g) == 0))
    sol.steps.append(make_step("excluded_points", f"The fraction was not defined where {fmt(sp.factor(den))} = 0, so those values stay out.",
                               _rel(g, op, 0), ", ".join(f"{x} ≠ {fmt(d)}" for d in dz),
                               all(sp.simplify(den.subs(x, d)) == 0 for d in dz)))
    result = R - dz if holds == sp.true else sp.S.EmptySet
    return _finish(sol, result, x)


def solve_inequality(l, op, r, x, problem) -> Solution:
    truth = _truth(l, op, r, x)
    if truth.has(sp.ConditionSet):
        sol = _solve_cancelling(l, op, r, x, problem)
        if sol is not None:
            return sol
    try:
        deg = sp.Poly(sp.expand(sp.together(l - r)), x).degree() if not sp.denom(sp.together(l - r)).has(x) else None
    except sp.PolynomialError:
        deg = None
    if deg is not None and deg <= 1:
        return _solve_linear(l, op, r, x, truth, problem)
    try:
        sol = _solve_sign_table(l, op, r, x, truth, problem)
    except (TypeError, ValueError):       # a test point outside the domain, e.g. ln(x) at x < 0
        sol = None
    if sol is not None:
        if deg == 2 and sol.type == "polynomial_inequality":
            from .ineq_methods import quadratic_methods
            quadratic_methods(sol, l, op, r, x, truth, problem)
        return sol
    if truth.has(sp.ConditionSet):
        sol = _solve_abs_cases(l, op, r, x, problem)
        if sol is not None:
            return sol
    if truth.has(sp.ConditionSet) or V.ineq_refuted(_OPS[op], l, r, x, truth):
        from .engine import UnsupportedProblem
        raise UnsupportedProblem("This inequality isn't supported yet, so no reliable answer can be given.")
    sol = Solution(problem=problem, type="inequality_generic", detailed=False)
    sol.steps.append(make_step("solve_with_cas", "No detailed steps for this inequality type yet; solved by computer algebra.",
                               _rel(l, op, r), set_interval_text(truth),
                               check=V.sampled(V.ineq_agrees(_OPS[op], l, r, x, truth))))
    return _finish(sol, truth, x)
