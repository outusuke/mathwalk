from fractions import Fraction as F

from mathwalk import solve
from mathwalk import walkthrough as wt


def kinds(q):
    return [f["kind"] for f in solve(q).steps[0].walk]


def test_fraction_addition_uses_bars_with_intro_and_outro():
    s = solve("1/2+1/3")
    st = s.steps[0]
    assert st.title == "Add the fractions" and s.answer == "5/6" and s.verified
    assert [f["kind"] for f in st.walk] == ["tex", "fracbar", "fracbar", "fracbar", "tex"]
    last = st.walk[3]["rows"][-1]
    assert last["label"] == "5/6" and sum(sg["n"] for sg in last["segs"]) == 5 and last["q"] == 6


def test_fraction_bars_subtract_and_simplify():
    fr = wt.fraction_addsub(F(3, 4), F(-1, 6))
    assert fr[-1]["rows"][-1]["segs"] == [{"n": 7, "c": "a"}, {"n": 2, "c": "x"}]     # 9/12 - 2/12 = 7/12
    fr = wt.fraction_addsub(F(1, 2), F(1, 6))                                          # 3/6 + 1/6 = 4/6 = 2/3
    assert "4/6 = 2/3" in fr[-1]["callout"]["text"]
    assert solve("3/4-1/6").steps[0].title == "Subtract the fractions"


def test_fraction_bars_are_skipped_when_unreadable_or_not_fractions():
    assert wt.fraction_addsub(F(5, 6), F(7, 8)) is None          # denominator 24 is too fine to draw
    assert wt.fraction_addsub(F(1, 2), F(3)) is None
    assert "fracbar" not in kinds("5/6+7/8") and "fracbar" not in kinds("1/2+3")


def test_fraction_multiplication_area_model():
    s = solve("2/3*3/4")
    st = s.steps[0]
    assert st.title == "Multiply the fractions" and s.answer == "1/2" and s.verified
    areas = [f for f in st.walk if f["kind"] == "fracarea"]
    assert len(areas) == 4 and areas[-1]["p1"] * areas[-1]["p2"] == 6 and areas[-1]["q1"] * areas[-1]["q2"] == 12
    assert [f["kind"] for f in solve("1/2*1/3").steps[0].walk].count("fracarea") == 3     # nothing to simplify


def test_decimals_do_not_get_fraction_bars():
    assert "fracbar" not in kinds("0.5+0.25") and "grid" in kinds("0.5+0.25")


def test_multiplication_step_reads_like_a_fraction_product():
    st = solve("2/3*3/4").steps[0]
    assert st.explain == "Multiply the fractions: 2/3 × 3/4 = 1/2." and st.walk[0]["latex"] == r"\frac{2}{3} \cdot \frac{3}{4}"
    assert "3/4" in solve("3/4*2/5").steps[0].explain and "2/5" in solve("3/4*2/5").steps[0].explain   # lowest-terms pairing
