import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans, where", [
    ("1/(1/x+1/y)", "x*y/(x + y)", "x = 0, x + y = 0 or y = 0"),
    ("x/x", "1", "x = 0"),
    ("(x+4)/(x+4)", "1", "x + 4 = 0"),
    ("(a+b)/(a+b)", "1", "a + b = 0"),
    ("1/x*x", "1", "x = 0"),
    ("1/(1/x)", "x", "x = 0"),
])
def test_every_denominator_of_the_original_is_named(q, ans, where):
    s = solve(q)
    assert s.answer == ans
    assert any(n.endswith(f"undefined where {where}.") for n in s.alt_forms), s.alt_forms


@pytest.mark.parametrize("q", ["x-x", "0*x", "x^2+3x", "sin(x)/cos(x)"])
def test_no_note_when_there_is_no_lost_pole(q):
    assert not any("undefined where" in n for n in solve(q).alt_forms)


def test_plain_numbers_still_use_the_arithmetic_path():
    assert solve("2+3").type == "arithmetic"
