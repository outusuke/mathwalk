import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("(-8)^(1/3)", "-2"),
    ("(-8)^(2/3)", "4"),
    ("(-27)^(1/3)+1", "-2"),
    ("(-1/8)^(1/3)", "-1/2"),
    ("(-32)^(3/5)", "-8"),
    ("(-8)^(-1/3)", "-1/2"),
])
def test_odd_roots_of_negative_numbers_are_real(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"
    assert s.steps[0].rule == "real_root"


@pytest.mark.parametrize("q, ans", [("(-16)^(1/4)", "2*(-1)^(1/4)"), ("(-8)^0.5", "2*sqrt(2)*I"), ("2^(1/3)", "2^(1/3)")])
def test_even_roots_and_positive_bases_are_left_alone(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert all(st.rule != "real_root" for st in s.steps)


def test_it_agrees_with_how_an_equation_treats_the_cube_root():
    assert solve("x^(1/3)=-2").answer == "x = -8"
