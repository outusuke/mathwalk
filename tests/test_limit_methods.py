import pytest

from mathwalk import solve

FINITE = ["lim x->2 (x^2-4)/(x-2)", "lim x->1 (x^3-1)/(x-1)", "lim x->2 (x^2-5x+6)/(x^2-4)"]
INFINITY = ["lim x->oo (3x^2+1)/(x^2-5)", "lim x->oo (2x+1)/(x-3)", "lim x->-oo (x^2+1)/(2x^2-3)",
            "lim x->oo (x+1)/(x^2+1)", "lim x->oo (x^2+1)/(x+1)"]


@pytest.mark.parametrize("q", FINITE + INFINITY)
def test_both_methods_are_verified_and_agree(q):
    sol = solve(q)
    assert sol.verified and len(sol.methods) == 2
    for m in sol.methods:
        assert m["answer"] == sol.answer and m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


@pytest.mark.parametrize("q", FINITE)
def test_finite_point_offers_factoring_then_lhopital(q):
    sol = solve(q)
    assert [(m["key"], m["default"]) for m in sol.methods] == [("factor", True), ("lhopital", False)]
    assert [m["title"] for m in sol.methods] == ["By factoring and cancelling", "Using L'Hôpital's rule"]


@pytest.mark.parametrize("q", INFINITY)
def test_infinity_offers_highest_power_then_lhopital(q):
    sol = solve(q)
    assert [(m["key"], m["default"]) for m in sol.methods] == [("highest_power", True), ("lhopital", False)]


def test_default_steps_are_unchanged():
    sol = solve("lim x->2 (x^2-4)/(x-2)")
    assert [s.rule for s in sol.steps] == ["indeterminate_form", "factor_and_cancel", "direct_substitution"]
    assert sol.steps == sol.methods[0]["steps"]


def test_lhopital_steps():
    steps = solve("lim x->2 (x^2-4)/(x-2)").methods[1]["steps"]
    assert [s.rule for s in steps] == ["indeterminate_form", "lhopital", "direct_substitution"]
    assert "L'Hôpital" in steps[0].explain and steps[1].after == "2*x"


def test_table_of_values_is_kept():
    assert solve("lim x->2 (x^2-4)/(x-2)").alt_walks[0]["title"] == "Table of values"


@pytest.mark.parametrize("q", ["lim x->3 x^2+1", "lim x->0 sin(x)/x", "lim x->0 1/x", "lim x->oo x*e^(-x)",
                               "lim x->0 (e^x-1)/x", "lim x->3 1/(x-3)", "lim x->0 (1-cos(x))/x^2"])
def test_no_picker_when_one_method_applies(q):
    assert solve(q).methods == []
