import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("sin(x)/cos(x)", "tan(x)"),
    ("(sin(x)^2-1)/cos(x)", "-cos(x)"),
    ("(cos(x)^2-1)/sin(x)", "-sin(x)"),
    ("(e^(2x)-1)/(e^x+1)", "exp(x) - 1"),
    ("(ln(x)^2-1)/(ln(x)-1)", "log(x) + 1"),
])
def test_fractions_with_non_polynomial_parts_simplify_instead_of_crashing(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"


def test_the_undefined_point_of_the_original_is_mentioned():
    s = solve("(sin(x)^2-1)/cos(x)^2")
    assert s.answer == "-1"
    assert any("undefined where cos(x)" in n for n in s.alt_forms)


def test_no_note_when_the_answer_has_the_same_hole():
    assert solve("sin(x)/cos(x)").alt_forms == []
