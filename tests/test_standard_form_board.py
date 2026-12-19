import pytest

from mathwalk import solve


@pytest.mark.parametrize("q", ["x^2+3x=10", "x^2=3x+2", "(x+1)^2=2x+5", "x^2-4=-3x", "x(x-2)=0"])
def test_standard_form_step_is_a_board_in_every_method(q):
    for m in solve(q).methods:
        st = next(s for s in m["steps"] if s.rule == "standard_form")
        assert st.walk and all(f.get("board") for f in st.walk), (q, m["key"])
        assert "bd-res" in st.walk[-1]["latex"]


def _boards(q, rule):
    sol = solve(q)
    steps = [st for st in sol.steps if st.rule == rule]
    assert steps, (q, rule)
    return [f["latex"] for st in steps for f in st.walk if f["kind"] == "tex"], steps


@pytest.mark.parametrize("q,rule", [("x^2-5x+6=0", "factor"), ("2x^2+7x+3=0", "factor"), ("x^2+3x>10", "move_to_one_side"),
                                    ("x+y=5, x-y=1", "back_substitute"), ("2x+3y=7, 3x-2y=4", "back_substitute"),
                                    ("lim x->2 (x^2-4)/(x-2)", "direct_substitution"), ("lim x->1 (x^2+3)/(x+1)", "direct_substitution")])
def test_factor_move_back_substitute_and_limit_substitution_are_boards(q, rule):
    _tex, steps = _boards(q, rule)
    assert all(f.get("board") for st in steps for f in st.walk), (q, rule)
    assert "bd-res" in steps[0].walk[-1]["latex"]


def test_factor_board_marks_the_pair_that_works_and_substituted_values_are_red():
    tex, _ = _boards("x^2-5x+6=0", "factor")
    assert any("bd-res" in t and "checkmark" in t for t in tex)
    tex, _ = _boards("x+y=5, x-y=1", "back_substitute")
    assert any("bd-op" in t for t in tex)
