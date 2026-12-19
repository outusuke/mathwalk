import pytest

from mathwalk import solve

RULES = ("divide_both_sides", "complete_square", "move_constant", "solve_for_x")


@pytest.mark.parametrize("q", ["x^2+2x-3>0", "x^2-4x+1<=0", "-2x^2+8x-3>=0", "3x^2+6x-9<0"])
def test_completing_the_square_inequality_steps_are_boards(q):
    method = next(m for m in solve(q).methods if m["key"] == "square")
    steps = [st for st in method["steps"] if st.rule in RULES]
    assert {"complete_square", "move_constant", "solve_for_x"} <= {st.rule for st in steps}
    for st in steps:
        assert all(f.get("board") for f in st.walk), (q, st.rule)
        assert "bd-res" in st.walk[-1]["latex"]


def test_dividing_by_a_negative_number_flips_the_sign_on_the_board():
    steps = next(m for m in solve("-2x^2+8x-3>=0").methods if m["key"] == "square")["steps"]
    walk = next(st for st in steps if st.rule == "divide_both_sides").walk
    assert any("flips" in f["caption"] for f in walk)
