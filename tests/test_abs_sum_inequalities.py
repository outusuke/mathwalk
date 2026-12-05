import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("abs(x-5)+abs(x)<5", "No solution"),
    ("abs(x+3)+abs(x-3)>6", "x < -3   or   x > 3"),
    ("abs(x)+abs(x-1)<=1", "x >= 0 and x <= 1"),
    ("abs(x-1)+abs(x-3)>=2", "All real numbers"),
])
def test_sums_of_bars_are_solved_by_cases(q, ans):
    assert solve(q).answer == ans


def test_the_case_split_is_shown_and_not_overclaimed():
    s = solve("abs(x+3)+abs(x-3)>6")
    assert [st.rule for st in s.steps] == ["abs_breakpoints", "abs_cases", "combine_pieces"]
    assert s.check == "sampled"


def test_decimals_work_too():
    assert solve("abs(x-2)-abs(x+1)>0.5").answer == "x < 0.25"
