import pytest

from mathwalk import solve


@pytest.mark.parametrize("q", ["x^2+3x=10", "x^2=3x+2", "(x+1)^2=2x+5", "x^2-4=-3x", "x(x-2)=0"])
def test_standard_form_step_is_a_board_in_every_method(q):
    for m in solve(q).methods:
        st = next(s for s in m["steps"] if s.rule == "standard_form")
        assert st.walk and all(f.get("board") for f in st.walk), (q, m["key"])
        assert "bd-res" in st.walk[-1]["latex"]
