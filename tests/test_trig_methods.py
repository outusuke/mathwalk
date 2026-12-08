import pytest

from mathwalk import solve

HOMOGENEOUS = ["sin(x)=cos(x)", "sin(x)-cos(x)=0", "sqrt(3)sin(x)+cos(x)=0", "3sin(x)-2cos(x)=0", "sin(2x)=cos(2x)"]
POLY = ["2sin(x)^2-sin(x)-1=0", "2cos(x)^2+cos(x)-1=0", "sin(x)^2=1/4", "sin(x)^2-1=0", "2sin(x)^2+sin(x)-3=0",
        "tan(x)^2-tan(x)=0"]


def titles(sol):
    return [m["title"] for m in sol.methods]


@pytest.mark.parametrize("q", HOMOGENEOUS + POLY)
def test_both_methods_are_verified_and_cover_the_same_angles(q):
    sol = solve(q)
    assert sol.verified and len(sol.methods) == 2
    for m in sol.methods:
        assert m["check"] == "exact", m["title"]
        assert all(st.verified for st in m["steps"]), [(m["title"], st.rule) for st in m["steps"] if not st.verified]


@pytest.mark.parametrize("q", HOMOGENEOUS)
def test_homogeneous_offers_dividing_by_cos(q):
    sol = solve(q)
    assert titles(sol) == ["By combining into one sine", "By dividing by cos"]
    assert [m["default"] for m in sol.methods] == [True, False]
    assert sol.methods[1]["steps"][0].rule in ("move_terms", "check_cos_zero")
    assert "divide_by_cos" in [s.rule for s in sol.methods[1]["steps"]]


def test_dividing_by_cos_gives_a_tangent_equation():
    m = solve("sin(x)=cos(x)").methods[1]
    assert [s.rule for s in m["steps"]] == ["check_cos_zero", "divide_by_cos", "inverse_trig", "add_periods"]
    assert m["steps"][1].after == "tan(x) = 1" and m["answer"] == "x = pi*n + pi/4   (n = any integer)"


def test_move_terms_step_when_the_equation_needs_rearranging():
    steps = solve("sin(x)+2cos(x)=0").methods[1]["steps"]
    assert steps[0].rule == "move_terms" and steps[2].after == "tan(x) = -2"


@pytest.mark.parametrize("q", POLY)
def test_polynomial_in_a_trig_value_offers_factoring(q):
    sol = solve(q)
    assert titles(sol)[1] == "By factoring" and titles(sol)[0].startswith("By substitution (u = ")
    assert sol.methods[1]["answer"] == sol.answer
    assert [s.rule for s in sol.methods[1]["steps"]][:2] == ["factor", "zero_product"]


def test_default_steps_are_unchanged():
    sol = solve("2sin(x)^2-sin(x)-1=0")
    assert [s.rule for s in sol.steps][:2] == ["substitute", "solve_for_u"]
    assert sol.steps == sol.methods[0]["steps"]


def test_factoring_shows_each_factor_as_its_own_trig_equation():
    steps = solve("2sin(x)^2-sin(x)-1=0").methods[1]["steps"]
    assert steps[0].after == "(sin(x) - 1)*(2*sin(x) + 1) = 0"
    assert steps[1].after == "2*sin(x) + 1 = 0   or   sin(x) - 1 = 0"


def test_a_rejected_value_is_explained_in_the_factoring_method():
    steps = solve("2sin(x)^2+sin(x)-3=0").methods[1]["steps"]
    assert any(s.rule == "out_of_range" for s in steps)


@pytest.mark.parametrize("q", ["sin(x)=1/2", "sin(x)+cos(x)=1", "tan(x)^2=3", "sin(x)cos(x)=0", "cos(x)=2",
                               "sin(x)^2+sin(x)+1=0"])
def test_no_picker_when_there_is_one_route(q):
    assert solve(q).methods == []
