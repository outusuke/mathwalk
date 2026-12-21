import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("1/2+1/3+1/4", "13/12"), ("1/2+1/3-1/6", "2/3"), ("3/4-1/2+1/6", "5/12"),
                                   ("1/2+1/3+1/6", "1"), ("2+1/3+1/4", "31/12")])
def test_three_fractions_are_boards(q, ans):
    s = solve(q)
    assert s.answer == ans
    step = s.steps[0]
    assert step.walk and all(f.get("board") for f in step.walk)
    assert step.verified


def test_board_shows_the_common_bottom_and_green_result():
    s = solve("1/2+1/3+1/4")
    text = " ".join(f["latex"] for f in s.steps[0].walk)
    assert "bd-op" in text or "\\cdot 6" in text
    assert "\\dfrac{13}{12}" in text


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("1/2+1/3+1/4", "3/4-1/2+1/6+1/8"):
        ui_solve(page, q)
        no_sideways_scroll(page)
