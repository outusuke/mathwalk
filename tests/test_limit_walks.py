import re
import pytest
import sympy as sp
from mathwalk import solve

QS = ["lim x->2 (x^2-4)/(x-2)", "lim x->oo (3x^2+1)/(x^2-5)", "lim x->0 sin(x)/x", "lim x->0 1/x", "lim x->3 x^2+1",
      "lim x->0 (1-cos(x))/x^2", "limit of x/exp(x) as x->oo", "lim x->1 (x^3-1)/(x-1)", "lim x->0+ 1/x", "lim x->0- 1/x",
      "lim x->oo (2x+1)/(x-3)", "lim x->3 1/(x-3)", "lim x->-oo (x^2+1)/(2x^2-3)", "lim x->0 (e^x-1)/x",
      "lim x->2 (x^2-5x+6)/(x^2-4)", "lim x->oo x*e^(-x)"]


@pytest.mark.parametrize("q", QS)
def test_limit_pages_complete(q):
    s = solve(q)
    assert s.verified and s.detailed
    for st in s.steps:
        assert len(st.walk) >= 2
        for f in st.walk:
            assert f["kind"] == "tex" and f["latex"].strip() and f["caption"].strip(), (q, st.rule)
    assert s.alt_walks and s.alt_walks[0]["title"] == "Table of values"


def _last_numbers(frame):
    rows = [r.split("&") for r in frame["latex"].split(r"\\") if "&" in r and "hline" not in r and "f(" not in r]
    return rows


def test_table_values_converge_to_answer():
    for q, ans in [("lim x->2 (x^2-4)/(x-2)", 4), ("lim x->0 sin(x)/x", 1), ("lim x->oo (3x^2+1)/(x^2-5)", 3)]:
        fr = solve(q).alt_walks[0]["frames"]
        tab = fr[-2]
        vals = [float(r[1].replace(r"\end{array}", "").strip()) for r in _last_numbers(tab) if re.fullmatch(r"\s*-?[\d.]+\s*", r[1].replace(r"\end{array}", ""))]
        assert vals and abs(vals[-1] - ans) < 0.01 or abs(vals[len(vals) // 2] - ans) < 0.1, (q, vals)


def test_table_one_sided_and_dne():
    right = solve("lim x->0+ 1/x").alt_walks[0]["frames"]
    assert len(right) == 2 and "right" in right[0]["caption"]
    both = solve("lim x->0 1/x").alt_walks[0]["frames"]
    assert len(both) == 4 and "does not exist" in both[-1]["caption"]
    left_vals = both[0]["latex"]
    assert "-10" in left_vals and "-1000" in left_vals


def test_cancel_and_division_pages():
    st = next(s for s in solve("lim x->2 (x^2-4)/(x-2)").steps if s.rule == "factor_and_cancel")
    assert any(r"\cancel" in f["latex"] for f in st.walk)
    st = next(s for s in solve("lim x->oo (3x^2+1)/(x^2-5)").steps if s.rule == "limit_of_reciprocal_powers")
    assert any(r"\to 0" in f["latex"] for f in st.walk) and any(r"3 + \htmlClass{bd-res}{0}" in f["latex"] for f in st.walk)


def test_lhopital_title_and_pages():
    st = next(s for s in solve("lim x->0 sin(x)/x").steps if s.rule == "lhopital")
    assert st.title == "L'Hôpital's rule" and any("f'" in f["latex"] for f in st.walk)
