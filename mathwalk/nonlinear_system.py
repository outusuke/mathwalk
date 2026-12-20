from __future__ import annotations

import sympy as sp

from . import verify as V
from .errors import SOFT_ERRORS
from . import walks
from .linear import solve_for_walk
from .models import fmt, fmt_latex, sub
from .teach import expand_subs, plug_in_subs, poly_solve_subs


def _paren(e) -> str:
    return r"\left(" + sp.latex(e) + r"\right)"


def _is_line(e, syms) -> bool:
    return sp.Poly(sp.expand(e.lhs - e.rhs), *syms).total_degree() <= 1


def _pairs_match(mine, res, syms) -> bool:
    theirs = [tuple(d[s] for s in syms) for d in res if all(s in d for s in syms)]
    if len(mine) != len(theirs):
        return False
    left = list(theirs)
    for m in mine:
        hit = next((t for t in left if all(sp.simplify(a - b) == 0 for a, b in zip(m, t))), None)
        if hit is None:
            return False
        left.remove(hit)
    return True


def _check_subs(eqs, pairs, syms):
    out = []
    for pair in pairs:
        name = ", ".join(f"{fmt(s)} = {fmt(v)}" for s, v in zip(syms, pair))
        sub_map = dict(zip(syms, pair))
        for i, e in enumerate(eqs, 1):
            shown = {s: _paren(v) for s, v in sub_map.items()}
            lv, rv = sp.simplify(e.lhs.subs(sub_map)), sp.simplify(e.rhs.subs(sub_map))
            out.append(sub(f"Try {name} in equation {i}: work out each side.",
                           rf"{sp.latex(e.lhs, symbol_names=shown)} = {sp.latex(lv)}"
                           + (rf"\;\checkmark" if sp.simplify(lv - rv) == 0 else rf"\neq {sp.latex(rv)}\;\times")))
        out.append(sub(f"Both equations work for {name}, so it is a solution ✓."))
    return out


def substitution_steps(eqs, syms, res):
    from .systems import _step, _eq
    try:
        if len(syms) != 2 or len(eqs) != 2:
            return None
        lines = [i for i, e in enumerate(eqs) if _is_line(e, syms)]
        if len(lines) != 1:
            return None
        li = lines[0]
        line, curve = eqs[li], eqs[1 - li]
        poly = sp.Poly(sp.expand(curve.lhs - curve.rhs), *syms)
        if poly.total_degree() != 2:
            return None
        lin = sp.expand(line.lhs - line.rhs)
        cands = [s for s in syms if lin.coeff(s) != 0]
        if not cands:
            return None
        v = min(cands, key=lambda s: (abs(lin.coeff(s)) != 1, [t.name for t in syms].index(s.name)))
        u = next(s for s in syms if s != v)
        coef = lin.coeff(v)
        expr = sp.expand(-(lin - coef * v) / coef)
        if not sp.simplify(sp.expand(lin - coef * (v - expr))) == 0:
            return None
        g = sp.expand((curve.lhs - curve.rhs).subs(v, expr))
        if sp.Poly(g, u).degree() not in (1, 2):
            return None
        eq_u = _eq(g, 0)
        roots = sp.roots(sp.Poly(g, u), multiple=False)
        if not roots:
            return None
        uroots = sorted(roots, key=lambda r: (float(sp.re(sp.N(r))), float(sp.im(sp.N(r)))))
        pairs_u = [(r, sp.simplify(expr.subs(u, r))) for r in uroots]
        mine = [tuple(r if s == u else w for s in syms) for r, w in pairs_u]
        if not _pairs_match(mine, res, syms):
            return None

        steps = []
        iso_why = (f"Get {fmt(v)} alone in the straight-line equation (equation {li + 1}). "
                   f"A line is easy to rearrange, and it lets us write {fmt(v)} using only {fmt(u)}.")
        iso_subs = [sub("When one equation is a straight line and the other has squares, use substitution: "
                        f"rewrite the line as {fmt(v)} = (something with {fmt(u)}).", fmt_latex(line)),
                    sub(f"Move every term except {fmt(v)} to the other side (opposite operation on both sides).",
                        fmt_latex(_eq(coef * v, sp.expand(-(lin - coef * v)))))]
        if coef != 1:
            iso_subs.append(sub(f"Divide both sides by {fmt(coef)} so {fmt(v)} is alone.", fmt_latex(_eq(v, expr))))
        iso_subs.append(sub(f"Keep this formula: wherever {fmt(v)} appears, it can be replaced by {fmt(expr)}.", fmt_latex(_eq(v, expr))))
        ok = sp.simplify(sp.expand(lin) - coef * (v - expr)) == 0
        steps.append(_step("isolate_variable", iso_why, line, _eq(v, expr), ok, substeps=iso_subs,
                           walk=solve_for_walk(line, v, expr, f"Get {fmt(v)} alone.")))

        shown = {v: _paren(expr)}
        replaced = curve.lhs.subs(v, expr)
        sub_subs = [sub(f"The other equation is {fmt(curve)}. Replace every {fmt(v)} by ({fmt(expr)}); this is allowed because the line says they are equal.",
                        rf"{sp.latex(curve.lhs, symbol_names=shown)} = {sp.latex(curve.rhs)}")]
        sub_subs += expand_subs(replaced, sp.expand(replaced))
        sub_subs.append(sub("Move everything to the left so the right side is 0. Now only one unknown is left.", fmt_latex(eq_u)))
        ok2 = sp.expand(sp.expand(replaced - curve.rhs) - g) == 0
        steps.append(_step("substitute", f"Substitute {fmt(v)} = {fmt(expr)} into the other equation.", curve, eq_u, ok2, substeps=sub_subs,
                           walk=walks.sys_sub_walk(v, expr, curve, eq_u)))

        ok3 = V.roots_are(eq_u, uroots, u)
        steps.append(_step("solve_one_variable", f"Solve for {fmt(u)}.", eq_u,
                           "   or   ".join(f"{fmt(u)} = {fmt(r)}" for r in uroots), ok3, substeps=poly_solve_subs(eq_u, u),
                           walk=walks.roots_walk(eq_u, u, uroots)))

        back = []
        for r, w in pairs_u:
            back.append(sub(f"For {fmt(u)} = {fmt(r)}:"))
            back += plug_in_subs(v, expr, u, r, w)
        if any(not r.is_real for r in uroots):
            back.append(sub("Because D was negative, these values are complex (they contain i). "
                            "There is no point in the ordinary x-y plane where the line meets the curve."))
        if len(uroots) == 1:
            back.append(sub(f"There is only one value of {fmt(u)}, so the line just touches the curve in one point."))
        ok4 = all(sp.simplify(w - expr.subs(u, r)) == 0 for r, w in pairs_u)
        steps.append(_step("back_substitute", f"Use {fmt(v)} = {fmt(expr)} to find {fmt(v)} for each {fmt(u)}.",
                           "   or   ".join(f"{fmt(u)} = {fmt(r)}" for r in uroots),
                           "   or   ".join(", ".join(f"{fmt(s)} = {fmt(val)}" for s, val in zip(syms, m)) for m in mine),
                           ok4, substeps=back,
                           walk=[f for r, w in pairs_u for f in walks.back_sub_walk(v, expr, u, r, w)]))

        sat = all(sp.simplify((e.lhs - e.rhs).subs(dict(zip(syms, m)))) == 0 for m in mine for e in eqs)
        steps.append(_step("check", "Check each pair in BOTH original equations.", eqs,
                           "   or   ".join(", ".join(f"{fmt(s)} = {fmt(val)}" for s, val in zip(syms, m)) + " ✓" for m in mine),
                           sat, substeps=_check_subs(eqs, mine, syms), walk=walks.pair_check_walk(eqs, syms, mine)))
        return steps
    except SOFT_ERRORS + (TypeError, ValueError, StopIteration):
        return None
