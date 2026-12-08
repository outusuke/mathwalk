import pytest

from mathwalk import solve

SYSTEMS = ["x+y=5, 2x-y=1", "2x+3y=7, 4x-y=5", "x-2y=3, 3x+y=2", "3x+2y=12, 2x-5y=-11", "0.5x+y=3, x-y=0",
           "y=2x+1, 3x+y=11"]


def by_key(sol):
    return {m["key"]: m for m in sol.methods}


@pytest.mark.parametrize("q", SYSTEMS)
def test_every_method_is_verified_and_agrees(q):
    sol = solve(q)
    assert sol.verified and [m["key"] for m in sol.methods] == ["substitution", "elimination", "cramer"]
    for m in sol.methods:
        assert m["answer"] == sol.answer, m["key"]
        assert m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


def test_default_method_follows_the_old_choice():
    assert [m["key"] for m in solve("x+y=5, 2x-y=1").methods if m["default"]] == ["substitution"]
    assert [m["key"] for m in solve("3x+2y=12, 2x-5y=-11").methods if m["default"]] == ["elimination"]


def test_default_steps_are_unchanged():
    sol = solve("x+y=5, 2x-y=1")
    assert [s.rule for s in sol.steps][:2] == ["isolate_variable", "substitute"]
    assert sol.steps == by_key(sol)["substitution"]["steps"]


def test_forced_substitution_without_a_unit_coefficient():
    steps = by_key(solve("3x+2y=12, 2x-5y=-11"))["substitution"]["steps"]
    assert steps[0].rule == "isolate_variable" and "no fractions" not in steps[0].explain
    assert steps[0].after == "y = 6 - 3*x/2"


def test_cramer_steps():
    steps = by_key(solve("3x+2y=12, 2x-5y=-11"))["cramer"]["steps"]
    assert [s.rule for s in steps] == ["cramer_d", "cramer_dx", "cramer_dy", "cramer_solve", "check"]
    assert steps[0].after == "D = 3·(-5) − 2·2 = -19"
    assert steps[3].after == "x = 2   ;   y = 3"


def test_forced_elimination_when_substitution_is_the_default():
    steps = by_key(solve("x+y=5, 2x-y=1"))["elimination"]["steps"]
    assert [s.rule for s in steps] == ["scale_equations", "add_equations", "solve_one_variable", "back_substitute",
                                       "solve_one_variable", "check"]


@pytest.mark.parametrize("q", ["2x+y=5, 4x+2y=10", "2x+3y=6, 4x+6y=1", "x=3, x+y=5", "2x=6, 3y=9",
                               "x^2+y^2=1, y=x"])
def test_no_picker_when_only_one_method_makes_sense(q):
    assert solve(q).methods == []
