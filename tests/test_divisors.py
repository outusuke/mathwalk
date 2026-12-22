import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("gcd(12,18)", "6"), ("lcm(4,6)", "12"), ("gcd of 12 and 18", "6"),
                                   ("LCM of 4, 6 and 10", "60"), ("gcf(8, 12, 20)", "4"), ("gcd(7,13)", "1"),
                                   ("factors of 36", "1, 2, 3, 4, 6, 9, 12, 18, 36"), ("factors of 49", "1, 7, 49"),
                                   ("prime factors of 60", "2^2 × 3 × 5"), ("prime factors of 13", "13 is prime")])
def test_divisor_problems(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("lcm of 4, 6 and 10", "factors of 36", "prime factors of 60"):
        ui_solve(page, q)
        no_sideways_scroll(page)
