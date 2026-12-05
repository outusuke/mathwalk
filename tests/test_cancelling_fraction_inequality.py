import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("(x^2-1)/(x-1)>x+1", "No solution"),
    ("(x^2-1)/(x-1)<x+1", "No solution"),
    ("(x^2-1)/(x-1)>=x+1", "x < 1   or   x > 1"),
    ("(x^2-1)/(x-1)<=x+1", "x < 1   or   x > 1"),
    ("(x^3-1)/(x-1)>x^2+x+1", "No solution"),
])
def test_fraction_equal_to_the_other_side_except_at_its_pole(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"


def test_ordinary_rational_inequalities_still_use_the_sign_table():
    assert solve("(x^2-4)/(x-2)>3").steps[-1].rule == "write_answer"
