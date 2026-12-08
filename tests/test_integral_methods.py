import pytest

from mathwalk import solve

MULTI = ["integrate sin(x)cos(x)", "integrate (x+1)(x+2)", "integrate (2x+1)^3", "integrate exp(2x)",
         "integrate 1/(x(x+1))", "integrate cos(x)*exp(sin(x))", "integrate sin(x)cos(x) from 0 to pi/2",
         "integrate (x+1)(x+2) from 0 to 1"]


def titles(sol):
    return [m["title"] for m in sol.methods]


@pytest.mark.parametrize("q", MULTI)
def test_every_method_is_verified_and_has_a_distinct_title(q):
    sol = solve(q)
    assert sol.verified and len(sol.methods) >= 2
    assert len(set(titles(sol))) == len(sol.methods)
    for m in sol.methods:
        assert m["check"] == "exact", m["title"]
        assert all(st.verified for st in m["steps"]), [(m["title"], st.rule) for st in m["steps"] if not st.verified]


def test_first_method_is_the_default_with_unchanged_steps():
    sol = solve("integrate sin(x)cos(x)")
    assert [m["default"] for m in sol.methods] == [True, False]
    assert sol.steps == sol.methods[0]["steps"]
    assert sol.steps[0].rule == "u_substitution" and sol.answer == "-cos(x)^2/2 + C"


def test_two_substitutions_differ_by_a_constant():
    sol = solve("integrate sin(x)cos(x)")
    assert titles(sol) == ["By substitution (u = cos(x))", "By substitution (u = sin(x))"]
    assert sol.methods[1]["answer"] == "sin(x)^2/2 + C"


def test_substitution_or_expanding():
    sol = solve("integrate (2x+1)^3")
    assert titles(sol) == ["By substitution (u = 2*x + 1)", "By rewriting as 8*x^3 + 12*x^2 + 6*x + 1"]
    assert sol.methods[1]["steps"][0].rule == "rewrite"


def test_partial_fractions_are_offered_but_not_a_pointless_reshaping():
    assert titles(solve("integrate 1/(x(x+1))")) == ["By substitution (u = 1/x)", "By rewriting as -1/(x + 1) + 1/x"]


def test_definite_integrals_agree_on_the_value():
    sol = solve("integrate (x+1)(x+2) from 0 to 1")
    assert {m["answer"] for m in sol.methods} == {"23/6"} and sol.answer == "23/6"
    assert all(m["steps"][-1].rule == "evaluate_limits" for m in sol.methods)


@pytest.mark.parametrize("q", ["integrate x^2", "integrate x*exp(x)", "integrate 2x(x^2+1)^3", "integrate 1/(x^2-1)",
                               "integrate log(x)", "integrate exp(x)*sin(x)"])
def test_no_picker_when_the_rule_tree_has_one_route(q):
    assert solve(q).methods == []
