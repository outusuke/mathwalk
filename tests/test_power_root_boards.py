import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("2^5", "32"), ("(-2)^3", "-8"), ("5^2", "25"), ("3^8", "6561"),
                                   ("sqrt(72)", "6*sqrt(2)"), ("sqrt(49)", "7"), ("sqrt(50)", "5*sqrt(2)")])
def test_power_and_root_steps_are_boards(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified
    assert s.steps[0].walk and all(f.get("board") for f in s.steps[0].walk)


def test_a_root_that_cannot_be_simplified_is_left_alone():
    assert solve("sqrt(7)").answer == "sqrt(7)"


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("3^8", "sqrt(72)"):
        ui_solve(page, q)
        no_sideways_scroll(page)
