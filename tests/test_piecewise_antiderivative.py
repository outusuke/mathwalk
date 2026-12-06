import pytest
import sympy as sp

from mathwalk import solve
from mathwalk.integral import _piecewise_antiderivative_agrees

x = sp.Symbol("x")


@pytest.mark.parametrize("q", ["integrate abs(x)", "integrate x*abs(x-1)", "integrate abs(x+2)"])
def test_piecewise_antiderivatives_are_sample_checked(q):
    s = solve(q)
    assert s.check == "sampled"
    assert s.answer.endswith("+ C")


def test_a_wrong_derivative_is_rejected():
    assert not _piecewise_antiderivative_agrees(sp.Piecewise((-x**2 / 2, x <= 0), (x**2, True)), sp.Abs(x), x)


def test_a_jump_at_the_break_is_rejected():
    assert not _piecewise_antiderivative_agrees(sp.Piecewise((-x**2 / 2, x <= 0), (x**2 / 2 + 1, True)), sp.Abs(x), x)


def test_a_correct_one_is_accepted():
    assert _piecewise_antiderivative_agrees(sp.Piecewise((-x**2 / 2, x <= 0), (x**2 / 2, True)), sp.Abs(x), x)
