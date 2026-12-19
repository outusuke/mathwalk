import pytest

from mathwalk import solve

RULES = ("solve_polynomial", "solve_exponent", "solve_case", "solve_u", "back_substitute")


@pytest.mark.parametrize("q", ["x^4-5x^2+4=0", "x^6-7x^3-8=0", "x^3-8=0", "(x+1)/(x-1)=3", "sqrt(x)=x-2", "sqrt(x+3)+sqrt(x)=3",
                               "2^x=8", "3^x=5", "|x-2|=5"])
def test_solve_steps_are_boards(q):
    sol = solve(q)
    steps = [st for ss in [sol.steps] + [m["steps"] for m in sol.methods] for st in ss if st.rule in RULES and st.walk]
    assert steps
    for st in steps:
        tex = [f for f in st.walk if f["kind"] == "tex"]
        assert all(f.get("board") for f in tex), (q, st.rule)
        assert "bd-res" in tex[-1]["latex"], (q, st.rule)


def test_back_substituted_expression_is_shown_in_red_as_math():
    sol = solve("x^4-5x^2+4=0")
    walk = next(st for ss in [sol.steps] + [m["steps"] for m in sol.methods] for st in ss if st.rule == "back_substitute").walk
    assert any("bd-op" in f["latex"] and "x^{2}" in f["latex"] for f in walk)
