import pytest

from mathwalk import solve

KEYS = ["sign_table", "parabola", "square"]

INEQS = ["x^2-5x+6>0", "x^2-5x+6<0", "x^2-5x+6>=0", "x^2-5x+6<=0", "-x^2+4x-3>0", "-x^2+4x-3<=0", "x^2+1>0",
         "x^2+1<0", "x^2-2x+1>0", "x^2-2x+1>=0", "x^2-2x+1<0", "x^2-2x+1<=0", "2x^2+3x-2>=0", "x^2<4", "x^2>=9",
         "x^2-4x+1<0", "x^2+x+1>=0", "x^2>0", "x^2<=0", "-2x^2+8>0", "x^2+3x>10", "3x^2-2x-1>1"]


def by_key(sol):
    return {m["key"]: m for m in sol.methods}


@pytest.mark.parametrize("q", INEQS)
def test_every_method_is_verified_and_agrees(q):
    sol = solve(q)
    assert sol.verified and [m["key"] for m in sol.methods] == KEYS
    for m in sol.methods:
        assert m["answer"] == sol.answer and m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


def test_titles_and_default():
    sol = solve("x^2-5x+6>0")
    assert [m["title"] for m in sol.methods] == ["Using a sign table", "Using the parabola graph", "By completing the square"]
    assert [m["key"] for m in sol.methods if m["default"]] == ["sign_table"]
    assert sol.answer == "x < 2   or   x > 3"


def test_default_steps_are_unchanged():
    sol = solve("x^2-5x+6>0")
    assert [s.rule for s in sol.steps] == ["factor", "critical_points", "sign_table", "write_answer"]
    assert sol.steps == by_key(sol)["sign_table"]["steps"]


def test_parabola_steps():
    steps = by_key(solve("-x^2+4x-3>0"))["parabola"]["steps"]
    assert [s.rule for s in steps] == ["parabola_zeros", "parabola_direction", "parabola_read"]
    assert "opens downward" in steps[-2].explain and "between the zeros" in steps[-1].explain


def test_square_steps_flip_for_negative_a():
    steps = by_key(solve("-x^2+4x-3>0"))["square"]["steps"]
    assert steps[0].rule == "divide_both_sides" and "flips" in steps[0].explain and steps[0].after == "x^2 - 4*x + 3 < 0"
    assert [s.rule for s in steps][1:] == ["complete_square", "move_constant", "square_root", "split_absolute", "solve_for_x"]
    assert steps[2].after == "(x - 2)^2 < 1" and steps[4].after == "-1 < x - 2 < 1"


def test_square_with_no_real_zeros_is_decided_by_the_sign_of_a_square():
    steps = by_key(solve("x^2+1<0"))["square"]["steps"]
    assert steps[-1].rule == "square_sign" and steps[-1].after == "No solution"


def test_parabola_touching_the_axis():
    steps = by_key(solve("x^2-2x+1<=0"))["parabola"]["steps"]
    assert "vertex" in steps[-1].explain and steps[-1].after == "x = 1"


@pytest.mark.parametrize("q", ["2x+3>5", "x^3-x>0", "(x-1)/(x+2)>0", "x^2-4>x^2-9", "x^2+y>0"])
def test_no_picker_for_other_inequalities(q):
    try:
        sol = solve(q)
    except Exception:
        return
    assert sol.methods == []
