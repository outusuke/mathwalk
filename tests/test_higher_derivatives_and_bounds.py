import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem
from mathwalk.parser import ParseError


@pytest.mark.parametrize("q, ans", [
    ("d^2/dx^2 x^3", "6*x"),
    ("d2/dx2 x^3", "6*x"),
    ("d^3/dx^3 x^4", "24*x"),
    ("second derivative of x^3", "6*x"),
    ("3rd derivative of sin(x)", "-cos(x)"),
    ("d/dx 2*x", "2"),
    ("d/dx 3x^2", "6*x"),
])
def test_higher_derivatives(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified


def test_higher_derivative_steps_are_labelled_by_order():
    s = solve("d^2/dx^2 x^3")
    assert any(st.explain.startswith("(Second derivative)") for st in s.steps)


@pytest.mark.parametrize("q, exc", [("d^2/dx x^3", ParseError), ("d^9/dx^9 x", UnsupportedProblem)])
def test_bad_derivative_orders_are_refused(q, exc):
    with pytest.raises(exc):
        solve(q)


@pytest.mark.parametrize("q, ans", [
    ("∫_0^1 x^2 dx", "1/3"),
    ("∫_0^1 x^2", "1/3"),
    ("∫_{0}^{pi} sin(x) dx", "2"),
    ("∫_-1^2 x dx", "3/2"),
    ("∫_(0)^(1) x dx", "1/2"),
])
def test_integral_bounds_after_the_sign(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified


@pytest.mark.parametrize("q", ["∫ 0 to 1 x^2 dx", "∫_0^1 x dx from 0 to 1"])
def test_ambiguous_integral_limits_are_refused_not_misread(q):
    with pytest.raises(ParseError):
        solve(q)


@pytest.mark.parametrize("q, ans", [
    ("integrate 1/x", "log(Abs(x)) + C"),
    ("integrate 1/(x-1)", "log(Abs(x - 1)) + C"),
    ("integrate 2x/(x^2+1)", "log(x^2 + 1) + C"),
    ("integrate ln(x)", "x*log(x) - x + C"),
])
def test_antiderivative_logs_use_absolute_value_only_where_needed(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified


def test_definite_integral_across_negative_side_is_real():
    s = solve("integrate 1/x from -2 to -1")
    assert s.answer == "-log(2)" and s.verified
