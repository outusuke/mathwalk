import pytest
from mathwalk import solve


@pytest.mark.parametrize("q,ans", [
    ("x^2-5x+6>0", "x < 2   or   x > 3"),
    ("2x+3<=11", "x <= 4"),
    ("-2x+4>10", "x < -3"),
    ("(x-1)/(x+2)>=0", "x < -2   or   x >= 1"),
    ("x^2<=4", "x >= -2 and x <= 2"),
    ("(x-1)^2<=0", "x = 1"),
    ("x^2+1<0", "No solution"),
])
def test_inequalities(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified and s.detailed


def test_negative_divisor_flips_sign():
    s = solve("-2x+4>10")
    assert "flips" in s.steps[-1].explain and s.steps[-1].substeps


def test_radicals_terminate_and_are_clean():
    s = solve("sqrt(50)+sqrt(8)")
    assert len(s.steps) <= 4 and s.answer == "7*sqrt(2)" and s.verified
    assert all(st.before != st.after for st in s.steps)
