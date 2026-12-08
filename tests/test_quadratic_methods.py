import pytest

from mathwalk import solve

KEYS = ["factoring", "formula", "pq", "square"]

EQUATIONS = ["x^2-5x+6=0", "2x^2+3x-2=0", "x^2-4x+1=0", "x^2+4=0", "x^2+x+1=0", "x^2-2x+1=0",
             "3x^2-6x=0", "x^2=0", "x^2+3x=10", "-x^2+5x-6=0", "0.5x^2-2x+1.5=0"]


def methods(sol):
    return {m["key"]: m for m in sol.methods}


@pytest.mark.parametrize("q", EQUATIONS)
def test_every_method_is_verified_and_agrees(q):
    sol = solve(q)
    assert sol.verified
    for m in sol.methods:
        assert m["answer"] == sol.answer, m["key"]
        assert m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


def test_all_four_methods_for_a_factorable_quadratic():
    sol = solve("x^2-5x+6=0")
    assert [m["key"] for m in sol.methods] == KEYS
    assert [m["title"] for m in sol.methods] == ["By factoring", "Using quadratic formula",
                                                 "Using PQ formula", "By completing the square"]
    assert [m["key"] for m in sol.methods if m["default"]] == ["factoring"]
    assert sol.answer == "x = 2   or   x = 3"


def test_default_steps_are_unchanged():
    sol = solve("x^2-5x+6=0")
    assert [s.rule for s in sol.steps] == ["factor", "zero_product", "solve_factors", "check"]
    assert sol.steps == methods(sol)["factoring"]["steps"]


def test_no_factoring_when_it_does_not_factor():
    sol = solve("x^2-4x+1=0")
    assert [m["key"] for m in sol.methods] == ["formula", "pq", "square"]
    assert [m["key"] for m in sol.methods if m["default"]] == ["formula"]
    assert sol.answer == "x = 2 - sqrt(3)   or   x = sqrt(3) + 2"


def test_completing_the_square_steps():
    steps = methods(solve("x^2-5x+6=0"))["square"]["steps"]
    assert [s.rule for s in steps] == ["move_constant", "complete_square", "perfect_square", "square_root",
                                       "solve_for_x", "check"]
    assert steps[2].after == "(x - 5/2)^2 = 1/4"
    assert steps[3].after == "x - 5/2 = -1/2   or   x - 5/2 = 1/2"


def test_pq_formula_divides_by_a_first():
    steps = methods(solve("2x^2+3x-2=0"))["pq"]["steps"]
    assert [s.rule for s in steps] == ["divide_both_sides", "pq_formula", "pq_radicand", "simplify_roots", "check"]
    assert steps[0].after == "x^2 + 3*x/2 - 1 = 0"
    assert steps[2].after == "x = −(3/4) ± √(25/16)"


def test_pq_formula_skips_division_when_a_is_one():
    steps = methods(solve("x^2-5x+6=0"))["pq"]["steps"]
    assert steps[0].rule == "pq_formula"


def test_complex_roots_in_every_method():
    sol = solve("x^2+4=0")
    assert sol.answer == "x = -2*I   or   x = 2*I"
    assert [m["key"] for m in sol.methods] == ["formula", "pq", "square"]
    assert any("complex" in s.explain for s in methods(sol)["square"]["steps"])


def test_repeated_root_has_one_solution_in_every_method():
    sol = solve("x^2-2x+1=0")
    assert {m["answer"] for m in sol.methods} == {"x = 1"}


def test_formula_note_matches_the_discriminant_when_forced_on_a_factorable_equation():
    steps = methods(solve("x^2-5x+6=0"))["formula"]["steps"]
    assert "perfect square" in steps[1].explain and "irrational" not in steps[1].explain


def test_methods_are_in_the_json():
    import json
    d = json.loads(solve("x^2-5x+6=0").to_json())
    assert len(d["methods"]) == 4 and d["methods"][0]["steps"][0]["rule"] == "factor"


@pytest.mark.parametrize("q", ["2x+3=11", "x^2-5x+6>0", "x^3-1=0", "d/dx x^2", "(x^2-4)/(x-2)=0"])
def test_other_problems_have_no_method_picker(q):
    assert solve(q).methods == []
