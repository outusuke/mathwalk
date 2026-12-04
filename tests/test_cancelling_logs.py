import pytest

from mathwalk.engine import solve


@pytest.mark.parametrize("text, answer", [
    ("ln(x)+ln(2)=ln(2x)", "x > 0"),
    ("ln(x)=ln(x)", "x > 0"),
    ("ln(x^2)=2ln(x)", "x > 0"),
    ("ln(x)+ln(3)=ln(3x)+1", "No solution"),
])
def test_logs_that_cancel_are_an_identity_on_the_domain_or_never_true(text, answer):
    sol = solve(text)
    assert sol.answer == answer
    assert sol.check == "sampled"
