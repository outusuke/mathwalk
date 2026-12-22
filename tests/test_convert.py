import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("0.75 as a fraction", "3/4"), ("3/8 to decimal", "0.375"), ("1/3 as a decimal", "0.333…"),
                                   ("3/8 as a percent", "37.5%"), ("37.5% to fraction", "3/8"), ("0.375 to percent", "37.5%"),
                                   ("37.5% as a decimal", "0.375"), ("12% to fraction", "3/25"), ("2.5 to fraction", "5/2"),
                                   ("1/3 to percent", "33.333…%"), ("convert 7/20 to percent", "35%")])
def test_conversions(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_a_repeating_decimal_is_drawn_with_a_bar():
    assert "overline" in solve("1/3 as a decimal").answer_latex


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("37.5% to fraction", "1/3 as a decimal"):
        ui_solve(page, q)
        no_sideways_scroll(page)
