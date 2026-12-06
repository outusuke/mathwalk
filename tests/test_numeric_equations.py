import mpmath
import pytest
import sympy as sp

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem
from mathwalk import numeric

x = sp.Symbol("x")


def numbers(answer):
    return [float(p.split("≈")[1]) for p in answer.split("   or   ")]


@pytest.mark.parametrize("q, f, guesses", [
    ("x*e^x=1", lambda t: t * mpmath.exp(t) - 1, [0.57]),
    ("x=cos(x)", lambda t: t - mpmath.cos(t), [0.74]),
    ("ln(x)=1/x", lambda t: mpmath.log(t) - 1 / t, [1.76]),
    ("e^x=x+2", lambda t: mpmath.exp(t) - t - 2, [-1.84, 1.15]),
    ("x^x=2", lambda t: t ** t - 2, [1.55]),
])
def test_decimal_roots_agree_with_an_independent_solver(q, f, guesses):
    s = solve(q)
    got = numbers(s.answer)
    assert len(got) == len(guesses)
    for g, want in zip(got, guesses):
        assert abs(g - float(mpmath.findroot(f, want))) < 1e-8


def test_a_simple_root_is_shown_exactly_and_proven_by_the_slope():
    s = solve("2^x+3^x=5")
    assert s.answer == "x = 1"
    assert s.check == "exact" and s.verified
    assert [st.rule for st in s.steps] == ["move_to_one_side", "monotone", "find_sign_change"]


def test_without_a_proof_of_completeness_the_answer_is_only_sampled_and_says_where_it_looked():
    s = solve("e^x=x+2")
    assert s.check == "sampled" and not s.verified
    assert any("between -50 and 50" in a for a in s.alt_forms)


def test_roots_of_tan_are_real_roots_and_a_pole_is_not_one():
    s = solve("tan(x)=x")
    got = numbers(s.answer.replace("x = 0", "x ≈ 0"))
    assert any(abs(g - 4.493409458) < 1e-8 for g in got)
    assert not any(abs(g - 1.5707963) < 1e-3 for g in got)
    assert all(abs(float(sp.tan(g)) - g) < 1e-3 for g in got)


def test_nothing_found_is_a_refusal_not_a_claim_of_no_solution():
    with pytest.raises(UnsupportedProblem):
        solve("x*e^x=-1")


def test_exact_cases_are_untouched():
    assert solve("2^x=8").answer == "x = 3"


def test_every_decimal_is_bracketed_by_exact_signs():
    f = sp.exp(x) - x - 2
    for lo, hi, _ in numeric._roots(f, x):
        assert numeric._bracketed(f, x, lo, hi) and hi - lo < sp.Rational(1, 10**12)


def test_other_letters_or_abs_are_declined_by_the_numeric_solver():
    a = sp.Symbol("a")
    assert numeric.solve_numeric(sp.Eq(x * sp.exp(x), a), x, "p") is None
    assert numeric.solve_numeric(sp.Eq(sp.Abs(x) * sp.exp(x), 1), x, "p") is None


def test_a_long_list_of_roots_is_cut_to_the_ten_closest_to_zero_and_says_so():
    s = solve("tan(x)=x")
    assert len(s.answer.split("   or   ")) == numeric.MOST
    assert any("more solutions" in a for a in s.alt_forms)
    assert s.check == "sampled"
    assert "x = 0" in s.answer and "4.493409458" in s.answer


def test_an_implicit_polynomial_root_also_gets_a_decimal():
    s = solve("x^5-x-1=0")
    assert any(a.startswith("In decimals: x ≈ 1.167303978") for a in s.alt_forms)
