"""Equations linear in x whose other letters are parameters: x = formula, proved for every value of them."""
import pytest
import sympy as sp

from mathwalk import solve
from mathwalk import verify as V
from mathwalk.parser import parse_equation

x = sp.Symbol("x")


def parse_sides(q):
    eq = parse_equation(q)
    return eq.lhs, eq.rhs


@pytest.mark.parametrize("q, answer", [
    ("x+y=3", "x = 3 - y"),
    ("2x+y=3y-1", "x = y - 1/2"),
    ("3(x-a)=b", "x = a + b/3"),
    ("x/2+y=1", "x = 2 - 2*y"),
    ("-x+a*b=4", "x = a*b - 4"),
])
def test_linear_in_x_with_parameters(q, answer):
    s = solve(q, var="x")
    assert s.answer == answer and s.type == "linear_equation" and s.detailed
    assert s.check == "exact" and s.verified and all(st.verified for st in s.steps), s.pretty()
    lhs, rhs = parse_sides(q)
    value = sp.sympify(answer.split("=")[1])
    others = sorted((lhs - rhs).free_symbols - {x}, key=str)
    for k in range(-6, 7):                                  # against the original equation, not SymPy's solver
        env = {sym: sp.Rational(k + i, 3) for i, sym in enumerate(others)}
        f = lambda t: (lhs - rhs).subs(env).subs(x, t)
        assert f(value.subs(env)) == 0
        assert all(f(value.subs(env) + d) != 0 for d in (sp.Rational(1, 100), -1, 7))


def test_a_wrong_identity_is_not_verified(monkeypatch):
    monkeypatch.setattr(V, "is_zero", lambda d: False)
    s = solve("x+y=3", var="x")
    assert not s.verified and s.check == "none"


@pytest.mark.parametrize("q", ["y*x=6", "x^2=y"])
def test_other_parameter_forms_are_not_claimed_exact(q):
    s = solve(q, var="x")                                  # y*x=6 has no solution at y=0, so no formula holds for every y
    assert s.type == "equation_generic" and not s.verified
