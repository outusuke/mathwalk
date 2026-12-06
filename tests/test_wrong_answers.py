import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem


@pytest.mark.parametrize("q", ["integrate 1/x^2 from -1 to 1", "integrate 1/x from -1 to 1", "integrate 1/x from 1 to -1"])
def test_integral_across_a_singularity_is_refused(q):
    with pytest.raises(UnsupportedProblem):
        solve(q)


@pytest.mark.parametrize("q,ans", [("integrate 1/sqrt(x) from 0 to 1", "2"), ("integrate 1/x^2 from 1 to oo", "1"),
                                   ("integrate x^2 from 0 to 1", "1/3")])
def test_integrals_with_good_endpoints_still_work(q, ans):
    assert solve(q).answer == ans


def test_discontinuous_limit_does_not_use_substitution():
    s = solve("lim x->0 sign(x)")
    assert s.answer == "does not exist"
    assert all(st.rule != "direct_substitution" for st in s.steps)


def test_log_identity_is_true_on_its_domain():
    s = solve("ln(x^2)=2ln(x)")
    assert s.answer == "x > 0" and s.check == "sampled"


def test_three_halves_power_is_not_treated_as_a_square_root():
    assert solve("x^(3/2)=8").answer == "x = 4"


@pytest.mark.parametrize("q", ["(x^2+1)/x=0", "|x^2+1|=0"])
def test_real_solvers_do_not_return_complex_roots(q):
    assert "I" not in solve(q).answer
