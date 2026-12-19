"""Second methods for trig equations: divide by cos for a·sin + b·cos = 0, and factor a polynomial in sin, cos or tan."""
from __future__ import annotations

import sympy as sp

from . import verify as V
from .models import Solution, fmt, make_step, sub
from .walks import zero_product_walk


def _attach(sol, first_title, alt, alt_title):
    if alt is None or not alt.verified or alt.alt_forms != sol.alt_forms:
        return
    for key, title, done in (("first", first_title, sol), ("second", alt_title, alt)):
        done.finalize()
        sol.methods.append({"key": key, "title": title, "default": done is sol, "steps": done.steps,
                            "answer": done.answer, "answer_latex": done.answer_latex, "check": done.check})


def add_tan_method(sol, eq, x, problem, a, b, arg):
    from .transcendental import _eq, solve_trig
    c = -b / a
    s_, c_, t_ = sp.sin(arg), sp.cos(arg), sp.tan(arg)
    f = sp.expand(eq.lhs - eq.rhs)
    inner = solve_trig(_eq(t_, c), x, problem)
    if inner is None:
        return
    moved = _eq(a * s_, -b * c_)
    alt = Solution(problem=problem, type="trig_equation")
    alt.steps = [] if fmt(eq) == fmt(moved) else [
        make_step("move_terms", "Put the sine on one side and the cosine on the other.", eq, moved,
                  sp.simplify(moved.lhs - moved.rhs - f) == 0)]
    alt.steps += [
        make_step("check_cos_zero",
                  f"Dividing by cos({fmt(arg)}) is only allowed if it is never 0 here. If cos({fmt(arg)}) = 0 then sin({fmt(arg)}) = ±1, "
                  f"and the equation would say {fmt(a)} = 0, which is false. So cos({fmt(arg)}) = 0 is never a solution.",
                  f"cos({fmt(arg)}) = 0", "not a solution", a != 0),
        make_step("divide_by_cos", f"Divide both sides by {'' if a == 1 else fmt(a) + '·'}cos({fmt(arg)}); sine divided by cosine is tangent.", moved,
                  _eq(t_, c), sp.simplify(a * c_ * (t_ - c) - f) == 0,
                  substeps=[sub("sin θ / cos θ = tan θ.", r"\frac{\sin\theta}{\cos\theta} = \tan\theta")]),
    ] + inner.steps
    alt.answer, alt.answer_latex, alt.alt_forms, alt.check = inner.answer, inner.answer_latex, inner.alt_forms, inner.check
    alt.verified = inner.verified and all(st.verified for st in alt.steps)
    _attach(sol, "By combining into one sine", alt, "By dividing by cos")


def add_factoring_method(sol, eq, x, problem, g, u, t, roots):
    from .transcendental import _eq, solve_trig
    _, factors = sp.factor_list(g, u)
    lin = sorted(((sp.solve(fa, u)[0], fa) for fa, _m in factors if sp.degree(fa, u) == 1), key=lambda p: float(p[0]))
    if len(lin) != len(factors) or len(lin) < 2 or {r for r, _f in lin} != set(roots):
        return
    f = sp.expand(eq.lhs - eq.rhs)
    shown = sp.Mul(*[fa.subs(u, t) for _r, fa in lin], evaluate=False)
    cases = [_eq(fa.subs(u, t), 0) for _r, fa in lin]
    alt = Solution(problem=problem, type="trig_equation")
    alt.steps = [
        make_step("factor", f"Factor as if {fmt(t)} were an ordinary unknown.", eq, _eq(shown, 0),
                  sp.expand(sp.Mul(*[fa for _r, fa in lin]).subs(u, t) * sp.factor_list(g, u)[0] - f) == 0,
                  substeps=[sub(f"The expression is a polynomial in {fmt(t)}, so it factors like a polynomial.")]),
        make_step("zero_product", "If a product is 0, at least one factor is 0. Set each factor to 0.", _eq(shown, 0), cases,
                  {r for r, _f in lin} == set(roots), substeps=[sub("Zero-product rule: if A·B = 0 then A = 0 or B = 0.")],
                  walk=zero_product_walk(_eq(shown, 0), cases)),
    ]
    xs, ok, proved = [], True, True
    for case in cases:
        inner = solve_trig(case, x, fmt(case))
        if inner is None:
            return
        first = True
        for st in inner.steps:
            st.explain = (f"For {fmt(case.lhs)} = 0: " if first else "") + st.explain
            first = False
            alt.steps.append(st)
        ok, proved = ok and inner.verified and inner.check != "none", proved and inner.check == "exact"
        xs += getattr(inner, "_xs", [])
    if not xs:
        return
    alt._xs = xs
    alt.answer = "   or   ".join(f"{x} = {fmt(v)}" for v in xs) + "   (n = any integer)"
    alt.answer_latex = sol.answer_latex
    alt.alt_forms = sol.alt_forms
    if not (ok and proved):
        alt.check = V.sampled(ok)
    alt.verified = ok and all(st.verified for st in alt.steps) and alt.answer == sol.answer
    _attach(sol, f"By substitution (u = {fmt(t)})", alt, "By factoring")
