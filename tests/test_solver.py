import pytest
from mathwalk import solve, UnsupportedProblem


def check(problem, answer_contains, typ=None, **kw):
    sol = solve(problem, **kw)
    assert sol.verified, sol.pretty()
    assert all(s.verified for s in sol.steps), sol.pretty()
    assert answer_contains in sol.answer, sol.pretty()
    if typ:
        assert sol.type == typ
    return sol


# ---- arithmetic -----------------------------------------------------------
def test_arithmetic_order_of_operations():
    sol = check("3+4*(2-1)^2-6/3", "5", "arithmetic")
    assert len(sol.steps) >= 3


def test_arithmetic_fractions():
    check("1/2+1/3", "5/6", "arithmetic")


# ---- linear ---------------------------------------------------------------
def test_linear_basic():
    check("2x+3=11", "x = 4", "linear_equation")


def test_linear_both_sides():
    check("3(x-1)+2=5x-7", "x = 3", "linear_equation")


def test_linear_fraction_answer():
    check("4x=3", "x = 3/4", "linear_equation")


def test_linear_no_solution():
    check("2x+1=2x+5", "No solution")


def test_linear_infinite():
    check("2(x+1)=2x+2", "All real numbers")


# ---- quadratic ------------------------------------------------------------
def test_quadratic_factorable():
    sol = check("x^2-5x+6=0", "x = 2", "quadratic_equation")
    assert "x = 3" in sol.answer


def test_quadratic_formula_irrational():
    sol = check("x^2-2x-1=0", "sqrt(2)", "quadratic_equation")
    assert any(s.rule == "discriminant" for s in sol.steps)


def test_quadratic_complex():
    check("x^2+x+1=0", "I", "quadratic_equation")


def test_quadratic_not_in_standard_form():
    check("x^2=4", "x = -2", "quadratic_equation")


def test_quadratic_double_root():
    sol = check("x^2-6x+9=0", "x = 3", "quadratic_equation")
    assert sol.answer.count("x = 3") == 1


# ---- derivatives ----------------------------------------------------------
@pytest.mark.parametrize("problem,rule", [
    ("d/dx x^3", "power_rule"),
    ("d/dx 5x^2+3x", "sum_rule"),
    ("d/dx x^2*sin(x)", "product_rule"),
    ("d/dx sin(x)/x", "quotient_rule"),
    ("d/dx sin(x^2)", "chain_rule"),
    ("d/dx (3x+1)^5", "power_chain_rule"),
    ("d/dx exp(2x)", "chain_rule"),
    ("d/dx log(x)", "derivative_of_log"),
])
def test_derivative_rules_and_verified(problem, rule):
    sol = solve(problem)
    assert sol.verified, sol.pretty()
    assert any(s.rule == rule for s in sol.steps), sol.pretty()


# ---- misc -----------------------------------------------------------------
def test_simplify_expression():
    check("(x+1)^2-(x-1)^2", "4*x", "simplify_expression")


def test_cubic_has_steps():
    sol = solve("x^3-8=0")
    assert sol.detailed and sol.verified and len(sol.steps) > 2


def test_advanced_types():
    for q, ans in [("(x+1)/(x-2)=3", "x = 7/2"), ("sqrt(x+6)=x", "x = 3"),
                   ("2^x=8", "x = 3"), ("|x-2|=5", "x = -3   or   x = 7"),
                   ("x/2+1/3=5", "x = 28/3")]:
        sol = solve(q)
        assert sol.verified and sol.answer == ans, q


def test_multiple_variables_needs_var():
    with pytest.raises(UnsupportedProblem):
        solve("x+y=3")
    assert solve("x+y=3", var="x").check == "sampled"      # SymPy fallback, only sampled


def test_json_roundtrip():
    import json
    data = json.loads(solve("2x+3=11").to_json())
    assert data["answer"] == "x = 4" and data["steps"][0]["rule"]
