import pathlib
import pytest
from mathwalk import solve
from mathwalk.walkthrough import ascii_frame

PROBLEMS = ["x^2-5x+6>0", "x^2-2>0", "x^3-4x>=0", "(x-1)^2<=0", "x^2+1<0", "x^2+1>0", "-2x+4>10",
            "3x-5<=7", "(x+1)/(x-3)<0", "(x-1)/(x+2)>=0", "x^2<=4", "x^4-5x^2+4<0"]


def lines(sol):
    for st in sol.steps:
        yield from st.walk
    for w in sol.alt_walks:
        yield from w["frames"]


@pytest.mark.parametrize("q", PROBLEMS)
def test_numline_frames_are_well_formed(q):
    sol = solve(q)
    assert sol.verified and sol.alt_walks
    for f in lines(sol):
        ascii_frame(f)
        if f["kind"] == "numline":
            assert len(f["intervals"]) == len(f["marks"]) + 1
            assert all(m["style"] in ("open", "closed", "hole") for m in f["marks"])
            assert all(i["state"] in ("plain", "active", "good", "bad") for i in f["intervals"])


def test_sign_table_has_one_test_per_interval_and_final_shading():
    sol = solve("x^2-5x+6>0")
    st = next(s for s in sol.steps if s.rule == "sign_table")
    nl = [f for f in st.walk if f["kind"] == "numline"]
    tested = [f for f in nl if f["callout"]]
    assert len(tested) == 3 and tested[0]["callout"]["text"].startswith("x = 1")
    last = nl[-1]
    assert [i["state"] for i in last["intervals"]] == ["good", "plain", "good"]
    assert all(m["style"] == "open" for m in last["marks"])


def test_inclusive_and_denominator_points():
    last = solve("(x-1)/(x+2)>=0").alt_walks[0]["frames"][0]
    assert [(m["label"], m["style"]) for m in last["marks"]] == [("-2", "open"), ("1", "closed")]
    sol = solve("(x+1)/(x-3)<0")
    st = next(s for s in sol.steps if s.rule == "sign_table")
    assert [m["style"] for m in st.walk[1]["marks"]] == ["open", "hole"]


def test_single_point_and_empty_and_all():
    pt = solve("(x-1)^2<=0").alt_walks[0]["frames"][0]
    assert pt["marks"] == [{"label": "1", "style": "closed"}] and [i["state"] for i in pt["intervals"]] == ["plain", "plain"]
    assert [i["state"] for i in solve("x^2+1<0").alt_walks[0]["frames"][0]["intervals"]] == ["plain"]
    assert [i["state"] for i in solve("x^2+1>0").alt_walks[0]["frames"][0]["intervals"]] == ["good"]


def test_linear_ray_matches_flipped_sign():
    f = solve("-2x+4>10").alt_walks[0]["frames"][0]
    assert f["marks"] == [{"label": "-3", "style": "open"}] and [i["state"] for i in f["intervals"]] == ["good", "plain"]


def test_viewer_dark_accent_is_not_overridden():
    html = (pathlib.Path(__file__).parents[1] / "mathwalk/web/index.html").read_text()
    light, dark = html.index("#viewer{--accent:#c01040"), html.index("#viewer{--accent:#ff6b8e}")
    assert dark > light, "the dark-mode pink must come after the light crimson (same specificity: later wins)"
