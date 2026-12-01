"""Independent correctness checks. A step is only trusted if these pass."""
from __future__ import annotations

import sympy as sp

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


def is_zero(d) -> bool:
    return sp.simplify(sp.expand_log(sp.sympify(d), force=True)) == 0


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
    except Exception:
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
    except Exception:
        return False


def same_solutions(eq, expected, x) -> bool:
    try:
        return same_set(solution_set(eq, x), expected)
    except Exception:
        return False


def equiv(before, after, x, dom=CX) -> bool:
    try:
        return same_set(solution_set(before, x, dom), solution_set(after, x, dom))
    except Exception:
        return False


def implies(before, after, x, dom=CX) -> bool:
    # squaring and clearing denominators can add fake solutions, so equiv is too strong there
    try:
        return is_subset(solution_set(before, x, dom), solution_set(after, x, dom))
    except Exception:
        return False


def roots_are(eq, roots, x, dom=CX) -> bool:
    try:
        return same_set(solution_set(eq, x, dom), sp.FiniteSet(*roots))
    except Exception:
        return False


def has_no_solution(eq, x, dom=R) -> bool:
    try:
        return solution_set(eq, x, dom) == sp.S.EmptySet
    except Exception:
        return False


def satisfies(eq, x, value, tol=1e-9) -> bool:
    try:
        d = eq.lhs.subs(x, value) - eq.rhs.subs(x, value)
        if is_zero(d):
            return True
        return abs(complex(sp.N(d))) < tol
    except Exception:
        return False


def same_expr(a, b) -> bool:
    try:
        return sp.simplify(a - b) == 0
    except Exception:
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
    except Exception:
        return False


def lin_implies(before, derived, syms) -> bool:
    """Every derived equation lies in the row space of before."""
    try:
        ma = _aug(before, syms)
        return all(ma.rank() == ma.col_join(_aug([d], syms)).rank() for d in derived)
    except Exception:
        return False


def ineq_agrees(rel, l, r, x, answer_set) -> bool:
    """Sampled, not a proof. For the SymPy fallback, where no exact check exists."""
    pts = [sp.Rational(k, 2) for k in range(-40, 41)] + [sp.sqrt(2), -sp.sqrt(2), sp.pi, -sp.pi, sp.E]
    seen = 0
    try:
        for t in pts:
            v = rel(l.subs(x, t), r.subs(x, t))
            if v not in (sp.true, sp.false):
                continue                      # pole or complex: skip
            inside = answer_set.contains(t)
            if inside not in (sp.true, sp.false):
                return False
            if (v == sp.true) != (inside == sp.true):
                return False
            seen += 1
        return seen > 0
    except Exception:
        return False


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
    except Exception:
        return False


def _eq_agrees(eq, x, answer_set) -> bool:
    pts = [sp.Rational(k, 2) for k in range(-40, 41)] + [sp.sqrt(2), -sp.sqrt(2), sp.pi, -sp.pi, sp.E]
    seen = 0
    try:
        if isinstance(answer_set, sp.FiniteSet) and not all(satisfies(eq, x, r) for r in answer_set):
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
    except Exception:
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
            got = None
            for k in (6, 9):
                t = s * sp.Integer(10) ** k if a in (sp.oo, -sp.oo) else a + s * sp.Rational(1, 10 ** k)
                got = complex(sp.N(f.subs(x, t), 30))
            if value in (sp.oo, -sp.oo):
                if not (abs(got) > 1e4 and (got.real > 0) == (value == sp.oo)):
                    return False
            else:
                want = complex(sp.N(value))
                if abs(got - want) > 1e-3 * (1 + abs(want)):
                    return False
        return True
    except Exception:
        return False
