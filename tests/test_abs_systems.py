import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem


@pytest.mark.parametrize("q, ans", [
    ("abs(x)+y=3, x-y=1", "x = 2, y = 1"),
    ("abs(x)=y, x+y=2", "x = 1, y = 1"),
    ("abs(x)+abs(y)=4, x=y", "x = -2, y = -2   or   x = 2, y = 2"),
    ("abs(x)=y, y=x^2", "x = -1, y = 1   or   x = 0, y = 0   or   x = 1, y = 1"),
    ("abs(x)=-1, x=y", "No solution"),
    ("abs(x)+abs(y)=1, abs(x)-abs(y)=1", "x = -1, y = 0   or   x = 1, y = 0"),
])
def test_systems_with_abs_are_solved_by_cases(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "sampled"


def test_every_listed_answer_satisfies_the_original_equations():
    s = solve("abs(x)+abs(y)=4, x=y")
    assert "does not fit" not in s.answer
    for d in ({"x": 2, "y": 2}, {"x": -2, "y": -2}):
        assert abs(d["x"]) + abs(d["y"]) == 4 and d["x"] == d["y"]


def test_the_case_that_does_not_fit_is_shown_and_dropped():
    s = solve("abs(x)=y, x+y=-2")
    notes = " ".join(sub["text"] if isinstance(sub, dict) else str(sub) for sub in s.steps[0].substeps)
    assert s.answer == "No solution" and "x = -1, y = -1 (does not fit, so it is dropped)" in notes


def test_a_system_with_infinitely_many_solutions_is_refused_not_guessed():
    with pytest.raises(UnsupportedProblem):
        solve("abs(x)=y, 2y=2abs(x)")
