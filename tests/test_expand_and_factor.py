import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("(x+2)^2", "x^2 + 4*x + 4"), ("(x-3)^2", "x^2 - 6*x + 9"), ("(x+2)(x+3)", "x^2 + 5*x + 6"),
                                   ("(2x-1)(x-3)", "2*x^2 - 7*x + 3")])
def test_brackets_are_multiplied_out_with_a_box(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified
    assert [st.rule for st in s.steps] == ["expand"]
    assert len(s.steps[0].walk) == 4 and all(f.get("board") for f in s.steps[0].walk)
    assert "array" in s.steps[0].walk[1]["latex"]


@pytest.mark.parametrize("q,ans", [("x^2+5x+6", "(x + 2)*(x + 3)"), ("x^2-9", "(x - 3)*(x + 3)"), ("2x^2+7x+3", "(x + 3)*(2*x + 1)"),
                                   ("x^2+4x+4", "(x + 2)^2"), ("6x^2+x-2", "(2*x - 1)*(3*x + 2)")])
def test_a_bare_quadratic_is_factored_with_the_pair_table(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified
    assert [st.rule for st in s.steps] == ["factor"]
    assert all(f.get("board") for f in s.steps[0].walk)
    assert "= 0" not in s.steps[0].walk[0]["latex"]


@pytest.mark.parametrize("q", ["x^2+1", "2x+3x", "x^2+x+1"])
def test_expressions_that_cannot_change_are_left_alone(q):
    assert not [st for st in solve(q).steps if st.rule == "factor"]


def test_other_polynomials_are_factored_too():
    assert solve("x^3-x").answer == "x*(x - 1)*(x + 1)"
    assert solve("x^2-y^2").answer == "(x - y)*(x + y)"


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("(2x-1)(x-3)", "6x^2+x-2", "(x+2)^2"):
        ui_solve(page, q)
        no_sideways_scroll(page)
