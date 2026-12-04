import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("0.1x+0.2=0.3", "x = 1"),
    ("x/2+0.3=1.1", "x = 1.6"),
    ("0.3x=0.1", "x = 1/3"),
    ("x^2=2.25", "x = -1.5   or   x = 1.5"),
    ("1.5x>3", "x > 2"),
    ("0.1x+0.2y=0.3, x+y=1.5", "x = 0,  y = 1.5"),
    ("0.1x+0.2y=0.3, 0.3x+0.1y=0.5", "x = 1.4,  y = 0.8"),
    ("2.5x+y=10, x-y=1", "x = 22/7,  y = 15/7"),
    ("lim x->0 (1.5x)/x", "1.5"),
])
def test_decimals_in_any_problem_are_exact(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact" and s.verified


def test_decimals_never_leak_binary_float_noise():
    text = solve("0.1x+0.2y=0.3, x+y=1.5").pretty()
    assert "e-16" not in text and "0000" not in text


def test_no_decimals_means_no_decimal_mode():
    assert solve("x/2+1/4=1").answer == "x = 3/2"
