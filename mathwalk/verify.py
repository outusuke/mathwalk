"""Independent correctness checks. A step is only trusted if these pass."""
from __future__ import annotations

import itertools
import sympy as sp
from .errors import SOFT_ERRORS

CX = sp.S.Complexes
R = sp.S.Reals


def solution_set(eq, x, dom=CX):
    """Solution set of an equation (or a list of equations = 'or') in variable x."""
    if isinstance(eq, (list, tuple)):
        return sp.Union(*[solution_set(e, x, dom) for e in eq])
    if isinstance(eq, sp.Set):
        return eq
    lhs, rhs = eq.lhs, eq.rhs
    if not (lhs.has(x) or rhs.has(x)):          # e.g. 3 = 5  /  4 = 4
        return dom if sp.simplify(lhs - rhs) == 0 else sp.S.EmptySet
    return sp.solveset(sp.Eq(lhs, rhs, evaluate=False), x, dom)


def is_zero(d, positive_logs: bool = False) -> bool:
    """True if d is identically 0. positive_logs lets log(a*b) split into log(a)+log(b), which only holds
    where every argument is positive, so pass it only for steps that already sit inside the log domain."""
    d = sp.sympify(d)
    return sp.simplify(sp.expand_log(d, force=True) if positive_logs else d) == 0


def _finite(s) -> bool:
    return isinstance(s, sp.FiniteSet)


def same_set(a, b) -> bool:
    try:
        if a == b:
            return True
        if _finite(a) and _finite(b):
            return (len(a) == len(b)
                    and all(any(is_zero(p - q) for q in b) for p in a)
                    and all(any(is_zero(p - q) for q in a) for p in b))
        if isinstance(a, sp.ConditionSet) or isinstance(b, sp.ConditionSet):
            return False
        return sp.simplify(a ^ b) == sp.S.EmptySet
    except SOFT_ERRORS:
        return False


def is_subset(a, b) -> bool:
    try:
        if _finite(a):
            if _finite(b):
                return all(any(is_zero(p - q) for q in b) for p in a)
            return all(b.contains(p) == sp.true for p in a)
        if isinstance(a, sp.ConditionSet) or isinstance(b, sp.ConditionSet):
            return False
        return a.is_subset(b) == True  # noqa: E712 (None when SymPy can't tell)
    except SOFT_ERRORS:
        return False


def same_solutions(eq, expected, x) -> bool:
    try:
        return same_set(solution_set(eq, x), expected)
    except SOFT_ERRORS:
        return False


def equiv(before, after, x, dom=CX) -> bool:
    try:
        return same_set(solution_set(before, x, dom), solution_set(after, x, dom))
    except SOFT_ERRORS:
        return False


def implies(before, after, x, dom=CX) -> bool:
    # squaring and clearing denominators can add fake solutions, so equiv is too strong there
    try:
        return is_subset(solution_set(before, x, dom), solution_set(after, x, dom))
    except SOFT_ERRORS:
        return False


def roots_are(eq, roots, x, dom=CX) -> bool:
    try:
        return same_set(solution_set(eq, x, dom), sp.FiniteSet(*roots))
    except SOFT_ERRORS:
        return False


def has_no_solution(eq, x, dom=R) -> bool:
    try:
        return solution_set(eq, x, dom) == sp.S.EmptySet
    except SOFT_ERRORS:
        return False


def satisfies(eq, x, value) -> bool:
    try:
        d = eq.lhs.subs(x, value) - eq.rhs.subs(x, value)
        return is_zero(d)
    except SOFT_ERRORS:
        return False


def periodic_members_ok(eq, x, fn, period, members) -> bool:
    """Every m + period*n, for any integer n, solves eq."""
    try:     # m solves eq and fn is periodic, so n is never substituted: SymPy gives tan(-pi/3 + pi*n) = sqrt(3)/3
        u = sp.Symbol("u", real=True)
        return sp.simplify(fn(u + period) - fn(u)) == 0 and all(satisfies(eq, x, m) for m in members)
    except SOFT_ERRORS:
        return False


def linear_system_complete(exprs, syms, sols):
    """(True, text) when exprs are all linear and sols is exactly their solution set: none because the ranks of
    A and [A|b] differ, or one family whose free letters account for every dimension the system leaves open."""
    try:
        A, b = sp.linear_eq_to_matrix(exprs, syms)
        if any(sp.Poly(e, *syms).total_degree() > 1 for e in exprs):
            return False, None
        r, ra = A.rank(), A.row_join(b).rank()
        if not sols:
            return r != ra, "no solutions: the equations contradict each other"
        if len(sols) != 1 or r != ra:
            return False, None
        d = sols[0]
        free = [v for v in syms if v not in d]
        if not free or len(d) != r or any(not v.free_symbols <= set(free) for v in d.values()):
            return False, None
        return True, f"{len(free)} free variable(s), {len(syms)} unknowns - rank {r}"
    except SOFT_ERRORS:
        return False, None


def system_complete(exprs, syms, sols):
    """(True, n) if sols are all the complex solutions of exprs = 0: a Groebner basis gives n, the number of
    solutions counted with multiplicity, and n distinct solutions found leaves no room for another."""
    try:
        if any(set(d) != set(syms) for d in sols):
            return False, None
        G = sp.groebner(exprs, *syms, order="grevlex", domain="QQ")
        if G.exprs == [sp.S.One]:
            n = 0
        elif not G.is_zero_dimensional:
            return False, None
        else:
            lms = [sp.Poly(g, *syms).monoms(order="grevlex")[0] for g in G.exprs]
            bound = [min(m[i] for m in lms if m[i] > 0 and sum(m) == m[i]) for i in range(len(syms))]
            n = sum(1 for e in itertools.product(*[range(b) for b in bound])
                    if not any(all(a >= b for a, b in zip(e, m)) for m in lms))
        if n != len(sols):
            return False, n
        for i, a in enumerate(sols):
            for b in sols[i + 1:]:
                if not any(exact_sign(sp.re(a[v] - b[v])) in (1, -1) or exact_sign(sp.im(a[v] - b[v])) in (1, -1) for v in syms):
                    return False, n
        return True, n
    except SOFT_ERRORS:
        return False, None


def system_scan(exprs, syms, sols, span=12, grid=9):
    """Newton searches for real solutions of exprs = 0 in two unknowns from a grid of starting points.
    Returns the number of searches, None if the scan cannot be set up, or False if it finds a root that sols lacks."""
    import cmath
    import math
    if len(syms) != 2:
        return None
    try:
        f = sp.lambdify(syms, list(exprs), "cmath")
    except SOFT_ERRORS:
        return None

    def res(p):
        return [complex(v) for v in f(*p)]

    def newton(p):
        for _ in range(80):
            r = res(p)
            h = 1e-7 * max(1.0, abs(p[0]), abs(p[1]))
            J = []
            for k in range(2):
                q1, q2 = list(p), list(p)
                q1[k] += h
                q2[k] -= h
                J.append([(a - b) / (2 * h) for a, b in zip(res(q1), res(q2))])
            a11 = sum(J[0][i].conjugate() * J[0][i] for i in range(len(r))).real
            a12 = sum(J[0][i].conjugate() * J[1][i] for i in range(len(r))).real
            a22 = sum(J[1][i].conjugate() * J[1][i] for i in range(len(r))).real
            g1 = sum(J[0][i].conjugate() * r[i] for i in range(len(r))).real
            g2 = sum(J[1][i].conjugate() * r[i] for i in range(len(r))).real
            det = a11 * a22 - a12 * a12
            if abs(det) < 1e-300:
                return None
            d1, d2 = (a22 * g1 - a12 * g2) / det, (a11 * g2 - a12 * g1) / det
            p = [p[0] - d1, p[1] - d2]
            if abs(p[0]) > 1e6 or abs(p[1]) > 1e6:
                return None
            if abs(d1) + abs(d2) < 1e-13 * (1 + abs(p[0]) + abs(p[1])):
                break
        r = res(p)
        return p if max(abs(v) for v in r) < 1e-9 else None

    known = []
    try:
        for d in sols:
            vals = [complex(sp.N(d[v])) for v in syms]
            if all(abs(v.imag) < 1e-12 for v in vals):
                known.append([v.real for v in vals])
    except SOFT_ERRORS:
        return None
    steps = [span * (2 * i / (grid - 1) - 1) + 0.137 for i in range(grid)]
    runs = 0
    for a in steps:
        for b in steps:
            runs += 1
            try:
                root = newton([a, b])
            except (ArithmeticError, ValueError, OverflowError, TypeError):
                continue
            if root is None:
                continue
            if not any(math.hypot(root[0] - k[0], root[1] - k[1]) < 1e-6 * (1 + abs(k[0]) + abs(k[1])) for k in known):
                return False
    return runs


def balanced(before, after, op, k) -> bool:
    """after is before with `op` k (+, -, * or /) applied to both sides, by exact algebra."""
    f = {"+": lambda e: e + k, "-": lambda e: e - k, "*": lambda e: e * k, "/": lambda e: e / k}[op]
    try:
        return is_zero(after.lhs - f(before.lhs)) and is_zero(after.rhs - f(before.rhs))
    except SOFT_ERRORS:
        return False


def sampled(ok: bool) -> str:
    return "sampled" if ok else "none"


def _holds_numerically(eq, x, value, tol=1e-9) -> bool:
    try:
        d = eq.lhs.subs(x, value) - eq.rhs.subs(x, value)
        return is_zero(d) or abs(complex(sp.N(d))) < tol
    except SOFT_ERRORS:
        return False


def same_expr(a, b) -> bool:
    try:
        return sp.simplify(a - b) == 0
    except SOFT_ERRORS:
        return False


def _aug(eqs, syms):
    """Rows are [A | b], one per equation."""
    rows = []
    for e in eqs:
        expr = sp.expand(sp.expand(e.lhs - e.rhs).doit())
        a, b = sp.linear_eq_to_matrix([expr], list(syms))
        rows.append(list(a.row(0)) + [b[0]])
    return sp.Matrix(rows)


def _nonzero_rows(m):
    return sp.Matrix([list(m.row(i)) for i in range(m.rows) if any(not is_zero(v) for v in m.row(i))]
                     or [[0] * m.cols])


def lin_equiv(before, after, syms) -> bool:
    """Same solutions: equal reduced row echelon form, or both inconsistent."""
    try:
        ma, mb = _aug(before, syms), _aug(after, syms)
        k = len(syms)
        ra, pa = ma.rref()
        rb, pb = mb.rref()
        bad_a, bad_b = k in pa, k in pb          # pivot in the constant column = inconsistent
        if bad_a or bad_b:
            return bad_a and bad_b
        ra, rb = _nonzero_rows(ra), _nonzero_rows(rb)
        return ra.shape == rb.shape and all(is_zero(p - q) for p, q in zip(ra, rb))
    except SOFT_ERRORS:
        return False


def lin_implies(before, derived, syms) -> bool:
    """Every derived equation lies in the row space of before."""
    try:
        ma = _aug(before, syms)
        return all(ma.rank() == ma.col_join(_aug([d], syms)).rank() for d in derived)
    except SOFT_ERRORS:
        return False


def ineq_scan(rel, l, r, x, answer_set) -> str:
    """Sampled, not a proof. 'agree', 'refuted' (a point contradicts the answer) or 'unknown'."""
    pts = [sp.Rational(k, 2) for k in range(-40, 41)] + [sp.sqrt(2), -sp.sqrt(2), sp.pi, -sp.pi, sp.E]
    seen = 0
    try:
        for t in pts:
            v = rel(l.subs(x, t), r.subs(x, t))
            if v not in (sp.true, sp.false):
                continue                      # pole or complex: skip
            inside = answer_set.contains(t)
            if inside not in (sp.true, sp.false):
                return "unknown"
            if (v == sp.true) != (inside == sp.true):
                return "refuted"
            seen += 1
        return "agree" if seen else "unknown"
    except SOFT_ERRORS:
        return "unknown"


def ineq_agrees(rel, l, r, x, answer_set) -> bool:
    return ineq_scan(rel, l, r, x, answer_set) == "agree"


def ineq_refuted(rel, l, r, x, answer_set) -> bool:
    return ineq_scan(rel, l, r, x, answer_set) == "refuted"


def eq_agrees(eq, x, answer_set) -> bool:
    """Sampled, not a proof. For the SymPy fallback. Other symbols get two sets of test values."""
    try:
        others = sorted((eq.free_symbols | answer_set.free_symbols) - {x}, key=lambda t: t.name)
        if not others:
            return _eq_agrees(eq, x, answer_set)
        for vals in (sp.Rational(7, 3), sp.Rational(-5, 4)):
            env = {o: vals + i for i, o in enumerate(others)}
            e2 = sp.Eq(eq.lhs.subs(env), eq.rhs.subs(env), evaluate=False)
            if not _eq_agrees(e2, x, answer_set.subs(env)):
                return False
        return True
    except SOFT_ERRORS:
        return False


def _eq_agrees(eq, x, answer_set) -> bool:
    pts = [sp.Rational(k, 2) for k in range(-40, 41)] + [sp.sqrt(2), -sp.sqrt(2), sp.pi, -sp.pi, sp.E]
    seen = 0
    try:
        if isinstance(answer_set, sp.FiniteSet) and not all(_holds_numerically(eq, x, r) for r in answer_set):
            return False
        for t in pts:
            d = eq.lhs.subs(x, t) - eq.rhs.subs(x, t)
            if not d.is_number or d.has(sp.zoo, sp.nan) or abs(sp.im(sp.N(d))) > 1e-12:
                continue                      # pole or complex: skip
            holds = abs(sp.N(d)) < 1e-9
            inside = answer_set.contains(t)
            if inside not in (sp.true, sp.false):
                return False
            if holds != (inside == sp.true):
                return False
            seen += 1
        return seen > 0
    except SOFT_ERRORS:
        return False


def limit_agrees(f, x, a, d, value) -> bool:
    """Sampled, not a proof. For the SymPy fallback. 'Does not exist' is never confirmed."""
    if value is None:
        return False
    try:
        sides = {"+": [1], "-": [-1]}.get(d, [1, -1])
        if a in (sp.oo, -sp.oo):
            sides = [1 if a == sp.oo else -1]
        for s in sides:
            t = s * sp.Integer(10) ** 9 if a in (sp.oo, -sp.oo) else a + s * sp.Rational(1, 10 ** 9)
            got = complex(sp.N(f.subs(x, sp.N(t, 50)), 30))     # Float: an exact 10**9 makes (1+1/x)**x a 9-billion-digit rational
            if value in (sp.oo, -sp.oo):
                if not (abs(got) > 1e4 and (got.real > 0) == (value == sp.oo)):
                    return False
            else:
                want = complex(sp.N(value))
                if abs(got - want) > 1e-3 * (1 + abs(want)):
                    return False
        return True
    except SOFT_ERRORS:
        return False


TRIG_PERIOD = {sp.sin: 2 * sp.pi, sp.cos: 2 * sp.pi, sp.tan: sp.pi}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}


def exact_sign(e):
    """1, -1 or 0. None when SymPy can't settle the sign exactly."""
    try:
        e = sp.sympify(e)
        for z in (e, sp.simplify(e)):
            if z.is_zero:
                return 0
            if z.is_positive:
                return 1
            if z.is_negative:
                return -1
    except SOFT_ERRORS:
        pass
    return None


def _cmp(p, q) -> int:
    s = exact_sign(q - p)
    if s is None:
        raise ValueError("undecided")
    return s


def _trig_test_points(fn, c):
    # points where fn is known exactly: +-1 for sin and cos, c +- 1 for tan
    if fn is sp.sin:
        return [sp.pi / 2 + k * sp.pi for k in range(-3, 8)]
    if fn is sp.cos:
        return [k * sp.pi for k in range(-3, 9)]
    return [sp.atan(c + d) + k * sp.pi for k in range(-2, 4) for d in (1, -1)]


def trig_arcs(fn, c):
    """One period of fn(u) = c for fn = sin, cos or tan, from the unit circle. Gives the window start s,
    the roots in [s, s + period), the poles of tan, and for each arc between them a test point with the
    exact sign of fn - c. None if anything can't be decided exactly."""
    try:
        P = TRIG_PERIOD[fn]
        c = sp.sympify(c)
        if c.free_symbols or c.is_real is False:
            return None
        if fn is sp.tan:
            s = sp.atan(c)
            roots, poles = [s], [sp.pi / 2]
        else:
            above, below = exact_sign(c - 1), exact_sign(c + 1)
            if above is None or below is None:
                return None
            poles = []
            if above > 0 or below < 0:      # |c| > 1 is outside the range [-1, 1] of sin and cos
                s, roots = sp.S.Zero, []
            else:
                s = sp.asin(c) if fn is sp.sin else sp.acos(c)
                second = sp.pi - s if fn is sp.sin else 2 * sp.pi - s
                roots = [s] if sp.simplify((second - s) / P) in (0, 1) else [s, second]
        edges = [s] + [q for q in roots + poles if q != s] + [s + P]
        if any(_cmp(p, q) != 1 for p, q in zip(edges, edges[1:])):
            return None
        arcs = []
        for lo, hi in zip(edges, edges[1:]):
            for t in _trig_test_points(fn, c):
                sign = exact_sign(fn(t) - c)
                if sign in (1, -1) and _cmp(lo, t) == 1 and _cmp(t, hi) == 1:
                    arcs.append((lo, hi, t, sign))
                    break
            else:
                return None
        return {"period": P, "start": s, "roots": roots, "poles": poles, "edges": edges, "arcs": arcs}
    except SOFT_ERRORS:
        return None


def trig_eq_proof(fn, c, members) -> bool:
    """Exact proof that fn(u) = c holds exactly for members + n*period; undecided counts as failed."""
    try:
        u = sp.Symbol("u", real=True)
        a = trig_arcs(fn, c)
        if a is None or sp.simplify(fn(u + a["period"]) - fn(u)) != 0:
            return False

        def same_class(p, q):
            return sp.simplify((p - q) / a["period"]).is_integer is True

        return (all(any(same_class(r, m) for m in members) for r in a["roots"])
                and all(any(same_class(r, m) for r in a["roots"]) for m in members))
    except SOFT_ERRORS:
        return False


def trig_ineq_proof(fn, c, op, claim) -> bool:
    """Exact proof that {u : fn(u) op c} is `claim` repeated every period. claim is "none", "all" or
    (lo, hi, lo_open, hi_open) inside [s, s + period], s the first root.

    The unit circle gives all roots of fn(u) = c in one period (sin and cos are monotone on two arcs,
    tan between poles), so fn - c keeps one sign on each arc between them. This checks the period
    identity, every root and pole, and one exactly evaluated point per arc against the claim.
    Undecided counts as failed."""
    try:
        u = sp.Symbol("u", real=True)
        a = trig_arcs(fn, c)
        if a is None or sp.simplify(fn(u + a["period"]) - fn(u)) != 0:
            return False
        P, s = a["period"], a["start"]
        up, strict = op in (">", ">="), op in ("<", ">")

        def member(t):
            if claim in ("none", "all"):
                return claim == "all"
            lo, hi, lo_open, hi_open = claim
            left, right = _cmp(lo, t), _cmp(t, hi)
            return (left == 1 or (left == 0 and not lo_open)) and (right == 1 or (right == 0 and not hi_open))

        if claim == "all" and a["poles"]:
            return False
        if claim not in ("none", "all"):
            lo, hi, lo_open, hi_open = claim
            if not (_cmp(s, lo) >= 0 and _cmp(lo, hi) >= 0 and _cmp(hi, s + P) >= 0):
                return False
            if _cmp(lo, hi) == 0 and (lo_open or hi_open):
                return False
            if not all(any(_cmp(e, q) == 0 for q in a["edges"]) for e in (lo, hi)):
                return False
        for _, _, t, sign in a["arcs"]:
            if member(t) != ((sign > 0) if up else (sign < 0)):
                return False
        for r in a["roots"]:
            inside = member(r) or member(r + P) if r == s else member(r)    # the next period starts at s + P
            if inside == strict:
                return False
        return not any(member(q) for q in a["poles"])
    except SOFT_ERRORS:
        return False


def trig_isolate_ok(l, op, r, t, op2, c) -> bool:
    """`l op r` and `t op2 c` have the same solutions: l - r = k*(t - c) for a number k, and op2 is op
    flipped when k is negative."""
    try:
        k = sp.simplify((l - r) / (t - c))
        sign = exact_sign(k)
        return not k.free_symbols and sign in (1, -1) and op2 == (op if sign > 0 else _FLIP[op])
    except SOFT_ERRORS:
        return False
