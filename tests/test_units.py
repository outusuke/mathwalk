import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("3 hours to minutes", "180 minutes"), ("2.5 km to m", "2500 m"), ("500 m to km", "0.5 km"),
                                   ("90 minutes to hours", "1.5 hours"), ("50 min in hours", "5/6 hours"), ("3 feet to inches", "36 in"),
                                   ("2 pounds to ounces", "32 oz"), ("1500 g to kg", "1.5 kg"), ("2 weeks to days", "14 days"),
                                   ("1/2 hour to minutes", "30 minutes"), ("0.75 L to ml", "750 ml")])
def test_unit_changes(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)


def test_a_repeating_answer_also_gets_a_decimal_form():
    assert solve("50 min in hours").alt_forms == ["As a decimal: 0.8333… hours"]


def test_units_of_different_kinds_are_not_changed():
    with pytest.raises(Exception):
        solve("3 kg to m")


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("3 hours to minutes", "500 m to km"):
        ui_solve(page, q)
        no_sideways_scroll(page)
