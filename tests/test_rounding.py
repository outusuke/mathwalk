import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("round 3.14159 to 2 decimal places", "3.14"), ("round 847 to the nearest ten", "850"),
                                   ("round 847 to the nearest hundred", "800"), ("round 2.5 to the nearest whole number", "3"),
                                   ("round 7 to the nearest ten", "10"), ("round 0.996 to 2 decimal places", "1.00"),
                                   ("round 3.9 to 3 decimal places", "3.900"), ("round 950 to nearest hundred", "1000"),
                                   ("round 12.349 to the nearest tenth", "12.3"), ("round 1 to the nearest thousand", "0")])
def test_rounding(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("round 3.14159 to 2 decimal places", "round 847 to the nearest ten"):
        ui_solve(page, q)
        no_sideways_scroll(page)
