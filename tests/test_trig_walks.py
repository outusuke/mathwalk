import math
import pytest
from mathwalk import solve
from mathwalk.walkthrough import ascii_frame

QS = ["sin(x)=1/2", "cos(x)=-1/2", "tan(x)=1", "cos(2x)=0", "2sin(x)^2-sin(x)-1=0", "2cos(x)^2+cos(x)-1=0",
      "sin(2x+1)=1/2", "tan(x)=sqrt(3)", "3sin(x)=1", "cos(x)=1", "sin(x)=0"]


def circles(sol):
    return [f for st in sol.steps for f in st.walk if f["kind"] == "circle"]


@pytest.mark.parametrize("q", QS)
def test_trig_pages_well_formed(q):
    s = solve(q)
    assert s.check == "sampled" and not s.verified and s.detailed     # n is only tested over a range
    assert all(st.verified for st in s.steps)
    cs = circles(s)
    assert cs
    for f in cs:
        ascii_frame(f)
        assert f["guide"]["fn"] in ("sin", "cos", "tan") and f["caption"].strip()
        assert all(set(p) >= {"angle", "label", "state"} for p in f["points"])
    for st in s.steps:
        assert len(st.walk) >= 2 and st.walk[0]["kind"] == "tex" and st.walk[-1]["kind"] == "tex"


def test_points_really_satisfy_the_equation():
    """Every point drawn on the circle has the guide's value of sin / cos / tan."""
    fn = {"sin": math.sin, "cos": math.cos, "tan": math.tan}
    for q in ["sin(x)=1/2", "cos(x)=-1/2", "tan(x)=1", "3sin(x)=1", "2sin(x)^2-sin(x)-1=0"]:
        for st in solve(q).steps:
            for f in st.walk:
                if f["kind"] == "circle" and f["points"]:
                    g = f["guide"]
                    for p in f["points"]:
                        assert abs(fn[g["fn"]](p["angle"]) - g["value"]) < 1e-9, (q, p, g)


def test_sine_has_two_points_and_tan_one_family():
    st = next(s for s in solve("sin(x)=1/2").steps if s.rule == "second_angle")
    assert [p["label"] for p in st.walk[1]["points"]] == ["π/6", "5π/6"]
    per = next(s for s in solve("tan(x)=1").steps if s.rule == "add_periods")
    assert len(per.walk[1]["points"]) == 2 and per.walk[1]["turn"] == "π"
    per = next(s for s in solve("sin(x)=1/2").steps if s.rule == "add_periods")
    assert per.walk[1]["turn"] == "2π"


def test_linear_argument_shows_theta_label():
    c = circles(solve("cos(2x)=0"))[0]
    assert c["var"] == "θ = 2x"


def test_step_latex_is_not_garbled_plain_text():
    """Steps that show several equations must carry real LaTeX (joined by 'or'), not a pre-joined plain string."""
    for q in ["sin(x)=1/2", "cos(2x)=0", "2sin(x)^2-sin(x)-1=0", "sin(2x+1)=1/2"]:
        for st in solve(q).steps:
            for t in (st.before_latex, st.after_latex):
                assert "pi*" not in t and " or " not in t and "\\pi" in t or "pi" not in t, (q, st.rule, t)
