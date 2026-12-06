import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("derivative of abs(x)", "sign(x)"),
    ("derivative of abs(x^2-1)", "2*x*sign(x^2 - 1)"),
    ("derivative of abs(sin(x))", "cos(x)*sign(sin(x))"),
    ("derivative of abs(x)*x", "x*sign(x) + Abs(x)"),
    ("second derivative of abs(x)*x", "2*sign(x)"),
])
def test_derivative_of_abs_is_real_valued_and_checked(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"
    assert len(s.steps) < 15


@pytest.mark.parametrize("q", ["derivative of abs(x)", "derivative of abs(x)^3", "derivative of sqrt(abs(x))"])
def test_no_complex_analysis_leftovers(q):
    a = solve(q).answer
    assert "re(" not in a and "im(" not in a and "d/dx" not in a
