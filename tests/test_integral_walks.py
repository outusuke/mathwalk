import pytest
from mathwalk import solve

QS = ["integrate x^2 sin(x)", "integrate x*exp(x)", "integrate cos(3x)", "integrate 2x*(x^2+1)^3", "integrate x^3 from 0 to 2",
      "integrate 1/x^2 from 1 to 3", "integrate sqrt(x)", "integrate x*ln(x)", "integrate exp(2x) from 0 to 1",
      "integrate sin(x)*cos(x)", "integrate 1/(x^2+1) from 0 to 1", "∫ 3x^2+2x dx"]


@pytest.mark.parametrize("q", QS)
def test_every_integral_page_has_content(q):
    s = solve(q)
    assert s.verified and s.detailed
    for st in s.steps:
        assert len(st.walk) >= 2
        for f in st.walk:
            assert f["kind"] == "tex" and f["latex"].strip() and f["caption"].strip(), (q, st.rule, f)


def test_by_parts_table_pages():
    st = next(s for s in solve("integrate x^2 sin(x)").steps if s.rule == "integration_by_parts")
    tex = [f["latex"] for f in st.walk]
    assert any("u = x^{2}" in t and "dv" in t for t in tex)
    assert any("du = 2 x" in t for t in tex) and any("v = - \\cos" in t for t in tex)
    assert any("\\left(x^{2}\\right)\\cdot" in t for t in tex)          # substituted into u·v − ∫ v du


def test_usub_shows_u_du_dx():
    st = next(s for s in solve("integrate cos(3x)").steps if s.rule == "u_substitution")
    tex = [f["latex"] for f in st.walk]
    assert "u = 3 x" in tex and "du = 3\\,dx" in tex and any("\\frac{du}{3}" in t for t in tex)


def test_back_substitution_and_combine_are_not_blank():
    s = solve("integrate cos(3x)")
    back = next(x for x in s.steps if x.rule == "back_substitute")
    assert back.before and "u" in back.before_latex and back.walk[1]["latex"].startswith("u =")
    assert all(x.before_latex for x in s.steps if x.rule == "combine")


def test_definite_limits_pages():
    st = solve("integrate x^3 from 0 to 2").steps[-1]
    assert st.rule == "evaluate_limits" and st.title == "Evaluate at the limits" and len(st.walk) == 4
    assert st.before_latex.startswith("\\left[")
