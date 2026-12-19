import pytest

from mathwalk import solve


def _steps(q, rule):
    sol = solve(q)
    found = [st for ss in [sol.steps] + [m["steps"] for m in sol.methods] for st in ss if st.rule == rule and st.walk]
    assert found, (q, rule)
    return found


@pytest.mark.parametrize("q,rule", [("x^3-x=0", "zero_product"), ("x^2-5x+6=0", "zero_product"), ("sin(x)^2=sin(x)", "zero_product"),
                                    ("2cos(x)^2-cos(x)=0", "zero_product"), ("|x-2|=5", "split_abs"), ("|x-2|=0", "split_abs"),
                                    ("x^2+2x-3>0", "split_absolute"), ("x^2-4x+1<=0", "split_absolute")])
def test_zero_product_and_abs_splits_are_boards(q, rule):
    for st in _steps(q, rule):
        assert all(f.get("board") for f in st.walk), (q, rule)
        assert "bd-res" in st.walk[-1]["latex"]


def test_abs_split_marks_the_plus_minus_in_red_and_lists_both_equations():
    walk = _steps("|x-2|=5", "split_abs")[0].walk
    assert "bd-op" in walk[1]["latex"]
    assert walk[-1]["latex"].count("bd-res") == 2
