"""Step-by-step for rational, radical, exponential, absolute-value and higher-degree equations."""
from __future__ import annotations
import sympy as sp
from .errors import SOFT_ERRORS
from .balance import balance
from .models import Solution, make_step, fmt, fmt_latex, sub
from .linear import isolate_walk, solve_linear
from .walkthrough import balance_walk, paren
from .quadratic import solve_quadratic
from .walks import forbidden_walk, let_walk, put_back_walk, keep_walk, quad_check_walk, roots_walk, same_base_walk, split_abs_walk, square_walk, take_log_walk, zero_product_walk
from . import verify as V
from .teach import exp_same_base_subs, exp_take_log_subs, check_subs, two_cases_subs, factor_subs, zero_product_subs, solve_case_subs


def _par(e):
    return r"\left(" + sp.latex(e) + r"\right)"


def _eq(l, r):
    return sp.Eq(l, r, evaluate=False)


def _deg(e, x):
    try:
        return sp.Poly(sp.expand(e.lhs - e.rhs), x).degree()
    except sp.PolynomialError:
        return None


def _inner(eq, x):
    """Solve a simple sub-equation; return (roots, substeps)."""
    d = _deg(eq, x)
    s = None
    if d in (0, 1, -sp.oo):
        s = solve_linear(eq, x, fmt(eq))
    elif d == 2:
        s = solve_quadratic(eq, x, fmt(eq))
    roots = sorted(sp.solve(eq, x), key=lambda r: (sp.re(sp.N(r)), sp.im(sp.N(r))))
    subs = [sub(f"{st.explain}", f"{st.before_latex} \\;\\Rightarrow\\; {st.after_latex}")
            for st in (s.steps if s else [])
            if st.rule != "check"]
    return roots, subs


def _closed_form_roots(eq, x, max_ops=30):
    """All complex roots of an irreducible polynomial equation as short exact expressions, or None."""
    try:
        poly = sp.Poly(eq.lhs - eq.rhs, x)
        found = sp.roots(poly)
    except sp.PolynomialError:
        return None
    if sum(found.values()) != poly.degree() or any(sp.count_ops(r) > max_ops for r in found):
        return None
    return sorted(found, key=lambda r: (sp.im(sp.N(r)) != 0, sp.re(sp.N(r)), sp.im(sp.N(r))))


def _finish(sol, orig, x, roots, how="real"):
    sol.answer = "   or   ".join(f"{x} = {fmt(r)}" for r in roots) or "No solution"
    sol.answer_latex = r" \quad\text{or}\quad ".join(f"{x} = {fmt_latex(r)}" for r in roots) or "No solution"
    exp = set(sp.solveset(orig, x, sp.S.Reals if how == "real" else sp.S.Complexes))
    same = len(exp) == len(roots) and all(any(sp.simplify(sp.expand_log(r - e, force=True)) == 0 for e in exp) for r in roots)
    sol.verified = same and all(s.verified for s in sol.steps)
    return sol


def _check_step(sol, orig, x, roots):
    parts, agree = [], True
    for r in roots:
        l, rr = sp.simplify(orig.lhs.subs(x, r)), sp.simplify(orig.rhs.subs(x, r))
        exact = sp.simplify(l - rr) == 0
        try:   # cross-check the mark numerically
            agree = agree and (abs(complex(sp.N(l - rr))) < 1e-9) == exact
        except SOFT_ERRORS:
            agree = False
        parts.append(f"{x} = {fmt(r)}: {fmt(l)} = {fmt(rr)} {'✓' if exact else '✗'}")
    sol.steps.append(make_step("check", "Check each answer in the original equation.",
                               orig, "   and   ".join(parts) or "no candidates", agree,
                               substeps=check_subs(orig, x, roots, approx=True), walk=quad_check_walk(orig, roots, x)))


def _keep_real(sol, x, roots):
    real = [r for r in roots if r.is_real is not False]
    if len(real) != len(roots):
        sol.steps.append(make_step(
            "keep_real", "Only real numbers count here, so drop any answer that contains i.",
            "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
            "   or   ".join(f"{x} = {fmt(r)}" for r in real) or "no real solutions",
            all(r.is_real is False for r in roots if r not in real)))
    return real


def solve_rational(eq, x, problem):
    sol = Solution(problem=problem, type="rational_equation")
    dens = [d for d in (sp.denom(sp.together(t)) for t in (eq.lhs, eq.rhs)) if d.has(x)]
    lcd = sp.factor(sp.lcm(*dens)) if len(dens) > 1 else dens[0]
    bad = sorted(sp.solve(lcd, x), key=lambda r: sp.re(sp.N(r)))
    if bad:   # 3^x in a denominator is never 0, so there is nothing to exclude
        sol.steps.append(make_step(
            "restrictions", "A denominator can't be 0, so find the values x is not allowed to take.",
            eq, f"{x} ≠ {', '.join(fmt(b) for b in bad)}",
            V.same_set(sp.Union(*[sp.solveset(d, x, V.CX) for d in dens]), sp.FiniteSet(*bad)),
            substeps=[sub("You can never divide by 0, so any x that makes a denominator 0 is forbidden.",),
                      sub(f"Set the denominator {fmt(lcd)} = 0 and solve to find the forbidden values.", rf"{sp.latex(lcd)} = 0"),
                      sub("Forbidden: " + ", ".join(f"{x} = {fmt(b)}" for b in bad) + ". Remember them for the end.")],
            walk=forbidden_walk(x, dens, bad)))
    new = _eq(sp.expand(sp.cancel(eq.lhs * lcd)), sp.expand(sp.cancel(eq.rhs * lcd)))
    said, bal = balance(eq, new, "*", lcd)
    ex = f"{said} to clear the fractions."
    sol.steps.append(make_step(
        "clear_denominators", ex, eq, new,
        set(sp.solve(new, x)) - set(bad) == set(sp.solve(eq, x)) and bal,
        walk=balance_walk(fmt_latex(eq), fmt_latex(eq.lhs), fmt_latex(eq.rhs), "*", paren(sp.latex(lcd), lcd.is_Add),
                          fmt_latex(new.lhs), fmt_latex(new.rhs), ex, "Each fraction cancels with its denominator.", green="lr"),
        substeps=[sub(f"Multiply EVERY term on both sides by {fmt(lcd)}, the smallest expression that all denominators divide into.",
                      rf"{fmt_latex(eq.lhs)} \cdot {_par(lcd)} = {fmt_latex(eq.rhs)} \cdot {_par(lcd)}"),
                  sub("Each fraction now cancels with its denominator, so no fractions remain.", fmt_latex(new))]))
    roots, subs = _inner(new, x)
    sol.steps.append(make_step("solve_polynomial", "Solve the resulting equation.", new,
                               "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(new, roots, x), substeps=subs,
                               walk=roots_walk(new, x, roots)))
    roots = _keep_real(sol, x, roots)
    good = [r for r in roots if r not in bad]
    if len(good) != len(roots):
        sol.steps.append(make_step(
            "reject_extraneous", "Throw out any answer that makes a denominator 0.",
            "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
            "   or   ".join(f"{x} = {fmt(r)}" for r in good) or "no valid solutions",
            all((r in good) == all(sp.simplify(d.subs(x, r)) != 0 for d in dens) for r in roots),
            substeps=[sub("We multiplied by an expression with x in it, which can create a fake answer: a value that makes a denominator 0, "
                          "and dividing by 0 is not allowed.")]
                     + [sub(f"Test {x} = {fmt(r)}: the denominator {fmt(d)} becomes {fmt(sp.simplify(d.subs(x, r)))}"
                            + (" = 0, so we cannot divide. Reject it." if sp.simplify(d.subs(x, r)) == 0 else ", which is fine."),
                            rf"{sp.latex(d, symbol_names={x: chr(92) + 'left(' + sp.latex(r) + chr(92) + 'right)'})} = {sp.latex(sp.simplify(d.subs(x, r)))}")
                        for r in roots for d in dens if d.has(x) and (sp.simplify(d.subs(x, r)) == 0 or len(dens) == 1)],
            walk=keep_walk(x, roots, good, "A root that makes a denominator 0 is crossed out.")))
    _check_step(sol, eq, x, good)
    return _finish(sol, eq, x, good)


def _solve_two_radicals(eq, x, problem, rads):
    sol = Solution(problem=problem, type="radical_equation")
    f = sp.expand(eq.lhs - eq.rhs)
    r1, r2 = sorted(rads, key=fmt)
    a1, a2 = f.coeff(r1), f.coeff(r2)
    rest = sp.expand(f - a1 * r1 - a2 * r2)
    if 0 in (a1, a2) or a1.has(x) or a2.has(x) or rest.has(r1) or rest.has(r2) or sp.Poly(rest, x).degree() > 2:
        return None
    p, q = sp.expand(-rest / a1), sp.expand(-a2 / a1)
    iso = _eq(r1, p + q * r2)
    if iso != eq:
        sol.steps.append(make_step("isolate_radical", f"Get one square root, {fmt(r1)}, alone on one side.", eq, iso, V.equiv(eq, iso, x, V.R),
                                   substeps=[sub("With two roots we cannot remove both at once. First get ONE root alone, and leave the other root on the other side.", fmt_latex(iso))]))
    rhs1 = sp.expand(iso.rhs ** 2)
    sq1 = _eq(sp.expand(r1.base), rhs1)
    sol.steps.append(make_step(
        "square_both_sides", "Square both sides. One square root disappears.", iso, sq1, V.implies(iso, sq1, x, V.R), walk=square_walk(iso, sq1),
        substeps=[sub("Squaring undoes a square root: (√A)² = A.", r"\left(\sqrt{A}\right)^2 = A"),
                  sub(f"Left side: ({fmt(r1)})² = {fmt(r1.base)}.", rf"\left({sp.latex(r1)}\right)^2 = {sp.latex(r1.base)}"),
                  sub("Right side is a bracket with TWO parts, so squaring it makes a middle term: (a + b)² = a² + 2ab + b². "
                      "Do not square each part separately.", r"(a+b)^2 = a^2 + 2ab + b^2"),
                  sub(f"Here a = {fmt(p)} and b = {fmt(q * r2)}, so we get {fmt(rhs1)}. The middle term still contains a square root.",
                      rf"\left({sp.latex(iso.rhs)}\right)^2 = {sp.latex(rhs1)}")]))
    A = rhs1.coeff(r2)
    if A.has(r2):
        return None
    if A == 0:
        sq2 = sq1
        sol.steps[-1].substeps.append(sub("Both square roots disappeared, so this is already an ordinary equation. Remember to check at the end.", fmt_latex(sq1)))
    else:
        other = sp.expand(rhs1 - A * r2)
        D = sp.expand(sq1.lhs - other)
        if not A.has(x):
            iso2 = _eq(r2, sp.expand(D / A))
            sol.steps.append(make_step("isolate_radical", f"Get the remaining square root, {fmt(r2)}, alone.", sq1, iso2, V.equiv(sq1, iso2, x, V.R),
                                       substeps=[sub("Move everything without a root to the other side (opposite operation on both sides).", fmt_latex(_eq(A * r2, D))),
                                                 sub(f"Divide both sides by {fmt(A)} so the root has no number in front.", fmt_latex(iso2))]))
        else:
            iso2 = _eq(A * r2, D)
            sol.steps.append(make_step("isolate_radical", f"Get the remaining square root, {fmt(r2)}, alone on one side.", sq1, iso2, V.equiv(sq1, iso2, x, V.R),
                                       substeps=[sub("Move everything without a root to the other side (opposite operation on both sides).", fmt_latex(iso2))]))
        lhs2 = sp.expand(iso2.lhs ** 2)
        rhs2 = sp.expand(iso2.rhs ** 2)
        sq2 = _eq(lhs2, rhs2)
        sol.steps.append(make_step(
            "square_both_sides", "Square both sides again to remove the last square root.", iso2, sq2, V.implies(iso2, sq2, x, V.R), walk=square_walk(iso2, sq2),
            substeps=[sub(f"Square the WHOLE of each side. Left: ({fmt(iso2.lhs)})² = {fmt(lhs2)}. Right: ({fmt(iso2.rhs)})² = {fmt(rhs2)}.",
                          rf"\left({sp.latex(iso2.lhs)}\right)^2 = \left({sp.latex(iso2.rhs)}\right)^2"),
                      sub("There are no square roots left, so this is an ordinary equation.", fmt_latex(sq2)),
                      sub("Warning: squaring (twice!) can create fake solutions, so we MUST check every answer in the ORIGINAL equation.")]))
    roots, subs = _inner(sq2, x)
    sol.steps.append(make_step("solve_polynomial", "Solve the resulting equation.", sq2,
                               "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(sq2, roots, x), substeps=subs,
                               walk=roots_walk(sq2, x, roots)))
    good = [r for r in roots if sp.simplify(eq.lhs.subs(x, r) - eq.rhs.subs(x, r)) == 0]
    _check_step(sol, eq, x, roots)
    if len(good) != len(roots):
        sol.steps[-1].explain = "Check each answer in the original equation — some may be extraneous."
    return _finish(sol, eq, x, good)


def solve_radical(eq, x, problem):
    """Equation with one square root: isolate it, square, solve, reject extraneous roots."""
    sol = Solution(problem=problem, type="radical_equation")
    f = eq.lhs - eq.rhs
    rads = [p for p in f.atoms(sp.Pow) if p.exp == sp.Rational(1, 2) and p.base.has(x)]
    if len(rads) == 2:
        return _solve_two_radicals(eq, x, problem, rads)
    if len(rads) != 1:
        return None
    rad = rads[0]
    a = sp.expand(f).coeff(rad)
    rest = sp.expand(f - a * rad)
    if a == 0 or rest.has(rad) or a.has(x):
        return None
    iso = _eq(rad, sp.expand(-rest / a))
    if iso != eq:
        sol.steps.append(make_step("isolate_radical", "Get the square root alone on one side.", eq, iso, V.equiv(eq, iso, x, V.R),
                                   substeps=[sub("Squaring only removes a root cleanly when the root is alone, so first move everything else to the other side "
                                                 "(opposite operation on both sides).", fmt_latex(iso))]))
    sq = _eq(sp.expand(rad.base), sp.expand(iso.rhs ** 2))
    sol.steps.append(make_step(
        "square_both_sides", "Square both sides to remove the square root.", iso, sq, V.implies(iso, sq, x, V.R), walk=square_walk(iso, sq),
        substeps=[sub("Squaring undoes a square root: (√A)² = A. Square the WHOLE of each side.", r"\left(\sqrt{A}\right)^2 = A"),
                  sub(f"Left side: ({fmt(rad)})² = {fmt(sp.expand(rad.base))}.",
                      rf"\left({sp.latex(rad)}\right)^2 = {sp.latex(sp.expand(rad.base))}"),
                  sub(f"Right side: ({fmt(iso.rhs)})² = {fmt(sp.expand(iso.rhs ** 2))}. Remember to multiply out the whole bracket, not square each term.",
                      rf"\left({sp.latex(iso.rhs)}\right)^2 = {sp.latex(sp.expand(iso.rhs ** 2))}"),
                  sub("Warning: squaring can create fake solutions (for example −2 ≠ 2 but (−2)² = 2²). So we MUST check every answer at the end.")]))
    roots, subs = _inner(sq, x)
    sol.steps.append(make_step("solve_polynomial", "Solve the resulting equation.", sq,
                               "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(sq, roots, x), substeps=subs,
                               walk=roots_walk(sq, x, roots)))
    good = [r for r in roots if sp.simplify(eq.lhs.subs(x, r) - eq.rhs.subs(x, r)) == 0]
    _check_step(sol, eq, x, roots)
    if len(good) != len(roots):
        sol.steps[-1].explain = "Check each answer in the original equation — some may be extraneous."
    return _finish(sol, eq, x, good)


def _ptxt(b, x):
    return f"e^{x}" if b == sp.E else fmt(b ** x)


def _exponential_in_u(eq, x, problem, pw):
    """a^(2x) + c*a^x + d = 0 style: substitute u = a^x (u > 0), solve the polynomial, keep u > 0."""
    parts = {p: ((sp.E, p.args[0]) if isinstance(p, sp.exp) else (p.base, p.exp)) for p in pw}
    if not all(bs.is_number and bs.is_positive and bs != 1 for bs, _ in parts.values()):
        return None
    b = min((bs for bs, _ in parts.values()), key=lambda v: float(sp.N(v)))   # 4^x and 2^x both become powers of 2
    if b == 1:
        return None
    u = sp.Symbol("u")
    f = eq.lhs - eq.rhs
    mapping = {}
    for p in pw:
        bs, ex = parts[p]
        ratio = sp.nsimplify(sp.simplify(sp.log(bs) / sp.log(b)))
        if not ratio.is_Integer:
            return None
        try:
            m, n = sp.Poly(ex, x).all_coeffs() if sp.Poly(ex, x).degree() == 1 else (None, None)
        except sp.PolynomialError:
            return None
        if m is None or not (m * ratio).is_Integer or m == 0 or x in n.free_symbols:
            return None
        mapping[p] = b ** (n * ratio) * u ** (m * ratio)
    g = f.xreplace(mapping)
    if g.has(x) or not g.has(u):
        return None
    k = -min(sp.Poly(sp.expand(g * u ** 20), u).monoms()[-1][0] - 20, 0)
    poly = sp.expand(sp.cancel(g * u ** k))
    if sp.Poly(poly, u).degree() not in (1, 2, 3, 4):
        return None
    sol = Solution(problem=problem, type="exponential_equation")
    sol.steps.append(make_step(
        "substitute_power", f"Every power is a power of {_ptxt(b, x)}, so let u = {_ptxt(b, x)}. Since a power of a positive number is positive, u > 0.",
        eq, _eq(g, 0), sp.simplify(sp.powsimp(sp.expand_power_exp(f - g.subs(u, b ** x)))) == 0,
        substeps=[sub(f"{fmt(p)} = {fmt(mapping[p])}") for p in pw],
        walk=let_walk(fmt_latex(eq), u, b ** x, fmt_latex(_eq(g, 0)))))
    cur = _eq(g, 0)
    if k:
        cur = _eq(poly, 0)
        sol.steps.append(make_step("clear_denominators", f"Multiply both sides by {fmt(u ** k)} to clear the fractions.",
                                   _eq(g, 0), cur, sp.simplify(poly - g * u ** k) == 0))
    roots_u, subs = _inner(cur, u)
    sol.steps.append(make_step("solve_for_u", "Solve for u.", cur, "   or   ".join(f"u = {fmt(r)}" for r in roots_u),
                               V.roots_are(cur, roots_u, u), substeps=subs,
                               walk=roots_walk(cur, u, roots_u) if roots_u else None))
    pos = [r for r in roots_u if r.is_real and r.is_positive]
    if len(pos) != len(roots_u):
        sol.steps.append(make_step("keep_positive", "u = " + _ptxt(b, x) + " must be positive, so drop any other value.",
                                   "   or   ".join(f"u = {fmt(r)}" for r in roots_u),
                                   "   or   ".join(f"u = {fmt(r)}" for r in pos) or "no positive u",
                                   all(not (r.is_real and r.is_positive) for r in roots_u if r not in pos)))
    roots = sorted({sp.simplify(sp.log(r) / sp.log(b)) for r in pos}, key=lambda r: float(sp.N(r)))
    if pos:
        sol.steps.append(make_step("back_substitute", f"Replace u by {_ptxt(b, x)} and solve each equation for x.",
                                   "   or   ".join(f"u = {fmt(r)}" for r in pos),
                                   "   or   ".join(f"x = {fmt(r)}" for r in roots),
                                   all(sp.simplify(sp.expand_log(b ** r - q, force=True)) == 0 or abs(complex(sp.N(b ** r - q))) < 1e-9
                                       for r, q in zip(sorted(roots, key=lambda r: float(sp.N(r))), sorted(pos, key=lambda q: float(sp.N(q))))),
                                   substeps=[sub(f"u was only a stand-in for {_ptxt(b, x)}, so for each value of u we now solve {_ptxt(b, x)} = u.")]
                                   + [t for q in sorted(pos, key=lambda q: float(sp.N(q)))
                                      for t in [sub(f"For u = {fmt(q)}:")] + (exp_same_base_subs(q, b, sp.log(q, b), x, x)
                                                                             if sp.simplify(sp.log(q, b)).is_Rational else exp_take_log_subs(q, b, x, x))],
                                   walk=put_back_walk(u, b ** x, pos, (x, roots))))
    _check_step(sol, eq, x, roots)
    sol.alt_forms = [f"x ≈ {sp.N(r, 6)}" for r in roots if not r.is_Rational]
    return _finish(sol, eq, x, roots)


def solve_exponential(eq, x, problem):
    sol = Solution(problem=problem, type="exponential_equation")
    pw = [p for p in (eq.lhs - eq.rhs).atoms(sp.Pow) if p.exp.has(x) and not p.base.has(x)]
    pw += [t for t in (eq.lhs - eq.rhs).atoms(sp.exp) if t.args[0].has(x)]
    if len(pw) > 1:
        return _exponential_in_u(eq, x, problem, pw)
    if len(pw) != 1:
        return None
    p = pw[0]
    pbase, pexp = (sp.E, p.args[0]) if isinstance(p, sp.exp) else (p.base, p.exp)
    f = eq.lhs - eq.rhs
    d_ = sp.Dummy("p")  # expand would turn 3^(x+1) into 3*3^x
    g_ = sp.expand(f.xreplace({p: d_}))
    c = g_.coeff(d_)
    k = sp.expand(g_ - c * d_)
    if c == 0 or c.has(x) or k.has(x) or k.has(d_):
        return None
    cur = eq
    iso = _eq(p, -k / c)
    if iso != eq:
        sol.steps.append(make_step("isolate_power", "Get the power with x in the exponent alone.", eq, iso, V.equiv(eq, iso, x, V.R),
                                   substeps=[sub("To compare powers we first need the power on its own: move the other terms across and divide by the "
                                                 "number multiplying the power (opposite operation on both sides).", fmt_latex(iso))]))
        cur = iso
    b, rhs = pbase, iso.rhs
    if rhs <= 0:
        sol.steps.append(make_step("no_real_solution", "A positive number raised to any power is positive, so it can never equal this.", cur, "No solution", V.has_no_solution(cur, x, V.R)))
        sol.answer = sol.answer_latex = "No solution"
        return sol
    n = sp.log(rhs, b)
    prefix = list(sol.steps)
    if n.is_Rational:
        new = _eq(pexp, n)
        sol.steps.append(make_step("same_base", f"Write {fmt(rhs)} as a power of {fmt(b)}, then set the exponents equal.",
                                   cur, new, V.equiv(cur, new, x, V.R), substeps=exp_same_base_subs(rhs, b, n, pexp, x),
                                   walk=same_base_walk(cur, b, pexp, n, new)))
    else:
        new = _eq(pexp, sp.log(rhs) / sp.log(b))
        sol.steps.append(make_step("take_log", f"Take the logarithm of both sides to bring the exponent down.",
                                   cur, new, V.equiv(cur, new, x, V.R), substeps=exp_take_log_subs(rhs, b, pexp, x),
                                   walk=take_log_walk(cur, b, pexp, rhs, new)))
    roots, subs = _inner(new, x)
    sol.steps.append(make_step("solve_exponent", "Solve for x.", new, "   or   ".join(f"{x} = {fmt(r)}" for r in roots),
                               V.roots_are(new, roots, x), substeps=subs or solve_case_subs(new, x, roots, subs) or
                               [sub(f"Solve this ordinary equation for {x} the usual way (undo each operation on both sides).",
                                    fmt_latex(new))],
                               walk=roots_walk(new, x, roots)))
    _check_step(sol, eq, x, roots)
    sol.alt_forms = [f"x ≈ {sp.N(r, 6)}" for r in roots if not r.is_Rational]
    sol = _finish(sol, eq, x, roots)
    from .exp_methods import add_exp_methods
    add_exp_methods(sol, eq, x, problem, prefix, cur, pexp, rhs, b, n.is_Rational)
    return sol


def _abs_side(e):
    c, rest = e.as_coeff_Mul()
    if c > 0 and isinstance(rest, sp.Abs):
        return c, rest.args[0]
    return None


def _solve_abs_equal(eq, x, problem):
    sol = Solution(problem=problem, type="absolute_value_equation")
    (c1, P), (c2, Q) = _abs_side(eq.lhs), _abs_side(eq.rhs)
    P, Q = sp.expand(c1 * P), sp.expand(c2 * Q)
    if P == Q or P == -Q:
        return None
    e1, e2 = _eq(P, Q), _eq(P, -Q)
    sol.steps.append(make_step(
        "abs_equal", "|A| = |B| means A = B or A = −B. Split into two equations.", eq, [e1, e2], V.equiv(eq, [e1, e2], x, V.R),
        substeps=([sub("A number in front of an absolute value can move inside it: 2|x| = |2x|, because the distance is simply doubled.", fmt_latex(eq))]
                  if c1 != 1 or c2 != 1 else []) + [sub("|A| is the distance of A from 0. Two numbers are the same distance from 0 when they are equal or when they are opposites (like 3 and −3).",
                      r"|A| = |B| \;\Rightarrow\; A = B \;\text{ or }\; A = -B"),
                  sub(f"Here A = {fmt(P)} and B = {fmt(Q)}. First case: A = B.", fmt_latex(e1)),
                  sub("Second case: A equals the OPPOSITE of B. Put a minus sign in front of the whole of B.", fmt_latex(e2))]))
    roots = []
    for e in (e1, e2):
        r, subs = _inner(e, x)
        roots += r
        sol.steps.append(make_step("solve_case", "Solve this case.", e, "   or   ".join(f"{x} = {fmt(t)}" for t in r),
                                   V.roots_are(e, r, x), substeps=solve_case_subs(e, x, r, subs),
                                   walk=isolate_walk(e, x, "Solve this case.")))
    roots = _keep_real(sol, x, sorted(set(roots), key=lambda r: (sp.re(sp.N(r)), sp.im(sp.N(r)))))
    _check_step(sol, eq, x, roots)
    return _finish(sol, eq, x, roots)


def solve_abs(eq, x, problem):
    sol = Solution(problem=problem, type="absolute_value_equation")
    ab = list((eq.lhs - eq.rhs).atoms(sp.Abs))
    if len(ab) == 2 and _abs_side(eq.lhs) and _abs_side(eq.rhs):
        return _solve_abs_equal(eq, x, problem)
    if len(ab) != 1:
        return None
    A = ab[0]
    f = eq.lhs - eq.rhs
    c = sp.expand(f).coeff(A)
    k = sp.expand(f - c * A)
    if c == 0 or k.has(x) or c.has(x) or k.has(A):
        return None
    iso = _eq(A, -k / c)
    cur = eq
    if iso != eq:
        sol.steps.append(make_step("isolate_abs", "Get the absolute value alone.", eq, iso, V.equiv(eq, iso, x, V.R)))
        cur = iso
    if iso.rhs < 0:
        sol.steps.append(make_step("abs_negative", "An absolute value is never negative, so there is no solution.", cur, "No solution", V.has_no_solution(cur, x, V.R)))
        sol.answer = sol.answer_latex = "No solution"
        return sol
    inner, v = A.args[0], iso.rhs
    e1, e2 = _eq(inner, v), _eq(inner, -v)
    sol.steps.append(make_step("split_abs", "|A| = b means A = b or A = −b. Split into two equations.", cur,
                               [e1, e2] if v != 0 else e1,
                               V.equiv(cur, [e1, e2] if v != 0 else e1, x, V.R),
                               substeps=two_cases_subs(inner, v, x) if v != 0 else
                               [sub("The only number whose distance from 0 is 0 is 0 itself, so A = 0: just one equation.")],
                               walk=split_abs_walk(cur, inner, v, [e1, e2] if v != 0 else [e1])))
    roots = []
    for e in ([e1, e2] if v != 0 else [e1]):
        r, subs = _inner(e, x)
        roots += r
        sol.steps.append(make_step("solve_case", "Solve this case.", e, "   or   ".join(f"{x} = {fmt(t)}" for t in r),
                                   V.roots_are(e, r, x), substeps=solve_case_subs(e, x, r, subs),
                                   walk=isolate_walk(e, x, "Solve this case.")))
    roots = _keep_real(sol, x, sorted(set(roots), key=lambda r: (sp.re(sp.N(r)), sp.im(sp.N(r)))))
    _check_step(sol, eq, x, roots)
    return _finish(sol, eq, x, roots)


def solve_polynomial(eq, x, problem):
    """Degree >= 3: factor, then zero-product rule."""
    sol = Solution(problem=problem, type="polynomial_equation")
    poly = sp.expand(eq.lhs - eq.rhs)
    cur = eq
    if eq.rhs != 0:
        cur = _eq(poly, 0)
        sol.steps.append(make_step("move_terms", "Move everything to one side so the other side is 0.", eq, cur, V.equiv(eq, cur, x)))
    fac = sp.factor(poly)
    if fac.is_Mul or fac.is_Pow:
        new = _eq(fac, 0)
        sol.steps.append(make_step("factor", "Factor the polynomial.", cur, new, V.equiv(cur, new, x),
                                   substeps=factor_subs(poly, x)))
        facs = [b for b, _ in sp.factor_list(poly)[1]]
        cases = [_eq(b, 0) for b in facs]
        sol.steps.append(make_step("zero_product", "If a product is 0, at least one factor is 0. Set each factor to 0.", new, cases,
                                   V.equiv(new, cases, x), substeps=zero_product_subs(facs, x),
                                   walk=zero_product_walk(new, cases)))
    else:
        cases = [_eq(fac, 0)]
    roots = []
    for e in cases:
        if _deg(e, x) in (0, 1, 2):
            r, subs = _inner(e, x)
            why = "Solve this factor."
        else:
            r = _closed_form_roots(e, x)
            if r is None:
                return None
            subs = []
            why = "This factor does not split further. Its roots have an exact closed form."
        roots += r
        sol.steps.append(make_step("solve_case", why, e, "   or   ".join(f"{x} = {fmt(t)}" for t in r),
                                   V.roots_are(e, r, x), substeps=solve_case_subs(e, x, r, subs),
                                   walk=isolate_walk(e, x, why) or roots_walk(e, x, r)))
    roots = sorted(set(roots), key=lambda r: (sp.im(sp.N(r)) != 0, sp.re(sp.N(r)), sp.im(sp.N(r))))
    _check_step(sol, eq, x, roots)
    sol = _finish(sol, eq, x, roots, how="complex")
    from .poly_substitution import add_method
    add_method(sol, eq, x, problem)
    return sol
