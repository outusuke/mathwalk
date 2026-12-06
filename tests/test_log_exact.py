"""Log equation answers are checked with exact arithmetic, not by comparing numbers."""
import math
import warnings

import pytest
import sympy as sp

from mathwalk import solve
from mathwalk import verify as V
from mathwalk.parser import parse_equation

warnings.filterwarnings("ignore")
x = sp.Symbol("x")
QS = ["ln(x)=2", "ln(x+1)-ln(x)=1", "2log(x)=log(4x-3)", "log(x)+log(x-3)=log(4)", "ln(x)+ln(x-2)=1",
      "3ln(x)-ln(2)=ln(4)", "ln(x^2)=2", "ln(x)=ln(2x-1)", "ln(x)=-1", "ln(x)+ln(x+1)=ln(6)"]


def roots_of(s):
    return [sp.sympify(p.split("=", 1)[1], locals={"e": sp.E}) for p in s.answer.split("   or   ")] if s.answer != "No solution" else []


@pytest.mark.parametrize("q", QS)
def test_answer_is_exact_and_matches_the_original_equation(q):
    s = solve(q)
    assert s.check == "exact" and s.verified and all(st.verified for st in s.steps), s.pretty()
    eq = parse_equation(q)
    f = sp.lambdify(x, eq.lhs - eq.rhs, "math")
    roots = roots_of(s)
    for r in roots:                                          # sound: zero to 60 digits, and inside the domain
        assert abs(sp.N(eq.lhs.subs(x, r) - eq.rhs.subs(x, r), 60)) < 1e-50, (q, r)
    found = [float(sp.N(r)) for r in roots]
    prev = None
    for i in range(-3000, 3001):                             # complete: every sign change of f on [-30, 30] sits at a root
        t = i / 100
        try:
            v = f(t)
        except (ValueError, ZeroDivisionError, OverflowError):
            prev = None
            continue
        if isinstance(v, complex) or math.isnan(v):
            prev = None
            continue
        if prev is not None and prev[1] * v < 0:
            assert any(min(abs(r - prev[0]), abs(r - t)) <= 0.011 for r in found), (q, t)
        prev = (t, v)


def test_no_solution_is_still_no_solution():
    s = solve("ln(x)=ln(-x-1)")
    assert s.answer == "No solution" and s.check == "exact"


def test_when_the_exact_check_cannot_decide_the_answer_is_only_sampled(monkeypatch):
    real = V.is_zero
    monkeypatch.setattr(V, "is_zero", lambda d, **kw: False if not d.free_symbols else real(d, **kw))     # undecided on plain numbers
    s = solve("ln(x)=2")
    assert s.check == "sampled" and not s.verified
    check = [st for st in s.steps if st.rule == "check"][0]
    assert check.check == "sampled" and not check.verified


def test_an_undecided_domain_test_does_not_pass_as_exact(monkeypatch):
    monkeypatch.setattr(V, "exact_sign", lambda e: None)
    s = solve("ln(x)=2")
    assert not s.verified
