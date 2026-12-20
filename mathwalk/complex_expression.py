from __future__ import annotations

import sympy as sp

from .models import Ratio, Solution, Step, fmt, fmt_latex, make_step
from .parser import i_as_unit, normalize, parse
from .walks import conjugate_walk, i_squared_walk

_I = sp.Symbol("i")


def _value(e):
    return sp.expand_complex(e.xreplace({_I: sp.I}))


def _same(a, b):
    return abs(complex(sp.N(_value(a))) - complex(sp.N(_value(b)))) < 1e-9


def _shown(x):
    return x if isinstance(x, tuple) else (fmt(x), fmt_latex(x))


def _step(rule, explain, before, after, ok, walk=None):
    """A step whose before and after are expressions or ready-made (text, latex) pairs."""
    (bt, bl), (at, al) = _shown(before), _shown(after)
    return Step(rule, explain, bt, at, bl, al, ok, walk=walk or [])


def _bracketed(e):
    t, l = fmt(e), fmt_latex(e)
    return (f"({t})", rf"\left({l}\right)") if e.is_Add or e.could_extract_minus_sign() else (t, l)


def _times_conjugate(part, conj):
    """(text, latex) of part times (conj), so a minus sign never reads as -i i."""
    if part == 1:
        return fmt(conj), fmt_latex(conj)
    pt, pl = _bracketed(part)
    return f"{pt}*({fmt(conj)})", rf"{pl}\left({fmt_latex(conj)}\right)"


def _over_conjugate(top, bottom, conj):
    (nt, nl), (dt, dl) = _times_conjugate(top, conj), _times_conjugate(bottom, conj)
    return f"({nt})/({dt})", rf"\frac{{{nl}}}{{{dl}}}"


def _conjugate(e):
    value = _value(e)
    return sp.re(value) - sp.im(value) * _I


def without_unit_factors(e):
    """Typed 1/i is 1*(1/i), which prints as 1 followed by a fraction, like a mixed number."""
    args = [without_unit_factors(a) for a in e.args]
    if e.is_Mul and sp.S.One in args and len(args) > 1:
        args = [a for a in args if a != 1]
        if len(args) == 1:
            return args[0]
    return e.func(*args, evaluate=False) if args and (e.is_Add or e.is_Mul or e.is_Pow) else e


def solve_complex_expression(text, problem):
    """None unless the text is arithmetic in i alone, e.g. (4+3i)(2-i), that needs steps to reach a + bi."""
    with i_as_unit(False):
        typed = parse(normalize(text), evaluate=False)
    if typed.free_symbols != {_I} or typed.atoms(sp.exp) or any(p.base == sp.E for p in typed.atoms(sp.Pow)):
        return None
    final = _value(typed)
    if final.has(sp.zoo, sp.nan, sp.oo):
        return None
    sol = Solution(problem=problem, type="simplify_expression")
    cur = typed
    top, bottom = sp.fraction(sp.together(typed))
    if bottom.has(_I):
        shown = Ratio(top, bottom)
        if sp.fraction(typed)[1] == 1:
            sol.steps.append(_step("one_fraction", "Write everything as one fraction.", without_unit_factors(typed), shown,
                                   _same(typed, top / bottom)))
        if sp.simplify(sp.im(_value(bottom))) == 0:      # e.g. (1-i)(1+i): the bottom is already a real number
            n, d, before = sp.expand(top), sp.expand(bottom), shown
        else:
            conj = _conjugate(bottom)
            before = _over_conjugate(top, bottom, conj)
            sol.steps.append(_step("conjugate", "Multiply the top and the bottom by the conjugate of the bottom, "
                                   "so the bottom has no i left.", shown, before, _same(typed, top * conj / (bottom * conj)),
                                   walk=conjugate_walk(fmt_latex(shown), _bracketed(top)[1], _bracketed(bottom)[1],
                                                       rf"\left({fmt_latex(conj)}\right)")))
            n, d = sp.expand(top * conj), sp.expand(bottom * conj)
        sol.steps.append(_step("expand", "Expand the top and the bottom.", before, Ratio(n, d), _same(typed, n / d)))
        parts = sp.expand_complex(_value(n / d))
        sol.steps.append(_step("simplify", "Use i² = −1, then divide each part by the bottom.", Ratio(n, d), parts,
                               _same(n / d, parts),
                               walk=i_squared_walk(fmt_latex(Ratio(n, d)), n, d, fmt_latex(parts))))
        cur = parts
    else:
        nxt = sp.expand(cur)
        if nxt != cur:
            sol.steps.append(make_step("expand", "Expand brackets and multiply out.", cur, nxt, _same(cur, nxt)))
            cur = nxt
        if cur.has(_I) and sp.Poly(cur, _I).degree() > 1:
            sol.steps.append(make_step("simplify", "Use i² = −1, then add the real parts and the imaginary parts.",
                                       cur, final, _same(cur, final),
                                       walk=i_squared_walk(fmt_latex(cur), cur, None, fmt_latex(final))))
            cur = final
    if not sol.steps:
        return None
    sol.answer, sol.answer_latex = fmt(final), fmt_latex(final)
    sol.verified = all(s.verified for s in sol.steps) and _same(typed, final)
    return sol


def reduce_sides_step(text, eq):
    """A step turning both sides of an equation in i alone into a + bi, or None if they already are."""
    left, right = normalize(text).split("=", 1)
    with i_as_unit(False):
        typed = sp.Eq(parse(left, evaluate=False), parse(right, evaluate=False), evaluate=False)
    if typed.free_symbols != {_I} or typed.atoms(sp.exp) or any(p.base == sp.E for p in typed.atoms(sp.Pow)):
        return None
    lhs, rhs = _value(typed.lhs), _value(typed.rhs)
    if lhs == typed.lhs.xreplace({_I: sp.I}) and rhs == typed.rhs.xreplace({_I: sp.I}):
        return None
    return make_step("expand", "Multiply out each side and use i² = −1, so both sides are written as a + bi.",
                     typed, sp.Eq(lhs, rhs, evaluate=False), _same(typed.lhs, lhs) and _same(typed.rhs, rhs))
