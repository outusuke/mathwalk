import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("20% more than 50", "60"), ("20% less than 50", "40"), ("50 + 20%", "60"), ("50-20%", "40"),
                                   ("what percent is 15 of 60", "25%"), ("15 is what % of 60", "25%"),
                                   ("1 is what percent of 3", "100/3%"), ("7.5 is what % of 50", "15%")])
def test_percent_forms(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified
    assert all(f.get("board") for f in s.steps[0].walk)
    assert all(f.get("board") for a in s.alt_walks for f in a["frames"])


def test_repeating_decimal_has_no_rounded_board():
    s = solve("1 is what percent of 3")
    assert s.alt_walks == [] and s.alt_forms == ["As a decimal: 33.3333%"]


def test_plain_sums_are_untouched():
    assert solve("50 + 20").answer == "70"


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("20% more than 50", "what percent is 15 of 60"):
        ui_solve(page, q)
        no_sideways_scroll(page)
