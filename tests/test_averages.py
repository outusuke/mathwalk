import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("average of 4, 8, 15", "9"), ("mean of 2 4 6 9", "21/4"), ("median of 7, 1, 5", "5"),
                                   ("median of 8, 2, 4, 6", "5"), ("range of 3, -2, 10", "12"), ("mean of 1, 2", "3/2")])
def test_mean_median_range(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_a_decimal_form_is_offered_for_a_fraction():
    assert solve("mean of 2 4 6 9").alt_forms == ["As a decimal: 5.25"]


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("average of 4, 8, 15", "median of 8, 2, 4, 6"):
        ui_solve(page, q)
        no_sideways_scroll(page)
