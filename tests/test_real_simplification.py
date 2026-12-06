import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("ln(e^x)", "x"),
    ("ln(e^(2x))", "2*x"),
    ("abs(x)^2", "x^2"),
    ("abs(x)*abs(x)", "x^2"),
    ("sqrt(x^4)", "x^2"),
    ("sqrt(x^2)", "Abs(x)"),
    ("sqrt(x^2+2x+1)", "Abs(x + 1)"),
    ("sqrt(4x^2)", "2*Abs(x)"),
])
def test_simplifications_that_hold_for_every_real_x(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"


@pytest.mark.parametrize("q", ["sqrt(x^2)", "sqrt(x^2-6x+9)"])
def test_the_square_root_of_a_square_keeps_its_absolute_value(q):
    # sqrt(x^2) = x only for x >= 0; a plain "x" here would be wrong for negative x
    assert "Abs" in solve(q).answer
