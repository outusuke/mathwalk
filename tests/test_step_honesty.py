import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("(x+1)^2=(x-1)^2+4x", "All real numbers (infinitely many solutions)"),
    ("(x+1)^2=(x-1)^2+4x+1", "No solution"),
    ("(x+1)^2=x^2+3x+2", "x = -1"),
    ("x^3+2x=x^3+8", "x = 4"),
])
def test_equal_higher_powers_cancel_in_their_own_step_and_everything_is_checked(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"
    assert s.steps[0].rule in ("cancel_higher_terms", "simplify_sides")
    assert "cancel_higher_terms" in [st.rule for st in s.steps]


def test_a_root_at_a_cancelled_denominator_is_rejected_in_a_checked_step():
    s = solve("x/x*x=0")
    assert s.answer == "No solution"
    assert s.steps[-1].rule == "reject_undefined"
    assert s.check == "exact"


def test_an_exponential_denominator_has_no_empty_restriction_step():
    s = solve("3^x+3^(-x)=2")
    assert s.answer == "x = 0"
    assert all(st.after.strip() != "x ≠" for st in s.steps)
    assert "restrictions" not in [st.rule for st in s.steps]
