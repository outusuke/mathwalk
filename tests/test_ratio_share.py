import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("2:3 of 20", "8 and 12"), ("1:2:3 of 60", "10 and 20 and 30"),
                                   ("3 : 4 of 21", "9 and 12"), ("1:1 of 9", "9/2 and 9/2")])
def test_share_in_a_ratio(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("2:3 of 20", "1:2:3 of 60"):
        ui_solve(page, q)
        no_sideways_scroll(page)
