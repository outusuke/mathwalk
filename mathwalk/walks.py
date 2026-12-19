"""Page builders (frames) for quadratics and 2x2 systems. See walkthrough.py for the frame format."""
from __future__ import annotations

import sympy as sp

from .walkthrough import board_frame, check_board, move, result, strike, tex_frame

L = sp.latex


def new(s) -> str:
    return rf"\htmlClass{{hl-new}}{{{s}}}"


def old(s) -> str:
    return rf"\htmlClass{{hl-old}}{{{s}}}"


def par(v) -> str:
    return rf"\left({L(v)}\right)"


def cases(eqs) -> str:
    return r"\begin{cases}" + r" \\ ".join(f"{L(e.lhs)} = {L(e.rhs)}" for e in eqs) + r"\end{cases}"


def mark(ok: bool) -> str:
    return r"\checkmark" if ok else r"\times"


# --------------------------------------------------------------------------- quadratics
def factor_pairs(n: int):
    """All integer pairs (p, q), p <= q, with p*q = n (n != 0)."""
    out = set()
    for d in sp.divisors(abs(n)):
        for p, q in ((d, n // d), (-d, -n // d)):
            out.add((min(p, q), max(p, q)))
    return sorted(out)


def _pair_table(prod: int, total: int):
    pairs = factor_pairs(prod)
    hit = next(((p, q) for p, q in pairs if p + q == total), None)
    if hit is None:
        return None, ""
    shown = pairs[: pairs.index(hit) + 1][-8:]
    rows = [rf"{p}\times {q} = {prod} & {p}+{q} = {p + q}\;{mark(p + q == total)}" if (p, q) != hit
            else new(rf"{p}\times {q} = {prod}") + " & " + new(rf"{p}+{q} = {p + q}\;\checkmark") for p, q in shown]
    return hit, r"\begin{array}{ll}" + r" \\ ".join(rows) + r"\end{array}"


def quad_factor_walk(a, b, c, x, std, factored) -> list:
    if not all(v.is_Integer for v in (a, b, c)) or c == 0:
        return []
    a, b, c = int(a), int(b), int(c)
    prod = c if a == 1 else a * c
    hit, table = _pair_table(prod, b)
    if not hit:
        return []
    p, q = hit
    fr = [tex_frame(f"{L(std)} = 0", "We want to write this quadratic as a product of two brackets."),
          tex_frame(rf"a = {new(a)},\quad b = {new(b)},\quad c = {new(c)}",
                    "Compare with ax² + bx + c = 0 to read off a, b and c."),
          tex_frame(table, f"Find two numbers that multiply to {'c' if a == 1 else 'a·c'} = {prod} and add to b = {b}. "
                           f"Try the pairs of factors of {prod}.")]
    if a == 1:
        fr.append(tex_frame(rf"{L(std)} = {L(sp.Mul(x + p, x + q, evaluate=False))}",
                            f"The numbers are {p} and {q}, so the brackets are (x {'+' if p >= 0 else '−'} {abs(p)}) "
                            f"and (x {'+' if q >= 0 else '−'} {abs(q)})."))
    else:
        g1, g2 = sp.factor_terms(a * x**2 + p * x), sp.factor_terms(q * x + c)
        fr.append(tex_frame(rf"{L(a * x**2)} {new(f'{p:+d}x {q:+d}x')} {c:+d}",
                            f"Split the middle term: {b}x = {p}x + {q}x."))
        fr.append(tex_frame(rf"{L(g1)} + {par(g2) if g2.is_Add else L(g2)}",
                            "Factor each pair of terms. Both now contain the same bracket."))
        fr.append(tex_frame(rf"{L(std)} = {L(factored)}", "Factor out the common bracket."))
    return fr


def quad_disc_walk(a, b, c, D) -> list:
    meaning = ("D > 0: two different real solutions." if D > 0 else
               "D = 0: one repeated real solution." if D == 0 else "D < 0: no real solutions (the solutions are complex).")
    return [tex_frame(r"D = b^2 - 4ac", "The discriminant D tells us what kind of solutions to expect."),
            tex_frame(rf"D = {new(par(b))}^2 - 4\cdot{new(par(a))}\cdot{new(par(c))}", "Substitute a, b and c."),
            tex_frame(rf"D = {L(D)}", meaning)]


def quad_formula_walk(a, b, c, D) -> list:
    return [tex_frame(r"x = \frac{-b \pm \sqrt{D}}{2a}", "The quadratic formula, where D = b² − 4ac."),
            tex_frame(rf"x = \frac{{-{new(par(b))} \pm \sqrt{{{new(L(D))}}}}}{{2\cdot{new(par(a))}}}",
                      "Substitute b, a and the discriminant D we just found.")]


def quad_roots_walk(a, b, D, roots) -> list:
    s = sp.sqrt(D)
    tail = [tex_frame(rf"x = \frac{{-{par(b)} - {L(s)}}}{{2\cdot{par(a)}}}\quad\text{{or}}\quad x = \frac{{-{par(b)} + {L(s)}}}{{2\cdot{par(a)}}}",
                      "The ± gives two solutions: one with − and one with +."),
            tex_frame(r"\quad\text{or}\quad ".join(f"x = {L(r)}" for r in roots), "Simplify each solution.")]
    return [tex_frame(rf"\sqrt{{{L(D)}}} = {new(L(s))}", f"Take the square root of D = {D}.")] + tail


def quad_check_walk(eq, roots, x) -> list:
    out = []
    for r in roots:
        sub_l = L(eq.lhs, symbol_names={x: rf"\left({L(r)}\right)"})
        sub_r = L(eq.rhs, symbol_names={x: rf"\left({L(r)}\right)"})
        lv, rv = sp.simplify(sp.expand(eq.lhs.subs(x, r))), sp.simplify(sp.expand(eq.rhs.subs(x, r)))
        ok = sp.simplify(lv - rv) == 0
        out += check_board([(sub_l, sub_r), (L(lv), L(rv))], ok, f"Check x = {r}: put it in place of x in the original equation.",
                           "Both sides are equal, so this solution is correct." if ok else "The sides differ, so this is not a solution.",
                           margin=f"x = {r}")
    return out


# --------------------------------------------------------------------------- systems
def _cross(expr, v) -> str:
    """LaTeX of a sum with the terms that contain v crossed out in red."""
    out = ""
    for i, t in enumerate(expr.as_ordered_terms()):
        neg = t.could_extract_minus_sign()
        body = L(-t if neg else t)
        body = strike(body) if t.has(v) else body
        out += ("-" if neg else "") + body if i == 0 else (" - " if neg else " + ") + body
    return out


def sys_scale_walk(std, m1, m2, scaled, why) -> list:
    mult = [rf"{move(L(m))}\cdot\left({L(e.lhs)}\right) = {move(L(m))}\cdot\left({L(e.rhs)}\right)" for m, e in zip((m1, m2), std)]
    done = [result(f"{L(e.lhs)} = {L(e.rhs)}") for e in scaled]
    return [board_frame(cases(std), why),
            board_frame(r"\begin{cases}" + r" \\ ".join(mult) + r"\end{cases}", "Multiply every term of each equation, on both sides."),
            board_frame(r"\begin{cases}" + r" \\ ".join(done) + r"\end{cases}", "Expand the brackets.")]


def sys_add_walk(s1, s2, added, e_var) -> list:
    arr = lambda rows: r"\begin{array}{rl}" + r" \\ ".join(rows) + r"\end{array}"
    top = [f"{_cross(s1.lhs, e_var)} & {{}}= {L(s1.rhs)}", rf"{move('+')}{_cross(s2.lhs, e_var)} & {{}}= {L(s2.rhs)}"]
    return [board_frame(cases([s1, s2]), f"The {e_var}-terms are now opposites, so adding the equations will remove {e_var}."),
            board_frame(arr(top + [r"\hline " + result(L(added.lhs)) + " & {}= " + result(L(added.rhs))]),
                        f"Add the left sides and add the right sides. The {e_var}-terms cancel.")]


def sys_sub_walk(v, expr, other, subd) -> list:
    names = {v: move(rf"\left({L(expr)}\right)")}
    return [board_frame(f"{L(v)} = {L(expr)}", f"We will replace {v} by this expression."),
            board_frame(f"{L(other.lhs, symbol_names=names)} = {L(other.rhs, symbol_names=names)}",
                        f"In the other equation, write ({L(expr)}) in place of {v}."),
            board_frame(result(f"{L(subd.lhs)} = {L(subd.rhs)}"), "Now there is only one unknown left.")]


def sys_check_walk(std, sx, sy, x, y) -> list:
    out = []
    for i, e in enumerate(std, 1):
        names = {x: rf"\left({L(sx)}\right)", y: rf"\left({L(sy)}\right)"}
        lv, rv = e.lhs.subs({x: sx, y: sy}), e.rhs.subs({x: sx, y: sy})
        out += check_board([(L(e.lhs, symbol_names=names), L(e.rhs, symbol_names=names)), (L(lv), L(rv))],
                           sp.simplify(lv - rv) == 0, f"Equation {i}: put {x} = {sx} and {y} = {sy} in.", f"Equation {i} holds.",
                           margin=f"equation {i}")
    return out


# --------------------------------------------------------------------------- inequalities (number line)
from .models import fmt  # noqa: E402
from .walkthrough import numline_frame  # noqa: E402

_OPSYM = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}


def _lab(v) -> str:
    return fmt(v).replace("sqrt(", "√(").replace("**", "^")


def answer_marks(ans):
    """(marks, intervals) of a real set, for the final shaded number line."""
    pts = set()
    for p in (ans.args if isinstance(ans, sp.Union) else [ans]):
        if isinstance(p, sp.Interval):
            pts |= {e for e in (p.start, p.end) if e not in (sp.oo, -sp.oo)}
        elif isinstance(p, sp.FiniteSet):
            pts |= set(p)
    pts = sorted(pts, key=lambda v: float(sp.N(v)))
    bounds = [-sp.oo] + pts + [sp.oo]
    ivs = []
    for lo, hi in zip(bounds, bounds[1:]):
        t = (hi - 1 if lo == -sp.oo and hi != sp.oo else lo + 1 if hi == sp.oo and lo != -sp.oo
             else 0 if lo == -sp.oo else (lo + hi) / 2)
        ivs.append({"sign": "", "state": "good" if ans.contains(t) == sp.true else "plain", "test": None})
    marks = [{"label": _lab(p), "style": "closed" if ans.contains(p) == sp.true else "open"} for p in pts]
    return marks, ivs


def ineq_answer_frame(ans, caption) -> dict:
    marks, ivs = answer_marks(ans)
    return numline_frame(marks, ivs, caption)


def ineq_sign_walk(lead_latex, op, x, pts, holes, tests, want, ans) -> list:
    """Pager for the sign-table step. `tests`: [(test_value, value_of_expression, sign)] one per interval."""
    n = len(pts)
    base = [{"label": _lab(p), "style": "hole" if p in holes else "open"} for p in pts]
    plain = lambda: [{"sign": "", "state": "plain", "test": None} for _ in range(n + 1)]
    word = "positive (> 0)" if want > 0 else "negative (< 0)"
    fr = [tex_frame(lead_latex, f"We want to know where the expression is {word}. It can only change sign at the critical points."),
          numline_frame(base, plain(), f"Mark the critical points on a number line. They cut it into {n + 1} intervals.")]
    ivs = plain()
    for i, (t, val, sg) in enumerate(tests):
        for j in range(n + 1):
            if ivs[j]["state"] == "active":
                ivs[j]["state"] = "plain"
        ivs[i] = {"sign": "", "state": "active", "test": {"label": _lab(t)}}
        fr.append(numline_frame(base, [dict(v) for v in ivs],
                                f"Pick a number in this interval, {x} = {_lab(t)}, and put it in the expression.",
                                focus=i))
        ivs[i] = {"sign": "+" if sg > 0 else "−", "state": "active", "test": {"label": _lab(t)}}
        fr.append(numline_frame(base, [dict(v) for v in ivs],
                                f"The value is {_lab(val)}, which is {'positive' if sg > 0 else 'negative'}, so the sign here is "
                                f"{'+' if sg > 0 else '−'}.", callout=f"{x} = {_lab(t)}  →  {_lab(val)}", focus=i))
    done = [{"sign": "+" if sg > 0 else "−", "state": "good" if sg == want else "bad", "test": None} for _, _, sg in tests]
    fr.append(numline_frame(base, done, f"We need {word.split()[0]} values (the expression {_OPSYM[op]} 0), "
                                        f"so we keep the intervals marked in colour."))
    closed = any(m["style"] == "closed" for m in answer_marks(ans)[0])
    cap = ("Because of the ‘=’, the zeros of the top are included: a filled circle means the point is included, an empty circle means it is not."
           if closed else "The inequality is strict, so every circle stays empty: the critical points themselves are not included.")
    if holes:
        cap += " A point where the denominator is 0 is never included."
    fr.append(ineq_answer_frame(ans, cap))
    return fr


def ineq_const_walk(lead_latex, op, x, val, sg, keep) -> list:
    """No critical points: one interval, one test."""
    one = lambda sign, state, test: [{"sign": sign, "state": state, "test": test}]
    v = fmt(sp.nsimplify(sp.simplify(val)))
    word = "positive" if sg > 0 else "negative"
    return [tex_frame(lead_latex, "The expression never equals 0, so it cannot change sign: it has the same sign for every x."),
            numline_frame([], one("", "active", {"label": "0"}), f"So one test is enough. Put {x} = 0 in the expression."),
            numline_frame([], one("+" if sg > 0 else "−", "active", {"label": "0"}), f"The value is {v}, which is {word}.",
                          callout=f"{x} = 0  →  {v}"),
            numline_frame([], one("+" if sg > 0 else "−", "good" if keep else "bad", None),
                          f"The expression is {word} everywhere, so the inequality is true for "
                          f"{'every real number' if keep else 'no real number'}.")]
