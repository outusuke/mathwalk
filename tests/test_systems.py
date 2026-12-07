import pytest
from mathwalk import solve


@pytest.mark.parametrize("q,ans", [
    ("x+y=5, x-y=1", "x = 3,  y = 2"),
    ("2x+3y=12; 4x-y=10", "x = 3,  y = 2"),
    ("y=2x+1, 3x+y=11", "x = 2,  y = 5"),
    ("3x+2y=16, 5x-4y=6", "x = 38/11,  y = 31/11"),
])
def test_unique(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified and s.steps[-1].rule == "check"


def test_none_and_infinite():
    assert solve("2x+3y=7, 4x+6y=10").answer == "No solution"
    assert solve("2x+3y=7, 4x+6y=14").answer.startswith("Infinitely many")


def test_line_and_curve_has_steps():
    s = solve("x^2+y=3, x+y=1")
    assert s.detailed and "x = 2, y = -1" in s.answer


def test_two_curves_fall_back():
    s = solve("x^2+y^2=25, x^2-y=5")
    assert not s.detailed and "x = 0, y = -5" in s.answer
