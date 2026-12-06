import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans, domain", [
    ("e^(ln(x))", "x", "x > 0"),
    ("e^(ln(x-3))", "x - 3", "x > 3"),
    ("sqrt(x)^2", "x", "x >= 0"),
    ("e^(2 ln(x))", "x^2", "x > 0"),
    ("sqrt(x-1)^2+2", "x + 1", "x >= 1"),
])
def test_a_simplified_form_that_exists_on_more_x_says_where_the_original_does(q, ans, domain):
    s = solve(q)
    assert s.answer == ans
    assert any(n.endswith(f"only {domain}.") for n in s.alt_forms), s.alt_forms


@pytest.mark.parametrize("q", ["ln(e^x)", "x^2+1", "2x+3x", "sqrt(x^2)", "ln(x)+ln(x)"])
def test_no_note_when_nothing_was_lost(q):
    assert not any("only" in n for n in solve(q).alt_forms)
