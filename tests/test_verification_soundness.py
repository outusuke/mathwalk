import pytest
import sympy as sp

from mathwalk import solve
from mathwalk.verify import is_zero

x = sp.Symbol("x")


def test_is_zero_does_not_assume_positive_logs():
    assert not is_zero(sp.log(x**2) - 2 * sp.log(x))
    assert is_zero(sp.log(x**2) - 2 * sp.log(x), positive_logs=True)


@pytest.mark.parametrize("q", ["sqrt(2)*x+1=4+x", "(1+sqrt(2))*x=3-sqrt(2)", "sqrt(2)x^2-2=0", "x^2-sqrt(3)x=0"])
def test_irrational_coefficients_verify_exactly(q):
    s = solve(q)
    assert s.check == "exact" and s.verified, s.pretty()


@pytest.mark.parametrize("q", ["ln(x)+ln(x-3)=ln(4)", "3ln(x)-ln(2)=ln(4)", "ln(x^2)=4"])
def test_log_solutions_stay_exact(q):
    assert solve(q).check == "exact"
