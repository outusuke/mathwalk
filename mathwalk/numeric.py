"""Real roots of one equation that has no closed form, found numerically and bracketed exactly."""
from __future__ import annotations

import math

import mpmath
import sympy as sp

from .errors import SOFT_ERRORS
from .models import Solution, fmt, fmt_latex, make_step
from . import verify as V
from .walks import standard_walk

LIMIT = 50          # roots are searched for between -LIMIT and LIMIT
GRID = 4000
DIGITS = 10
MOST = 10           # a longer list is cut to the roots closest to zero


def _float_fn(f, x):
    g = sp.lambdify(x, f, "math")

    def at(v):
        try:
            r = g(v)
            if isinstance(r, complex):
                return None if abs(r.imag) > 1e-12 else r.real
            return r if math.isfinite(r) else None
        except (ArithmeticError, ValueError, TypeError):
            return None
    return at


def _refine(f, x, a, b):
    """Bisection to a 1e-13 interval with the sign change kept; returns (lo, hi) as Rationals or None."""
    g = sp.lambdify(x, f, "mpmath")
    with mpmath.workdps(40):
        fa = g(mpmath.mpf(a))
        lo, hi = mpmath.mpf(a), mpmath.mpf(b)
        for _ in range(60):
            mid = (lo + hi) / 2
            try:
                fm = g(mid)
            except (ArithmeticError, ValueError, TypeError):
                return None
            if isinstance(fm, mpmath.mpc) or not mpmath.isfinite(fm):
                return None
            if fm == 0:
                return sp.Rational(str(mid)), sp.Rational(str(mid))
            if (fm > 0) == (fa > 0):
                lo, fa = mid, fm
            else:
                hi = mid
        return sp.Rational(str(lo)), sp.Rational(str(hi))


def _roots(f, x):
    at = _float_fn(f, x)
    xs = [-LIMIT + 2 * LIMIT * i / GRID + 1e-7 for i in range(GRID + 1)]
    vals = [at(v) for v in xs]
    found = []
    for i in range(GRID):
        p, q = vals[i], vals[i + 1]
        if p is None or q is None or p == 0 and q == 0:
            continue
        if p == 0 or (p < 0) != (q < 0):
            br = _refine(f, x, xs[i], xs[i + 1])
            if br is None:
                continue
            mid = float((br[0] + br[1]) / 2)
            res = at(mid)
            scale = max(abs(p), abs(q), 1.0)
            if res is None or abs(res) > 1e-6 * scale:   # a jump across a pole, not a root
                continue
            if not any(abs(mid - b[2]) < 1e-9 for b in found):
                found.append((br[0], br[1], mid))
    return found


def _strictly_monotone(f, x):
    """True when f' has one sign for every real x, shown exactly."""
    try:
        t = sp.Symbol("t", real=True)
        d = sp.expand(sp.diff(f, x).subs(x, t))
        if d.is_zero:
            return False
        terms = d.args if d.is_Add else (d,)
        if all(a.is_positive for a in terms) or all(a.is_negative for a in terms):
            return True
        if sp.count_ops(d) < 40:
            return sp.solveset(d <= 0, t, sp.S.Reals) == sp.S.EmptySet or sp.solveset(d >= 0, t, sp.S.Reals) == sp.S.EmptySet
    except SOFT_ERRORS:
        pass
    return False


def _bracketed(f, x, lo, hi) -> bool:
    if lo == hi:
        return V.exact_sign(f.subs(x, lo)) == 0
    a, b = V.exact_sign(f.subs(x, lo)), V.exact_sign(f.subs(x, hi))
    return a in (1, -1) and b in (1, -1) and a != b


def _show(r) -> str:
    return mpmath.nstr(mpmath.mpf(sp.Rational(r).p) / sp.Rational(r).q, DIGITS)


def _simple_value(f, x, lo, hi):
    """A small fraction in [lo, hi] that makes f exactly zero, or None."""
    for q in range(1, 13):
        n = round(float(lo) * q)
        if lo <= sp.Rational(n, q) <= hi and V.exact_sign(f.subs(x, sp.Rational(n, q))) == 0:
            return sp.Rational(n, q)
    return None


def solve_numeric(eq, x, problem):
    """A Solution with decimal roots, or None when nothing can be said honestly."""
    f = sp.expand(eq.lhs - eq.rhs)
    if f.free_symbols - {x} or f.has(sp.Abs, sp.sign):
        return None
    try:
        roots = _roots(f, x)
        mono = _strictly_monotone(f, x)
        whole_line = sp.calculus.util.continuous_domain(f, x, sp.S.Reals) == sp.S.Reals
    except SOFT_ERRORS:
        return None
    if not roots:
        return None
    cut = len(roots) > MOST
    if cut:
        roots = sorted(roots, key=lambda r: abs(r[2]))[:MOST]
    roots.sort(key=lambda r: r[2])
    brackets = all(_bracketed(f, x, r[0], r[1]) for r in roots)
    proven = not cut and brackets and mono and whole_line and len(roots) == 1

    sol = Solution(problem=problem, type="equation_numeric", detailed=True)
    sol.steps.append(make_step("move_to_one_side", "Move everything to one side.", eq,
                               sp.Eq(f, 0, evaluate=False), V.is_zero(f - (eq.lhs - eq.rhs)),
                               walk=standard_walk(eq.lhs, eq.rhs, f)))
    if mono:
        sol.steps.append(make_step("monotone", "The slope of this expression never changes sign, so it can be zero at most once.",
                                   sp.Eq(f, 0, evaluate=False), "at most one solution", mono))
    exact = [_simple_value(f, x, r[0] - sp.Rational(1, 10**12), r[1] + sp.Rational(1, 10**12)) for r in roots]
    shown = [(fmt(x) + " = " + fmt(e), fmt_latex(x) + " = " + fmt_latex(e)) if e is not None else
             (f"{fmt(x)} ≈ {_show(r[2])}", f"{fmt_latex(x)} \\approx {_show(r[2])}") for r, e in zip(roots, exact)]
    txt = "   or   ".join(t for t, _ in shown)
    why = ("The expression is negative on one side and positive on the other, and the interval between them is under 1e-12 wide. "
           if proven else
           f"Look for places between {-LIMIT} and {LIMIT} where the expression changes sign, then narrow each down by halving the interval. ")
    st = make_step("find_sign_change", why.strip(), sp.Eq(f, 0, evaluate=False), txt, proven,
                   check=V.sampled(brackets))
    sol.steps.append(st)
    sol.answer = txt
    sol.answer_latex = r" \quad\text{or}\quad ".join(l for _, l in shown)
    sol.verified = proven
    if cut:
        sol.alt_forms.append(f"There are more solutions. Only the {MOST} closest to zero are shown.")
    if not proven:
        sol.check = V.sampled(brackets)
        sol.alt_forms.append(f"Searched between {-LIMIT} and {LIMIT} only. Places where the expression touches zero without crossing it are not found.")
    return sol
