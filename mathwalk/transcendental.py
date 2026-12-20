"""Trigonometric (sin/cos/tan of a linear argument = number) and logarithmic equations."""
from __future__ import annotations

import sympy as sp
from .errors import SOFT_ERRORS

from .balance import balance
from .models import Solution, make_step, fmt, fmt_latex, sub, Ratio
from .advanced import _inner
from .linear import isolate_walk
from .walks import approx_check_walk, combine_logs_walk, domain_walk, exponentiate_walk, keep_walk, let_walk, roots_walk
from .walkthrough import balance_walk, paren
from .inequality import set_ineq_text
from . import trig_walks as TW
from . import verify as V
from .teach import check_subs, expand_subs, poly_solve_subs

R = sp.S.Reals
n = sp.Symbol("n", integer=True)
theta = sp.Dummy("theta")   # placeholder for the angle inside sin/cos/tan


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


# ---------------------------------------------------------------- trig ----
def _split_trig(eq, x):
    """-> (coef, trigfn, arg, rhs) for  coef*trig(arg) = rhs, or None."""
    f = sp.expand(eq.lhs - eq.rhs)
    trigs = [t for t in f.atoms(sp.sin, sp.cos, sp.tan) if t.has(x)]
    if len(trigs) != 1:
        return None
    t = trigs[0]
    s_ = sp.Dummy("s")
    g = sp.expand(f.subs(t, s_))
    try:
        pg = sp.Poly(g, s_)
    except sp.PolynomialError:
        return None
    if pg.degree() != 1:
        return None
    coef, rest = pg.all_coeffs()
    if coef == 0 or coef.has(x) or rest.has(x):
        return None
    try:
        a, b = sp.Poly(t.args[0], x).all_coeffs() if sp.degree(t.args[0], x) == 1 else (None, None)
    except sp.PolynomialError:
        return None
    if a is None:
        return None
    return coef, type(t), t.args[0], sp.nsimplify(-rest / coef), a, b


def solve_trig(eq, x, problem):
    parts = _split_trig(eq, x)
    if parts is None:
        from .trig_identity import solve_trig_identity
        from .trig_equal import solve_trig_equal
        return _solve_trig_poly(eq, x, problem) or _solve_sin_cos(eq, x, problem) or solve_trig_identity(eq, x, problem) or solve_trig_equal(eq, x, problem)
    coef, fn, arg, c, a, b = parts
    name = fn.__name__
    sol = Solution(problem=problem, type="trig_equation")
    t = fn(arg)
    cur = eq
    iso = _eq(t, c)
    if sp.simplify(sp.expand(eq.lhs - eq.rhs) - (t - c)) != 0 or fmt(cur) != fmt(iso):
        # lhs - rhs must be a nonzero multiple of (trig - c)
        iso_ok = coef != 0 and sp.simplify(sp.expand(eq.lhs - eq.rhs) - coef * (t - c)) == 0
        sol.steps.append(make_step("isolate_trig", f"Get {name}({fmt(arg)}) by itself.", cur, iso, iso_ok,
                                   walk=isolate_walk(cur, t, f"Get {name}({fmt(arg)}) by itself.") or None))
    if name != "tan" and (c > 1 or c < -1):
        sol.steps.append(make_step("out_of_range", f"{name} only takes values between −1 and 1, and {fmt(c)} is outside that range.",
                                   iso, "no solution", V.has_no_solution(iso, x, R),
                                   substeps=[sub(f"On the unit circle, {name} θ is a coordinate of a point on a circle of radius 1.")]))
        sol.answer = sol.answer_latex = "No solution"
        sol.verified = sp.solveset(eq, x, R) == sp.S.EmptySet
        return sol

    inv = {"sin": sp.asin, "cos": sp.acos, "tan": sp.atan}[name](c)
    th = sp.nsimplify(inv)
    deg = sp.simplify(th * 180 / sp.pi)
    nice = th.is_Rational or (sp.simplify(th / sp.pi).is_Rational)
    subs = [sub(f"The reference angle: {name}⁻¹({fmt(c)}) = {fmt(th)}" + (f"  (= {fmt(deg)}°)" if nice else "") + ".",
                rf"{name}^{{-1}}({fmt_latex(c)})={fmt_latex(th)}")]
    why_inv = f"Use the inverse function to find one angle: {fmt(arg)} = {name}⁻¹({fmt(c)})."
    base = _eq(fn(theta), c)
    sol.steps.append(make_step("inverse_trig", why_inv, iso, _eq(arg, th), V.satisfies(base, theta, th), substeps=subs,
                               walk=TW.inverse_walk(name, arg, c, th, iso, _eq(arg, th), why_inv), title="Inverse function"))
    # general solutions for the angle `arg`
    if name == "sin":
        fam = [th, sp.pi - th]; period = 2 * sp.pi
        why = "On the unit circle, sine takes each value at two angles per turn, so there is a second angle: π − θ."
    elif name == "cos":
        fam = [th, -th]; period = 2 * sp.pi
        why = "Cosine is the x-coordinate, which is the same above and below the x-axis, so there is a second angle: −θ."
    else:
        fam = [th]; period = sp.pi
        why = "Tangent repeats every π, so there is only one family of solutions."
    fam = list(dict.fromkeys(sp.simplify(f_) for f_ in fam))
    if len(fam) == 2 and sp.simplify(fam[0] - fam[1]) == 0:
        fam = fam[:1]
    if len(fam) == 2 and sp.simplify((fam[0] - fam[1]) / period).is_integer:
        fam = fam[:1]   # same family: the two angles differ by a whole number of periods
    if len(fam) > 1:
        both = fam
        sol.steps.append(make_step("second_angle", why, _eq(arg, th),
                                   [_eq(arg, f_) for f_ in fam], all(V.satisfies(base, theta, f_) for f_ in fam),
                                   substeps=[sub(why)],
                                   walk=TW.second_walk(name, arg, c, th, fam, _eq(arg, th),
                                                       [_eq(arg, f_) for f_ in fam], why), title="Second angle"))
    per_txt = "2π" if period == 2 * sp.pi else "π"
    gen = [period * n + f_ for f_ in fam]
    sol.steps.append(make_step("add_periods", f"{name} repeats every {per_txt}, so add {per_txt}·n (n = any integer) to every angle.",
                               [_eq(arg, f_) for f_ in fam],
                               [_eq(arg, g_) for g_ in gen],
                               V.periodic_members_ok(base, theta, fn, period, fam),
                               walk=TW.periods_walk(name, arg, c, fam, period, [_eq(arg, f_) for f_ in fam],
                                                    [_eq(arg, g_) for g_ in gen],
                                                    f"{name} repeats every {per_txt}, so add {per_txt}·n (n = any integer) to every angle."),
                               title="Add the periods"))
    xs = [sp.expand((g_ - b) / a) for g_ in gen]
    if not (a == 1 and b == 0):
        sol.steps.append(make_step("solve_for_x", (f"Solve each for x: {'subtract ' + fmt(b) if b > 0 else 'add ' + fmt(-b)}"
                                                    + (f", then divide by {fmt(a)}." if a != 1 else ".")) if b != 0 else f"Divide by {fmt(a)}.",
                                   [_eq(arg, g_) for g_ in gen],
                                   [_eq(x, v) for v in xs],
                                   a != 0 and all(sp.simplify(arg.subs(x, v) - g_) == 0 for v, g_ in zip(xs, gen))))
    # verification: every family member solves it, and in [0, 2π) we match solveset
    ok = True
    pts = []
    for v in xs:
        for k in range(-30, 31):
            val = v.subs(n, k)
            if abs(sp.N(eq.lhs.subs(x, val) - eq.rhs.subs(x, val))) > 1e-9:
                ok = False
            pts.append(float(sp.N(val)))
    lo, hi = 0.0, float(sp.N(2 * sp.pi))
    mine = sorted({round(p_, 6) for p_ in pts if lo - 1e-9 <= p_ < hi - 1e-9})
    ref_set = sp.solveset(_eq(eq.lhs, eq.rhs), x, sp.Interval.Ropen(0, 2 * sp.pi))
    try:
        ref = sorted({round(float(sp.N(v)), 6) for v in ref_set})
    except SOFT_ERRORS:
        ref = None
    ok = ok and ref is not None and mine == ref
    in_range = [r_ for r_ in mine]
    sol._xs = xs
    sol.answer = "   or   ".join(f"{x} = {fmt(v)}" for v in xs) + "   (n = any integer)"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(v)}" for v in xs) + r"\quad (n\in\mathbb{Z})"
    if in_range:
        sol.alt_forms = ["Between 0 and 2π: " + ", ".join(f"{r_:.4f}" for r_ in in_range)]
    if not (ok and V.trig_eq_proof(fn, c, fam)):     # the numeric scan must agree with the proof too
        sol.check = V.sampled(ok)
    sol.verified = all(s.verified for s in sol.steps)
    return sol


def _solve_sin_cos(eq, x, problem):
    """a·sin(θ) + b·cos(θ) = c with numbers a, b: one sine, R·sin(θ + φ) = c, then the single-function solver."""
    f = sp.expand(eq.lhs - eq.rhs)
    sins, coss = [t for t in f.atoms(sp.sin) if t.has(x)], [t for t in f.atoms(sp.cos) if t.has(x)]
    if len(sins) != 1 or len(coss) != 1 or any(t.has(x) for t in f.atoms(sp.tan)) or sins[0].args[0] != coss[0].args[0]:
        return None
    s_, c_ = sins[0], coss[0]
    arg = s_.args[0]
    a, b = f.coeff(s_), f.coeff(c_)
    rest = sp.expand(f - a * s_ - b * c_)
    if any(v.free_symbols or v.is_real is not True for v in (a, b, rest)) or a == 0 or b == 0:
        return None
    R, phi = sp.sqrt(sp.simplify(a ** 2 + b ** 2)), sp.atan2(b, a)
    one = _eq(R * sp.sin(arg + phi), -rest)
    sub_sol = solve_trig(one, x, problem)
    if sub_sol is None:
        return None
    ok = sp.simplify(sp.expand_trig(R * sp.sin(arg + phi) - (a * s_ + b * c_))) == 0
    sol = Solution(problem=problem, type="trig_equation")
    sol.steps = [make_step("combine_sin_cos",
                           f"Write {fmt(a)}·sin({fmt(arg)}) + ({fmt(b)})·cos({fmt(arg)}) as one sine, R·sin(θ + φ), "
                           f"with R = √({fmt(a)}² + {fmt(b)}²) = {fmt(R)} and φ = {fmt(phi)}.", eq, one, ok)] + sub_sol.steps
    sol.answer, sol.answer_latex, sol.alt_forms = sub_sol.answer, sub_sol.answer_latex, sub_sol.alt_forms
    sol.check = sub_sol.check
    sol.verified = all(st.verified for st in sol.steps)
    if rest == 0:
        from .trig_methods import add_tan_method
        add_tan_method(sol, eq, x, problem, a, b, arg)
    return sol


def _solve_trig_poly(eq, x, problem):
    """Polynomial in ONE trig value, e.g. 2sin(x)^2 - sin(x) - 1 = 0, via u = sin(x)."""
    f = sp.expand(eq.lhs - eq.rhs)
    trigs = [t for t in f.atoms(sp.sin, sp.cos, sp.tan) if t.has(x)]
    if len(trigs) != 1:
        return None
    t = trigs[0]
    name = type(t).__name__
    u = sp.Symbol("u")
    g = sp.expand(f.subs(t, u))
    if g.has(x):
        return None
    try:
        deg = sp.Poly(g, u).degree()
    except sp.PolynomialError:
        return None
    if deg < 2 or deg > 4:
        return None
    roots = sorted({sp.nsimplify(r_) for r_ in sp.solve(g, u) if r_.is_real}, key=lambda r_: float(r_))
    sol = Solution(problem=problem, type="trig_equation")
    sol.steps.append(make_step("substitute", f"Everything is a polynomial in {fmt(t)}, so let u = {fmt(t)}.",
                               eq, _eq(g, 0), sp.simplify(g.subs(u, t) - f) == 0,
                               substeps=[sub(f"Notice that {fmt(t)} appears like an ordinary unknown (squares and such of it). Give it a short name: u = {fmt(t)}.",
                                             rf"u = {sp.latex(t)}"),
                                         sub(f"Replace every {fmt(t)} by u. The equation becomes an ordinary polynomial in u.", fmt_latex(_eq(g, 0))),
                                         sub(f"Warning: u is just a stand-in for {fmt(t)}, so at the end we must go back to x.")],
                               walk=let_walk(fmt_latex(eq), u, t, fmt_latex(_eq(g, 0)))))
    u_ = sp.Symbol("u")
    shown = [_eq(u_, r_) for r_ in roots] if roots else "no real u"
    sol.steps.append(make_step("solve_for_u", "Solve this polynomial for u.",
                               _eq(sp.factor(g), 0), shown, V.roots_are(_eq(g, 0), roots, u, R),
                               substeps=poly_solve_subs(_eq(g, 0), u),
                               walk=roots_walk(_eq(g, 0), u, roots) if roots else None))
    if not roots:
        sol.steps.append(make_step("no_real_u", "The polynomial has no real roots, so there is no solution.",
                                   "no real u", "no solution", V.has_no_solution(_eq(g, 0), u, R)))
        sol.answer = sol.answer_latex = "No solution"
        sol.verified = sp.solveset(eq, x, R) == sp.S.EmptySet
        return sol
    xs_all, ok, proved = [], True, True
    for r_ in roots:
        sub_sol = solve_trig(_eq(t, r_), x, f"{fmt(t)} = {fmt(r_)}")
        if sub_sol is None:
            return None
        if name != "tan" and (r_ > 1 or r_ < -1):
            sol.steps.append(make_step("reject_u", f"u = {fmt(r_)} is rejected: {name} only takes values between −1 and 1.",
                                       _eq(t, r_), "no solution", V.exact_sign(r_ ** 2 - 1) == 1))
            continue
        first = True
        for st in sub_sol.steps:
            st.explain = (f"For u = {fmt(r_)}: " if first else "") + st.explain
            first = False
            sol.steps.append(st)
        ok = ok and sub_sol.check != "none" and sub_sol.verified
        proved = proved and sub_sol.check == "exact" and sub_sol.verified
        xs_all += getattr(sub_sol, "_xs", [])
    if not xs_all:
        sol.answer = sol.answer_latex = "No solution"
        sol.verified = ok and sp.solveset(eq, x, R) == sp.S.EmptySet
        return sol
    # verify numerically: every family member solves the original, and [0, 2π) matches solveset
    pts = []
    for v in xs_all:
        for k in range(-6, 7):
            val = v.subs(n, k)
            if abs(sp.N(eq.lhs.subs(x, val) - eq.rhs.subs(x, val))) > 1e-8:
                ok = False
            pts.append(float(sp.N(val)))
    mine = sorted({round(p_, 6) for p_ in pts if -1e-9 <= p_ < float(sp.N(2 * sp.pi)) - 1e-9})
    try:
        # reference: solve each  trig = r  separately (solveset misses roots on the whole polynomial)
        ref = sorted({round(float(sp.N(v)), 6)
                      for r_ in roots if name == "tan" or abs(r_) <= 1
                      for v in sp.solveset(_eq(t, r_), x, sp.Interval.Ropen(0, 2 * sp.pi))})
    except SOFT_ERRORS:
        ref = None
    ok = ok and ref is not None and mine == ref
    sol._xs = xs_all
    sol.answer = "   or   ".join(f"{x} = {fmt(v)}" for v in xs_all) + "   (n = any integer)"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(v)}" for v in xs_all) + r"\quad (n\in\mathbb{Z})"
    sol.alt_forms = ["Between 0 and 2π: " + ", ".join(f"{r_:.4f}" for r_ in mine)]
    if not (ok and proved):
        sol.check = V.sampled(ok)
    sol.verified = all(s_.verified for s_ in sol.steps)
    from .trig_methods import add_factoring_method
    add_factoring_method(sol, eq, x, problem, g, u, t, roots)
    return sol


# ----------------------------------------------------------------- log ----
def _log_terms(eq, x):
    """Split lhs-rhs into [(coef, arg)] natural-log terms and a constant; None if not that shape."""
    f = sp.expand(eq.lhs - eq.rhs)
    f = sp.expand_log(f, force=False)
    terms, const = [], sp.S.Zero
    for t in sp.Add.make_args(f):
        logs = [l for l in t.atoms(sp.log) if l.has(x)]
        if not logs:
            if t.has(x):
                return None
            const += t
            continue
        if len(logs) != 1:
            return None
        l = logs[0]
        c = sp.simplify(t / l)
        if c.has(x) or not c.is_Rational or l.args[0] == 1 or len(l.args) != 1:
            return None
        terms.append((c, l.args[0]))
    if not terms:
        # the logs cancelled each other, e.g. ln(x) + ln(2) = ln(2x)
        return ([], const) if not f.has(x) and any(l.has(x) for l in eq.atoms(sp.log)) else None
    return terms, const


def _domain(args, x):
    dom = R
    for a in args:
        dom = sp.Intersection(dom, sp.solveset(a > 0, x, R))
    return dom


def _identity_samples(eq, x, dom, holds) -> bool:
    pts = [t for t in (sp.Rational(1, 2), 1, 2, 3, 7, 20, -1, -3) if dom.contains(t) == sp.true]
    gaps = [abs(complex(sp.N(eq.lhs.subs(x, t) - eq.rhs.subs(x, t)))) < 1e-9 for t in pts]
    return bool(pts) and (all(gaps) if holds else not any(gaps))


def solve_log(eq, x, problem):
    shape = _log_terms(eq, x)
    if shape is None:
        return None
    terms, const = shape
    sol = Solution(problem=problem, type="log_equation")
    args = [a for _, a in terms] or [l.args[0] for l in eq.atoms(sp.log) if l.has(x)]
    dom = _domain(args, x)
    dom_txt = set_ineq_text(dom, x)
    sol.steps.append(make_step(
        "log_domain", "A logarithm only accepts positive numbers, so find where every argument is > 0.",
        eq, dom_txt, V.same_set(dom, sp.Intersection(R, *[sp.solveset(l_.args[0] > 0, x, R)
                                                           for l_ in (eq.lhs.atoms(sp.log) | eq.rhs.atoms(sp.log))
                                                           if l_.has(x)])),
        substeps=[sub(f"{fmt(a)} > 0  gives  {set_ineq_text(sp.solveset(a > 0, x, R), x)}") for a in args]
        + ([sub(f"Both must hold, so: {dom_txt}")] if len(args) > 1 else []),
        walk=domain_walk(x, args, [sp.latex(sp.solveset(a > 0, x, R)) for a in args], sp.latex(dom))))
    prodv = sp.simplify(sp.Mul(*[sp.Pow(a, c) for c, a in terms]))
    if not prodv.has(x):
        holds = sp.simplify(prodv - sp.exp(sp.nsimplify(-const))) == 0
        sol.steps.append(make_step(
            "log_identity", "The logs combine into a constant, so x drops out: the equation is "
            + ("true everywhere it is defined." if holds else "never true."),
            eq, dom_txt if holds else "No solution", check=V.sampled(_identity_samples(eq, x, dom, holds))))
        sol.answer = dom_txt if holds else "No solution"
        sol.answer_latex = sp.latex(dom) if holds else "No solution"
        return sol
    # move constant to the right, combine logs
    rhs_val = sp.nsimplify(-const)
    lhs_expr = sp.Add(*[c * sp.log(a) for c, a in terms], evaluate=False)
    step0 = _eq(lhs_expr, rhs_val)
    if fmt(step0) != fmt(eq):
        sol.steps.append(make_step("collect_logs", "Collect the logarithms on one side and the numbers on the other.",
                                   eq, step0, V.is_zero(eq.lhs - eq.rhs - (step0.lhs - step0.rhs), positive_logs=True),
                                   substeps=[sub("To combine logarithms we need them all on one side and plain numbers on the other. "
                                                 "Move terms across with the opposite operation on both sides.", fmt_latex(step0))]))
    def pw(a, c):
        return a if c == 1 else sp.Pow(a, c, evaluate=False)
    pos = [(c, a) for c, a in terms if c > 0]
    neg = [(-c, a) for c, a in terms if c < 0]
    top = sp.Mul(*[pw(a, c) for c, a in pos], evaluate=False) if pos else sp.S.One
    bot = sp.Mul(*[pw(a, c) for c, a in neg], evaluate=False) if neg else sp.S.One
    prod = Ratio(top, bot)
    merged_arg = prod
    subs = []
    if any(c != 1 for c, _ in terms):
        subs.append(sub("Power rule: c·log(a) = log(a^c).", r"c\log a=\log a^{c}"))
    if len(terms) > 1:
        subs.append(sub("Product rule: log(a) + log(b) = log(a·b); quotient rule: log(a) − log(b) = log(a/b).",
                        r"\log a+\log b=\log(ab),\quad \log a-\log b=\log\frac{a}{b}"))
    merged = f"log({fmt(merged_arg)}) = {fmt(rhs_val)}"
    if len(terms) > 1 or terms[0][0] != 1:
        sol.steps.append(make_step("combine_logs", "Combine the logarithms into one.", step0, merged,
                                   V.is_zero(lhs_expr - sp.log(merged_arg.expr), positive_logs=True), substeps=subs,
                                   walk=combine_logs_walk(fmt_latex(step0), [(c, a) for c, a in terms if c != 1],
                                                          rf"\log\left({fmt_latex(merged_arg)}\right) = {fmt_latex(rhs_val)}")))
    exp_val = sp.exp(rhs_val)
    expo = f"{fmt(merged_arg)} = {fmt(exp_val)}"
    sol.steps.append(make_step(
        "exponentiate", "Rewrite in exponential form: log(A) = c means A = e^c.", merged,
        expo, bool(exp_val.is_positive) and sp.simplify(sp.log(exp_val) - rhs_val) == 0,
        substeps=[sub("The natural log is base e, so log(A) = c  ⇔  A = e^c.", r"\ln A=c \iff A=e^{c}")],
        walk=exponentiate_walk(fmt_latex(merged_arg), fmt_latex(rhs_val), fmt_latex(exp_val))))
    # clear fractions / expand
    lhs_new = sp.together(sp.Mul(*[sp.Pow(a, c) for c, a in terms]))
    num, den = sp.fraction(lhs_new)
    if den.has(x):
        cleared = _eq(sp.expand(num), sp.expand(exp_val * den))
        said, bal = balance(sp.Eq(merged_arg.expr, exp_val, evaluate=False), cleared, "*", den)
        sol.steps.append(make_step("clear_denominator", f"{said}.", expo, cleared,
                                   V.is_zero(merged_arg.expr - lhs_new, positive_logs=True) and sp.simplify(lhs_new * den - num) == 0 and bal,
                                   walk=balance_walk(fmt_latex(merged_arg.expr) + " = " + fmt_latex(exp_val), fmt_latex(merged_arg.expr), fmt_latex(exp_val),
                                                     "*", paren(sp.latex(den), den.is_Add), fmt_latex(cleared.lhs), fmt_latex(cleared.rhs),
                                                     f"{said}.", "Multiply it in on the right; on the left the denominator cancels.", green="lr"),
                                   substeps=[sub(f"There is a fraction with {fmt(den)} in the denominator. Multiply BOTH sides by {fmt(den)} so it cancels.",
                                                 rf"{fmt_latex(merged_arg.expr)} \cdot {sp.latex(den)} = {fmt_latex(exp_val)} \cdot {sp.latex(den)}"),
                                             sub("The denominator cancels on the left; on the right we multiply it in.", fmt_latex(cleared))]))
    else:
        cleared = _eq(sp.expand(lhs_new), exp_val)
        if fmt(cleared) != expo:
            sol.steps.append(make_step("expand", "Expand.", expo, cleared,
                                       V.is_zero(merged_arg.expr - cleared.lhs, positive_logs=True) and cleared.rhs == exp_val,
                                       substeps=expand_subs(sp.sympify(merged_arg.expr), cleared.lhs)))
    cur = cleared
    try:
        cands, subs2 = _inner(cur, x)
    except SOFT_ERRORS:
        cands, subs2 = [], []
    if not cands:
        cands = [r for r in sp.solve(cur, x)]
    if not (cur.lhs == x and not cur.rhs.has(x)):
        sol.steps.append(make_step("solve_algebraic", "Solve the resulting equation.", cur,
                                   "   or   ".join(f"{x} = {fmt(r)}" for r in cands) or "no candidates",
                                   V.roots_are(cur, cands, x), substeps=subs2,
                                   walk=roots_walk(cur, x, cands) if cands else None))
    good = [r for r in cands if r.is_real and all(V.exact_sign(a.subs(x, r)) == 1 for a in args)]
    bad = [r for r in cands if r not in good]
    if bad:
        sol.steps.append(make_step(
            "reject_extraneous", f"Keep only answers inside the domain ({dom_txt}).",
            "   or   ".join(f"{x} = {fmt(r)} ≈ {sp.N(r, 4)}" for r in cands),
            "   or   ".join(f"{x} = {fmt(r)}" for r in good) or "no valid solutions",
            all((r in good) == (dom.contains(r) == sp.true) for r in cands),
            substeps=[sub(f"{x} = {fmt(r)} ≈ {sp.N(r, 4)} is outside the domain, so it is extraneous.") for r in bad],
            walk=keep_walk(x, cands, good, f"Inside the domain: {dom_txt}.")))
    # numeric check in the original
    chk, agree, exact = [], True, True
    for r in good:
        l, rr = sp.N(eq.lhs.subs(x, r)), sp.N(eq.rhs.subs(x, r))
        mark = abs(l - rr) < 1e-9
        hp = abs(sp.N(eq.lhs.subs(x, r) - eq.rhs.subs(x, r), 30)) < 1e-25   # higher precision than the mark above
        agree = agree and mark and hp
        exact = exact and V.is_zero(eq.lhs.subs(x, r) - eq.rhs.subs(x, r), positive_logs=True)    # r is inside the domain
        chk.append(f"{x} = {fmt(r)} ≈ {sp.N(r, 4)}: {sp.N(l, 4)} = {sp.N(rr, 4)} {'✓' if mark else '✗'}")
    sol.steps.append(make_step("check", "Check each answer in the original equation.", eq,
                               "   and   ".join(chk) or "no solutions", exact, check=V.sampled(agree),
                               substeps=check_subs(eq, x, good, approx=True), walk=approx_check_walk(eq, good, x)))
    sol.answer = "   or   ".join(f"{x} = {fmt(r)}" for r in good) or "No solution"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(r)}" for r in good) or "No solution"
    if good:
        sol.alt_forms = ["Decimal: " + ", ".join(f"x ≈ {sp.N(r, 6)}" for r in good)]
    try:
        ref = sp.solveset(_eq(eq.lhs, eq.rhs), x, R)
        ref_n = sorted(float(sp.N(v)) for v in ref
                       if v.is_real and all(float(sp.N(a.subs(x, v))) > 0 for a in args))
    except SOFT_ERRORS:
        ref_n = None
    mine = sorted(float(sp.N(r)) for r in good)
    same = ref_n is not None and len(ref_n) == len(mine) and all(abs(a - b) < 1e-8 for a, b in zip(ref_n, mine))
    same = same and all(abs(sp.N(eq.lhs.subs(x, r) - eq.rhs.subs(x, r))) < 1e-9 for r in good)
    sol.verified = bool(same) and all(s.verified for s in sol.steps)
    return sol
