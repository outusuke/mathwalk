import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("log(x,2) = 3", "x = 8"),
    ("log(x,3)=2", "x = 9"),
    ("log(x,2)+log(x,2)=4", "x = 4"),
    ("arctan(x)=1", "x = tan(1)"),
    ("x^(3/2)=8", "x = 4"),
])
def test_a_fallback_answer_reads_x_equals_not_a_set(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert "{" not in s.answer and "{" not in s.steps[-1].after


def test_latex_matches_and_the_step_shows_the_same_text():
    s = solve("log(x,2) = 3")
    assert s.answer_latex == "x = 8"
    assert s.steps[-1].after == "x = 8"


def test_several_roots_are_listed_in_order():
    s = solve("x^5-5x^3+4x=0")
    assert s.answer.startswith("x = -2") and s.answer.count(" or ") >= 3
