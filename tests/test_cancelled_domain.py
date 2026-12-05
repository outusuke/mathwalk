import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("x/x=1", "All real numbers except x = 0"),
    ("x*(1/x)=1", "All real numbers except x = 0"),
    ("1/x-1/x=0", "All real numbers except x = 0"),
    ("x/x+x=x+1", "All real numbers except x = 0"),
    ("(x+4)/(x+4)>-3", "All real numbers except x = -4"),
    ("x/x>=1", "All real numbers except x = 0"),
    ("(x^2-1)/(x-1)=x+1", "All real numbers except x = 1"),
])
def test_a_cancelled_denominator_still_excludes_its_zero(q, ans):
    assert solve(q).answer == ans


@pytest.mark.parametrize("q", ["x/x*x=0", "x/x<0", "x-x>1"])
def test_nothing_satisfies_these(q):
    assert solve(q).answer == "No solution"


def test_cancelled_unknown_in_an_inequality_is_not_a_missing_variable():
    assert solve("x-x<1").answer == "All real numbers"


def test_a_constant_comparison_without_any_letter_still_has_no_variable():
    with pytest.raises(ValueError, match="No variable"):
        solve("1<2")


def test_generic_step_does_not_show_sympy_repr():
    s = solve("(x^2-1)/(x-1)=x+1")
    assert "Union" not in s.answer and all("Union" not in st.after for st in s.steps)


@pytest.mark.parametrize("q, ans", [
    ("x/x*x>=0", "x > 0"),
    ("x/x*x<=0", "x < 0"),
    ("x/x*x>-1", "x > -1 and x < 0   or   x > 0"),
    ("x*(1/x)*(x-2)<0", "x < 0   or   x > 0 and x < 2"),
])
def test_inequality_answers_lose_the_cancelled_point(q, ans):
    assert solve(q).answer == ans


def test_a_hole_outside_the_answer_changes_nothing():
    assert solve("x/x*x>1").answer == "x > 1"
