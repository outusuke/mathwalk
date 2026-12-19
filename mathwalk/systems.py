"""2x2 linear systems: substitution (a variable has coefficient +-1) or elimination; Cramer's rule as an alternative."""
from __future__ import annotations

import re
import sympy as sp
from . import verify as V
from sympy import Rational as Q

from .models import Solution, Step, fmt, fmt_latex, sub, plain_to_latex
from .parser import parse_equation
from . import walks
from .linear import isolate_walk, solve_for_walk
from .teach import linear_solve_subs, plug_in_subs, isolate_subs


def split_system(text: str):
    """Split on top-level ',' ';' newline or the word 'and' (not inside brackets)."""
    parts, depth, cur = [], 0, ""
    for ch in re.sub(r"\s+and\s+", ";", text):
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch in ",;\n" and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _sys(eqs, latex=False):
    if latex:
        return r"\begin{cases}" + r" \\ ".join(fmt_latex(e) for e in eqs) + r"\end{cases}"
    return "   ;   ".join(fmt(e) for e in eqs)


def _step(rule, why, before, after, ok=False, substeps=None, walk=None):
    f = lambda o, lt: (_sys(o, lt) if isinstance(o, list) else ((plain_to_latex(o) if lt else o) if isinstance(o, str) else (fmt_latex(o) if lt else fmt(o))))
    return Step(rule, why, f(before, False), f(after, False), f(before, True), f(after, True), ok, substeps or [], walk=walk or [])


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


def _bezout_subs(eqs, syms, found, n):
    degs = [sp.Poly(sp.expand(e.lhs - e.rhs), *syms).total_degree() for e in eqs]
    return [sub(f"Two equations of degree {degs[0]} and {degs[1]} can cross in at most {degs[0]} × {degs[1]} = {degs[0] * degs[1]} points.",
                rf"{degs[0]}\cdot {degs[1]} = {degs[0] * degs[1]}"),
            sub(f"We found {found} different solution{'s' if found != 1 else ''}"
                + (f", and one of them counts twice because the line only touches the curve." if n and n > found else ".")
                + " Nothing is missing.")]


def _solve_abs_system(eqs, syms, bars, problem) -> Solution:
    """|a| = a or -a: solve the system for each sign choice and keep the answers that fit the sign they assumed."""
    from itertools import product
    sol = Solution(problem=problem, type="system_abs_cases", detailed=False)
    found, notes = [], []
    for signs in product((1, -1), repeat=len(bars)):
        swap = {b: sg * b.args[0] for b, sg in zip(bars, signs)}
        case = [sp.Eq(e.lhs.xreplace(swap), e.rhs.xreplace(swap), evaluate=False) for e in eqs]
        label = ", ".join(f"{fmt(b.args[0])} {'>=' if sg == 1 else '<'} 0" for b, sg in zip(bars, signs))
        try:
            res = sp.solve([c.lhs - c.rhs for c in case], syms, dict=True)
        except (NotImplementedError, sp.PolynomialError, ValueError) as exc:
            raise NotImplementedError from exc      # engine turns this into "beyond what the solver can do yet"
        for d in res:
            if set(d) != set(syms) or not all(v.is_real for v in d.values()):
                if set(d) != set(syms):
                    raise NotImplementedError
                continue
            fits = all((sg * b.args[0]).subs(d).is_nonnegative if sg == 1 else (b.args[0]).subs(d).is_negative
                       for b, sg in zip(bars, signs))
            notes.append(sub(f"If {label}: " + ", ".join(f"{fmt(k)} = {fmt(v)}" for k, v in d.items()) + (" (fits)" if fits else " (does not fit, so it is dropped)")))
            if fits and d not in found:
                found.append(d)
    found.sort(key=lambda d: [float(sp.N(d[v])) for v in syms])
    txt = "   or   ".join(", ".join(f"{fmt(k)} = {fmt(d[k])}" for k in syms) for d in found) or "No solution"
    sat = all(sp.simplify((e.lhs - e.rhs).subs(d)) == 0 for d in found for e in eqs)
    st = _step("abs_cases", "Replace each |...| by the inside or its negative (one case per sign), solve each case, "
               "and keep only the answers that fit their case.", eqs, txt, False, substeps=notes)
    st.check = V.sampled(sat)
    sol.steps.append(st)
    sol.answer = sol.answer_latex = txt
    sol.verified = False
    return sol


def solve_system(texts, problem, var_hint=None) -> Solution:
    eqs = [parse_equation(t) for t in texts]
    syms = sorted(set().union(*[e.free_symbols for e in eqs]), key=lambda s: s.name)
    sol = Solution(problem=problem, type="linear_system")
    try:
        linear = len(syms) == 2 and len(eqs) == 2 and all(
            sp.Poly(sp.expand(e.lhs - e.rhs), *syms).total_degree() <= 1 for e in eqs)
    except sp.PolynomialError:
        linear = False
    if not linear:
        bars = sorted(set().union(*[(e.lhs - e.rhs).atoms(sp.Abs) for e in eqs]), key=fmt)
        if bars:
            return _solve_abs_system(eqs, syms, bars, problem)
        res = sp.solve([e.lhs - e.rhs for e in eqs], syms, dict=True)
        sol.type, sol.detailed = "system_generic", False
        txt = "   or   ".join(", ".join(f"{fmt(k)} = {fmt(v)}" for k, v in d.items()) for d in res) or "No solution"
        sat = all(sp.simplify((e.lhs - e.rhs).subs(d)) == 0 for d in res for e in eqs)
        done, n = V.system_complete([e.lhs - e.rhs for e in eqs], syms, res)
        if not done:
            done, n = V.linear_system_complete([e.lhs - e.rhs for e in eqs], syms, res)
        from .nonlinear_system import substitution_steps
        detailed = substitution_steps(eqs, syms, res)
        if detailed:
            sol.type, sol.detailed = "nonlinear_system", True
            sol.steps.extend(detailed)
            if not all(v.is_real for d in res for v in d.values()):
                sol.alt_forms.append("Real solutions only: none. The line and the curve never meet; the answer above is complex (non-real).")
        else:
            sol.steps.append(_step("solve_with_cas", "No detailed steps for this kind of system yet; solved by computer algebra.", eqs, txt, sat))
        linear_family = isinstance(n, str)
        runs = None if done else V.system_scan([e.lhs - e.rhs for e in eqs], syms, res)
        if runs is False:
            raise NotImplementedError("the answer found by the algebra misses a real solution")
        if runs and sat:
            st = _step("check_completeness", "Look for other real solutions by searching numerically from many starting points.",
                       f"found {len(res)} different solutions", f"{runs} searches found nothing new", False)
            st.check = V.sampled(True)
            sol.steps.append(st)
            sol.answer = sol.answer_latex = txt
            return sol
        sol.steps.append(_step("check_completeness",
                               "A linear system has one solution family; its size is fixed by the rank of the equations."
                               if linear_family else
                               "No solution is missing if the number of solutions counted with multiplicity "
                               "equals the number of different solutions found.",
                               f"found {len(res)} different solutions",
                               n if linear_family else
                               "counted with multiplicity: " + ("not decided" if n is None else str(n)), sat and done,
                               substeps=_bezout_subs(eqs, syms, len(res), n) if sol.type == "nonlinear_system" and done else None))
        sol.verified = sat and done
        sol.answer = sol.answer_latex = txt
        return sol

    sol, default, offer = _solve_linear_system(eqs, syms, problem)
    if offer:
        for key, title in SYSTEM_METHODS:
            alt = sol if key == default else _solve_linear_system(eqs, syms, problem, key)[0]
            sol.methods.append({"key": key, "title": title, "default": key == default, "steps": alt.steps,
                                "answer": alt.answer, "answer_latex": alt.answer_latex, "check": alt.check})
    return sol


SYSTEM_METHODS = (("substitution", "By substitution"), ("elimination", "By elimination"), ("cramer", "Using Cramer's rule"))


def _solve_linear_system(eqs, syms, problem, method=None):
    sol = Solution(problem=problem, type="linear_system")
    x, y = syms
    truth = sp.linsolve([e.lhs - e.rhs for e in eqs], [x, y])
    tv = None if truth == sp.S.EmptySet or len(next(iter(truth)).free_symbols) else next(iter(truth))
    ok_val = lambda e: tv is None or sp.simplify(e.lhs.subs({x: tv[0], y: tv[1]}) - e.rhs.subs({x: tv[0], y: tv[1]})) == 0

    (a1, b1), (a2, b2) = [(sp.expand(e.lhs - e.rhs).coeff(x), sp.expand(e.lhs - e.rhs).coeff(y)) for e in eqs]
    c1, c2 = [-(sp.expand(e.lhs - e.rhs).subs({x: 0, y: 0})) for e in eqs]
    std = [_eq(a1 * x + b1 * y, c1), _eq(a2 * x + b2 * y, c2)]
    cur = eqs
    if [fmt(e) for e in std] != [fmt(e) for e in eqs]:
        sol.steps.append(_step("standard_form", "Write each equation as ax + by = c.", eqs, std, V.lin_equiv(eqs, std, syms)))
    D = a1 * b2 - a2 * b1

    cands = [(i, v, cf) for i, (cx, cy) in enumerate([(a1, b1), (a2, b2)]) for v, cf in ((x, cx), (y, cy)) if cf != 0]
    unit = [(i, v) for i, v, cf in cands if abs(cf) == 1]
    default = "substitution" if D != 0 and unit else "elimination"
    offer = D != 0 and len(cands) == 4
    method = method or default
    if method == "substitution":
        i, v = unit[0] if unit else min(cands, key=lambda t: abs(t[2]))[:2]
        u = y if v == x else x
        ai, bi, ci = (a1, b1, c1) if i == 0 else (a2, b2, c2)
        cv, cu = (ai, bi) if v == x else (bi, ai)
        expr = (ci - cu * u) / cv
        sol.steps.append(_step("isolate_variable", f"Solve equation {i+1} for {fmt(v)} (its coefficient is {fmt(cv)}, so no fractions appear)." if abs(cv) == 1
                               else f"Solve equation {i+1} for {fmt(v)}.",
                               std[i], _eq(v, expr), V.lin_equiv([std[i]], [_eq(v, expr)], syms),
                               substeps=isolate_subs(std[i], v, expr, i + 1),
                               walk=solve_for_walk(std[i], v, expr, f"Solve equation {i+1} for {fmt(v)}.")))
        aj, bj, cj = (a2, b2, c2) if i == 0 else (a1, b1, c1)
        cvj, cuj = (aj, bj) if v == x else (bj, aj)
        subd = _eq(cvj * expr + cuj * u, cj)
        sol.steps.append(_step("substitute", f"Substitute {fmt(v)} = {fmt(expr)} into equation {2-i}. Now there is only one unknown, {fmt(u)}.",
                               std[1 - i], subd,
                               V.lin_equiv([std[i], std[1 - i]], [_eq(v, expr), subd], syms),
                               walk=walks.sys_sub_walk(v, expr, std[1 - i], subd)))
        simp = _eq(sp.expand(subd.lhs), subd.rhs)
        if fmt(simp) != fmt(subd):
            sol.steps.append(_step("expand_combine", "Expand the brackets and combine like terms.", subd, simp,
                                   V.lin_equiv([subd], [simp], syms)))
        uval = sp.solve(sp.Eq(subd.lhs, subd.rhs), u)[0]
        sol.steps.append(_step("solve_one_variable", f"Solve for {fmt(u)}.", simp, _eq(u, uval),
                               V.lin_equiv([simp], [_eq(u, uval)], syms) and (tv is None or uval == (tv[0] if u == x else tv[1])),
                               substeps=linear_solve_subs(simp, u), walk=isolate_walk(simp, u, f"Solve for {fmt(u)}.")))
        vval = sp.simplify(expr.subs(u, uval))
        sol.steps.append(_step("back_substitute", f"Put {fmt(u)} = {fmt(uval)} back into {fmt(v)} = {fmt(expr)}.",
                               _eq(v, expr.subs(u, sp.UnevaluatedExpr(uval))), _eq(v, vval),
                               V.lin_equiv([_eq(v, expr.subs(u, sp.UnevaluatedExpr(uval)))], [_eq(v, vval)], syms)
                               and (tv is None or vval == (tv[0] if v == x else tv[1])),
                               substeps=plug_in_subs(v, expr, u, uval, vval), walk=walks.back_sub_walk(v, expr, u, uval, vval)))
    elif method == "cramer":
        _cramer_steps(sol, std, (a1, b1, c1), (a2, b2, c2), x, y, syms, tv)
    else:
        # elimination: remove the variable that appears in both equations
        e_var, o_var = (x, y) if a1 != 0 and a2 != 0 else (y, x)
        ea, eb = (a1, a2) if e_var == x else (b1, b2)
        if ea == 0 or eb == 0:      # each equation has a single, different variable
            sx = _eq(x, c1 / a1 if a1 else c2 / a2); sy = _eq(y, c2 / b2 if b2 else c1 / b1)
            sol.steps.append(_step("solve_each", "Each equation contains only one variable, so solve them separately.", std, [sx, sy], V.lin_equiv(std, [sx, sy], syms)))
        else:
            L = sp.ilcm(abs(ea), abs(eb)) if ea.is_Integer and eb.is_Integer else abs(ea * eb)
            m1, m2 = L / ea, -L / eb
            s1 = _eq(sp.expand(m1 * std[0].lhs), m1 * c1); s2 = _eq(sp.expand(m2 * std[1].lhs), m2 * c2)
            sol.steps.append(_step("scale_equations",
                                   f"Multiply equation 1 by {fmt(m1)} and equation 2 by {fmt(m2)} so the {fmt(e_var)}-terms become opposites.",
                                   std, [s1, s2], V.lin_equiv(std, [s1, s2], syms),
                                   walk=walks.sys_scale_walk(std, m1, m2, [s1, s2],
                                        f"Multiply equation 1 by {fmt(m1)} and equation 2 by {fmt(m2)} so the {fmt(e_var)}-terms become opposites.")))
            osum_coef = sp.simplify(m1 * (b1 if e_var == x else a1) + m2 * (b2 if e_var == x else a2))
            rhs = m1 * c1 + m2 * c2
            if osum_coef == 0:
                sol.steps.append(_step("add_equations", "Add the equations. Both unknowns cancel.", [s1, s2], _eq(0, rhs),
                                       V.lin_implies([s1, s2], [_eq(0, rhs)], syms)))
                if rhs == 0:
                    sol.steps.append(_step("conclude", "0 = 0 is always true: the two equations describe the same line, so there are infinitely many solutions.",
                                           _eq(0, rhs), "infinitely many solutions",
                                           truth != sp.S.EmptySet and bool(next(iter(truth)).free_symbols)))
                    msg = f"Infinitely many solutions (every point on {fmt(std[0])})"
                else:
                    sol.steps.append(_step("conclude", f"{fmt(0)} = {fmt(rhs)} is false: the lines are parallel, so there is no solution.",
                                           _eq(0, rhs), "no solution", truth == sp.S.EmptySet))
                    msg = "No solution"
                sol.answer = sol.answer_latex = msg
                sol.verified = (truth == sp.S.EmptySet) == (rhs != 0)
                return sol, default, offer
            added = _eq(osum_coef * o_var, rhs)
            sol.steps.append(_step("add_equations", f"Add the two equations; the {fmt(e_var)}-terms cancel.", [s1, s2], added, V.lin_implies([s1, s2], [added], syms),
                                   walk=walks.sys_add_walk(s1, s2, added, e_var)))
            oval = rhs / osum_coef
            sol.steps.append(_step("solve_one_variable", f"Divide by {fmt(osum_coef)} to find {fmt(o_var)}.", added, _eq(o_var, oval),
                                   V.lin_equiv([added], [_eq(o_var, oval)], syms)
                                   and (tv is None or oval == (tv[0] if o_var == x else tv[1])),
                                   substeps=linear_solve_subs(added, o_var),
                                   walk=isolate_walk(added, o_var, f"Divide by {fmt(osum_coef)} to find {fmt(o_var)}.")))
            ai, bi = (a1, b1)
            ei = a1 if e_var == x else b1
            oi = b1 if e_var == x else a1
            back = _eq(ei * e_var + oi * oval, c1)
            sol.steps.append(_step("back_substitute", f"Substitute {fmt(o_var)} = {fmt(oval)} into equation 1.", std[0], back,
                                   V.lin_equiv([_eq(o_var, oval), std[0]], [_eq(o_var, oval), back], syms),
                                   substeps=[sub(f"We know {fmt(o_var)} = {fmt(oval)}. Replace {fmt(o_var)} by ({fmt(oval)}) in equation 1 "
                                                f"(either equation works; we pick the first).", fmt_latex(back))],
                                   walk=walks.back_sub_eq_walk(std[0], o_var, oval, back)))
            eval_ = sp.simplify((c1 - oi * oval) / ei)
            sol.steps.append(_step("solve_one_variable", f"Solve for {fmt(e_var)}.", back, _eq(e_var, eval_),
                                   V.lin_equiv([back], [_eq(e_var, eval_)], syms)
                                   and (tv is None or eval_ == (tv[0] if e_var == x else tv[1])),
                                   substeps=linear_solve_subs(back, e_var), walk=isolate_walk(back, e_var, f"Solve for {fmt(e_var)}.")))

    if tv is not None:
        sx, sy = tv
        chk = [f"{fmt(e)}:  {fmt(e.lhs.subs({x: sx, y: sy}))} = {fmt(e.rhs.subs({x: sx, y: sy}))} ✓" for e in std]
        sol.steps.append(_step("check", "Check the answer in both original equations.", std, "   and   ".join(chk), all(ok_val(e) for e in eqs),
                               walk=walks.sys_check_walk(std, sx, sy, x, y)))
        sol.answer = f"{fmt(x)} = {fmt(sx)},  {fmt(y)} = {fmt(sy)}"
        sol.answer_latex = rf"{fmt_latex(x)} = {fmt_latex(sx)},\; {fmt_latex(y)} = {fmt_latex(sy)}"
        sol.alt_forms = [f"Point: ({fmt(sx)}, {fmt(sy)})"]
    sol.verified = all(s.verified for s in sol.steps)
    return sol, default, offer


def _cramer_steps(sol, std, r1, r2, x, y, syms, tv):
    (a1, b1, c1), (a2, b2, c2) = r1, r2
    par = lambda v: rf"\left({sp.latex(v)}\right)" if v < 0 else sp.latex(v)
    txt = lambda v: f"({fmt(v)})" if v < 0 else fmt(v)
    tables = [("D", "Cramer's rule: first the determinant D of the coefficients.", (a1, b1, a2, b2)),
              ("D_x", "Now Dx: replace the x column of D by the constants.", (c1, b1, c2, b2)),
              ("D_y", "Now Dy: replace the y column of D by the constants.", (a1, c1, a2, c2))]
    vals = {}
    for name, why, (p, q, r, t) in tables:
        val = vals[name] = sp.simplify(p * t - q * r)
        plain = name.replace("_", "")
        tex = (rf"{name} = \begin{{vmatrix}} {sp.latex(p)} & {sp.latex(q)} \\ {sp.latex(r)} & {sp.latex(t)} \end{{vmatrix}}"
               rf" = {par(p)}\cdot{par(t)} - {par(q)}\cdot{par(r)} = {sp.latex(val)}")
        before = (fmt(std[0]) + "   ;   " + fmt(std[1]), _sys(std, True)) if name == "D" else (f"D = {fmt(vals['D'])}", f"D = {sp.latex(vals['D'])}")
        sol.steps.append(Step("cramer_" + plain.lower(), why, before[0], f"{plain} = {txt(p)}·{txt(t)} − {txt(q)}·{txt(r)} = {fmt(val)}",
                              before[1], tex, val == sp.Matrix([[p, q], [r, t]]).det(),
                              [sub("Determinant of a 2×2 table: top-left × bottom-right − top-right × bottom-left.")],
                              walk=walks.cramer_det_walk(name, p, q, r, t, val)))
    sx, sy = vals["D_x"] / vals["D"], vals["D_y"] / vals["D"]
    sols = [_eq(x, sx), _eq(y, sy)]
    ok = V.lin_equiv(std, sols, syms) and (tv is None or (sx, sy) == tuple(tv))
    sol.steps.append(_step("cramer_solve", "Divide: x = Dx / D and y = Dy / D (D is not 0, so there is exactly one solution).",
                           f"D = {fmt(vals['D'])},  Dx = {fmt(vals['D_x'])},  Dy = {fmt(vals['D_y'])}", sols, ok,
                           substeps=[sub(f"x = Dx / D = {fmt(vals['D_x'])}/{txt(vals['D'])} = {fmt(sx)}"),
                                     sub(f"y = Dy / D = {fmt(vals['D_y'])}/{txt(vals['D'])} = {fmt(sy)}")],
                           walk=walks.cramer_solve_walk(vals["D"], vals["D_x"], vals["D_y"], x, y, sx, sy)))
