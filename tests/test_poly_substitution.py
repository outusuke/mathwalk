import pytest

from mathwalk import solve

EQS = ["x^4-5x^2+4=0", "x^4-16=0", "x^4+3x^2+2=0", "x^4+4=0", "x^6-7x^3-8=0", "x^4-5x^2=0", "2x^4-3x^2-2=0",
       "x^4-4x^2+4=0", "x^4=81"]


@pytest.mark.parametrize("q", EQS)
def test_both_methods_are_verified_and_agree(q):
    sol = solve(q)
    assert sol.verified and [m["key"] for m in sol.methods] == ["factoring", "substitution"]
    for m in sol.methods:
        assert m["answer"] == sol.answer and m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


def test_titles_and_default():
    sol = solve("x^4-5x^2+4=0")
    assert [m["title"] for m in sol.methods] == ["By factoring", "By substitution"]
    assert [m["key"] for m in sol.methods if m["default"]] == ["factoring"]
    assert sol.answer == "x = -2   or   x = -1   or   x = 1   or   x = 2"


def test_default_steps_are_unchanged():
    sol = solve("x^4-5x^2+4=0")
    assert [s.rule for s in sol.steps][0] == "factor"
    assert sol.steps == sol.methods[0]["steps"]


def test_substitution_steps():
    steps = solve("x^4-5x^2+4=0").methods[1]["steps"]
    assert [s.rule for s in steps] == ["substitute", "solve_u", "back_substitute", "solve_case", "solve_case", "check"]
    assert steps[0].after == "u^2 - 5*u + 4 = 0" and steps[1].after == "u = 1   or   u = 4"
    assert steps[2].after == "x^2 = 1   or   x^2 = 4"


def test_cubic_substitution_for_x6():
    steps = solve("x^6-7x^3-8=0").methods[1]["steps"]
    assert steps[0].after == "u^2 - 7*u - 8 = 0" and steps[2].after == "x^3 = -1   or   x^3 = 8"


def test_moves_terms_first_when_the_right_side_is_not_zero():
    steps = solve("x^4=81").methods[1]["steps"]
    assert steps[0].rule == "move_terms" and steps[1].after == "u^2 - 81 = 0"


@pytest.mark.parametrize("q", ["x^4-2x^2-1=0", "x^3-x=0", "x^4-x=0", "x^4+x^3+1=0"])
def test_no_picker_otherwise(q):
    assert solve(q).methods == []
