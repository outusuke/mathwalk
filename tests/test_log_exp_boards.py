import pytest

from mathwalk import solve


def _walks(q, rule):
    sol = solve(q)
    steps = [st for ss in [sol.steps] + [m["steps"] for m in sol.methods] for st in ss if st.rule == rule and st.walk]
    assert steps, (q, rule)
    return steps


@pytest.mark.parametrize("q,rule", [("3^x=5", "take_log"), ("2^x=8", "same_base"), ("4^x=8", "same_base"),
                                    ("sqrt(x+1)=x-1", "square_both_sides"), ("sqrt(x+3)+sqrt(x)=3", "square_both_sides"),
                                    ("log(x)+log(x-1)=1", "exponentiate")])
def test_log_exponent_and_square_steps_are_boards(q, rule):
    for st in _walks(q, rule):
        assert all(f.get("board") for f in st.walk), (q, rule)
        assert "bd-res" in st.walk[-1]["latex"]


def test_operation_is_red_and_equal_bases_are_crossed_out():
    assert "bd-op" in _walks("3^x=5", "take_log")[0].walk[1]["latex"]
    assert any("bd-cancel" in f["latex"] for f in _walks("2^x=8", "same_base")[0].walk)
    assert any("bd-cancel" in f["latex"] for f in _walks("log(x)+log(x-1)=1", "exponentiate")[0].walk)
