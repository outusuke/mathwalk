import pytest

from mathwalk import solve

RULES = ("isolate_variable", "substitute", "solve_one_variable", "back_substitute")


@pytest.mark.parametrize("q", ["x^2+y^2=25, x+y=7", "y=x^2, x+y=2", "x^2+y^2=1, x+y=3", "x^2+y^2=2, x+y=2"])
def test_nonlinear_system_steps_are_boards(q):
    steps = [st for st in solve(q).steps if st.rule in RULES]
    assert {st.rule for st in steps} == set(RULES)
    for st in steps:
        assert all(f.get("board") for f in st.walk), (q, st.rule)
        assert "bd-res" in st.walk[-1]["latex"]


def test_each_value_is_put_back_in_red_and_the_result_is_green():
    walk = next(st for st in solve("x^2+y^2=25, x+y=7").steps if st.rule == "back_substitute").walk
    assert sum("bd-op" in f["latex"] for f in walk) == 2 and sum("bd-res" in f["latex"] for f in walk) == 2
