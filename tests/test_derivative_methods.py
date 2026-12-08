import pytest

from mathwalk import solve

QUOTIENTS = ["d/dx x/(x+1)", "d/dx (x^2+1)/(x-3)", "d/dx sin(x)/x", "d/dx x^2/(x+1)^3"]
POLYS = ["d/dx (x+1)(x+2)", "d/dx (x^2+1)^2", "d/dx (x+1)^3", "d/dx 3(x+1)(x-2)", "d/dx (2x+1)^5"]


@pytest.mark.parametrize("q", QUOTIENTS + POLYS)
def test_both_methods_are_verified(q):
    sol = solve(q)
    assert sol.verified and len(sol.methods) == 2
    for m in sol.methods:
        assert m["check"] == "exact", m["key"]
        assert all(st.verified for st in m["steps"]), [(m["key"], st.rule) for st in m["steps"] if not st.verified]


@pytest.mark.parametrize("q", QUOTIENTS)
def test_quotient_offers_the_product_rule(q):
    sol = solve(q)
    assert [(m["key"], m["default"]) for m in sol.methods] == [("quotient", True), ("product", False)]
    assert [m["title"] for m in sol.methods] == ["Using the quotient rule", "Using the product rule"]
    assert "quotient_rule" not in [s.rule for s in sol.methods[1]["steps"]]
    assert sol.methods[1]["steps"][0].rule == "product_rule"


def test_polynomial_product_offers_expanding():
    sol = solve("d/dx (x+1)(x+2)")
    assert [m["key"] for m in sol.methods] == ["product", "expand"]
    assert [m["title"] for m in sol.methods] == ["Using the product rule", "By expanding first"]
    steps = sol.methods[1]["steps"]
    assert steps[0].rule == "expand" and steps[0].after == "d/dx[x^2 + 3*x + 2]"
    assert sol.methods[0]["answer"] == sol.methods[1]["answer"] == "2*x + 3"


def test_power_of_a_sum_names_the_chain_rule():
    assert [m["title"] for m in solve("d/dx (x^2+1)^2").methods] == ["Using the chain rule", "By expanding first"]


def test_default_steps_are_unchanged():
    sol = solve("d/dx x/(x+1)")
    assert sol.steps[0].rule == "quotient_rule" and sol.steps == sol.methods[0]["steps"]


def test_answers_are_the_same_function():
    import sympy as sp
    x = sp.Symbol("x")
    for q in QUOTIENTS[:3] + POLYS:
        a, b = (sp.sympify(m["answer"].replace("^", "**"), locals={"x": x}) for m in solve(q).methods)
        assert sp.simplify(a - b) == 0, q


@pytest.mark.parametrize("q", ["d/dx x^2", "d/dx x^2 sin(x)", "d/dx x*e^x", "d/dx 5/x", "d/dx 1/(x^2+1)", "d/dx sin(2x)",
                               "d2/dx2 (x+1)(x+2)"])
def test_no_picker_when_there_is_one_natural_way(q):
    assert solve(q).methods == []
