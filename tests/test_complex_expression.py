import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, answer", [
    ("(4+3i)(2-i)", "11 + 2*I"),
    ("(3+2i)+(5-7i)", "8 - 5*I"),
    ("(2+i)(2-i)", "5"),
    ("i^2", "-1"),
    ("i^3", "-I"),
    ("(1+i)^2", "2*I"),
    ("(1+i)/(1-i)", "I"),
    ("1/i", "-I"),
])
def test_arithmetic_with_i_reaches_a_plus_bi(q, answer):
    s = solve(q)
    assert s.answer == answer and s.verified


def test_product_shows_the_expansion_then_i_squared():
    s = solve("(4+3i)(2-i)")
    assert [st.rule for st in s.steps] == ["expand", "simplify"]
    assert "i^{2}" in s.steps[0].after_latex


def test_division_uses_the_conjugate():
    assert [st.rule for st in solve("(1+i)/(1-i)").steps] == ["conjugate", "expand", "simplify"]


def test_i_next_to_other_letters_stays_a_variable():
    assert "I" not in solve("i*x+i*x").answer
