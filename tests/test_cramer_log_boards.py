import pytest

from mathwalk import solve


@pytest.mark.parametrize("q", ["3x+2y=16, 5x-4y=6", "x/2+y/3=4, x-y=1"])
def test_cramer_steps_are_boards(q):
    method = next(m for m in solve(q).methods if m["key"] == "cramer")
    steps = [st for st in method["steps"] if st.rule.startswith("cramer")]
    assert [st.rule for st in steps] == ["cramer_d", "cramer_dx", "cramer_dy", "cramer_solve"]
    for st in steps:
        assert all(f.get("board") for f in st.walk), (q, st.rule)
        assert "bd-op" in st.walk[1]["latex"] and "bd-res" in st.walk[-1]["latex"]


def test_cramer_marks_the_replaced_column_in_red():
    method = next(m for m in solve("3x+2y=16, 5x-4y=6").methods if m["key"] == "cramer")
    dx = next(st for st in method["steps"] if st.rule == "cramer_dx").walk[0]["latex"]
    assert dx.count("bd-op") == 2 and "bd-op" not in next(st for st in method["steps"] if st.rule == "cramer_d").walk[0]["latex"]


@pytest.mark.parametrize("q", ["log(x)+log(x-1)=1", "ln(x)=2", "log(x+2)+log(x)=log(3)"])
def test_log_equation_check_is_a_board(q):
    st = next(st for st in solve(q).steps if st.rule == "check")
    assert all(f.get("board") for f in st.walk if f["kind"] == "tex")
    assert "bd-res" in st.walk[-1]["latex"]
