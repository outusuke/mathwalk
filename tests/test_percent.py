import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("15% of 80", "12"), ("80*15%", "12"), ("50% of 30", "15"), ("12.5% of 80", "10"),
                                   ("7% of 200", "14"), ("120% of 50", "60"), ("10% of 9", "9/10")])
def test_percent_of(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.steps[0].verified
    assert all(f.get("board") for f in s.steps[0].walk)


def test_other_ways_are_boards():
    titles = {a["title"]: a for a in solve("15% of 80").alt_walks}
    assert set(titles) == {"Another way: use the decimal", "Another way: start from 10%"}
    assert all(f.get("board") for a in titles.values() for f in a["frames"])
    assert "7% of 200" and [a["title"] for a in solve("7% of 200").alt_walks] == ["Another way: use the decimal"]


def test_phone_has_no_sideways_scroll(page, base):
    ui_solve(page, "15% of 80")
    no_sideways_scroll(page)
    assert page.locator(".ans").first.inner_text().strip().endswith("12")
