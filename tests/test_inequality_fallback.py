import pytest
import sympy as sp

from mathwalk import solve, UnsupportedProblem
from mathwalk import verify as V

x = sp.Symbol("x")


@pytest.mark.parametrize("problem", ["exp(x)>x", "x*exp(x)>1", "x^x>2"])
def test_unsolved_by_sympy_refuses(problem):
    with pytest.raises(UnsupportedProblem):
        solve(problem)


def test_answer_contradicted_by_a_sample_refuses():
    # SymPy says "No solution", but x = -0.5 satisfies x^3 - x*exp(x) > 0
    with pytest.raises(UnsupportedProblem):
        solve("x^3-x*exp(x)>0")


def test_refuted_is_only_true_for_a_real_contradiction():
    l, r = x ** 3 - x * sp.exp(x), sp.Integer(0)
    assert V.ineq_refuted(sp.Gt, l, r, x, sp.S.EmptySet)
    assert not V.ineq_refuted(sp.Gt, 2 * x, sp.Integer(4), x, sp.Interval.open(2, sp.oo))


def test_test_point_outside_the_domain_falls_back_instead_of_crashing():
    assert solve("ln(x)>0").answer == "x > 1"
