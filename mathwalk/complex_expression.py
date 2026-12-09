from __future__ import annotations

import sympy as sp

from .models import Solution, fmt, fmt_latex, make_step
from .parser import i_as_unit, normalize, parse

_I = sp.Symbol("i")


def _value(e):
    return sp.expand_complex(e.xreplace({_I: sp.I}))


def _same(a, b):
    return abs(complex(sp.N(_value(a))) - complex(sp.N(_value(b)))) < 1e-9


def _ratio(top, bottom):
    return sp.Mul(top, sp.Pow(bottom, -1, evaluate=False), evaluate=False)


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
        conj = bottom.xreplace({_I: -_I})
        nxt = _ratio(sp.Mul(top, conj, evaluate=False), sp.Mul(bottom, conj, evaluate=False))
        sol.steps.append(make_step("conjugate", "Multiply the top and the bottom by the conjugate of the bottom, "
                                   "so the bottom has no i left.", cur, nxt, _same(cur, nxt)))
        cur = nxt
        nxt = _ratio(sp.expand(top * conj), sp.expand(bottom * conj))
        sol.steps.append(make_step("expand", "Expand the top and the bottom.", cur, nxt, _same(cur, nxt)))
        cur = nxt
        parts = sp.expand_complex(_value(cur))
        sol.steps.append(make_step("simplify", "Use i² = −1, then divide each part by the bottom.", cur, parts, _same(cur, parts)))
        cur = parts
    else:
        nxt = sp.expand(cur)
        if nxt != cur:
            sol.steps.append(make_step("expand", "Expand brackets and multiply out.", cur, nxt, _same(cur, nxt)))
            cur = nxt
        if cur.has(_I) and sp.Poly(cur, _I).degree() > 1:
            sol.steps.append(make_step("simplify", "Use i² = −1, then add the real parts and the imaginary parts.",
                                       cur, final, _same(cur, final)))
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
