import pytest
import sympy as sp
from mathwalk import solve


@pytest.mark.parametrize("q", ["integrate x^2 sin(x)", "∫ 3x^2+2x dx", "integrate cos(3x)",
                               "integrate x*exp(x)", "integrate 2x*(x^2+1)^3", "integrate 1/(x^2+1)"])
def test_indefinite_verified(q):
    s = solve(q)
    assert s.verified and s.detailed and s.answer.endswith("+ C") and s.steps[-1].rule == "check_by_derivative"


def test_definite():
    s = solve("integrate 1/(x^2+1) from 0 to 1")
    assert s.answer == "pi/4" and s.verified


def test_by_parts_and_substitution_are_named():
    assert any(st.rule == "integration_by_parts" for st in solve("integrate x*exp(x)").steps)
    s = solve("integrate cos(3x)")
    assert any(st.rule == "u_substitution" for st in s.steps)
    assert all("_u" not in st.before + st.after for st in s.steps)


def test_no_elementary_form_falls_back_safely():
    s = solve("integrate sin(x)/x")
    assert s.answer and (not s.detailed or s.verified)


def test_by_parts_shows_the_minus_before_the_new_integral():
    def parts(q):
        return [s.after for s in solve(q).steps if s.rule == "integration_by_parts"]
    assert parts("integrate x*exp(x)") == ["x*exp(x) − ∫ exp(x) dx"]
    assert parts("integrate ln(x)") == ["x*log(x) − ∫ 1 dx"]
    assert parts("integrate x^2*sin(x)") == ["-x^2*cos(x) − ∫ -2*x*cos(x) dx",
                                             "-2*x*sin(x) − ∫ -2*sin(x) dx"]


@pytest.mark.parametrize("q", ["integrate 1/(x*ln(x))", "integrate sin(x)*cos(x)", "integrate x*exp(x^2)"])
def test_internal_variable_names_never_reach_the_steps(q):
    sol = solve(q)
    for run in [sol.steps] + [m["steps"] for m in sol.methods]:
        for st in run:
            assert "_u" not in repr((st.explain, st.before, st.after, st.before_latex, st.after_latex, st.substeps, st.walk))
