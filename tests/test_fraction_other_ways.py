import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


def _other(q, word):
    return next((w for w in solve(q).alt_walks if word in w["title"]), None)


@pytest.mark.parametrize("q, word", [
    ("3/4+1/6", "cross-multiply"), ("3/4-1/6", "cross-multiply"), ("1/2-3/4", "cross-multiply"),
    ("2/3*3/4", "cancel"), ("12/18", "prime factors"),
])
def test_each_fraction_job_offers_another_way_as_a_board(q, word):
    walk = _other(q, word)
    assert walk and all(f.get("board") for f in walk["frames"])
    assert "bd-res" in walk["frames"][-1]["latex"]


def test_no_other_way_when_nothing_cancels_or_it_is_already_simple():
    assert _other("2/3*5/7", "cancel") is None
    assert _other("5/7", "prime") is None
    assert _other("6/8*4/9", "prime") is None


def test_cross_multiply_shows_the_red_products_and_the_right_numbers():
    frames = _other("3/4+1/6", "cross-multiply")["frames"]
    assert "bd-op" in frames[1]["latex"] and r"\dfrac{22}{24}" in frames[2]["latex"]


def test_the_other_way_is_drawn_as_a_board_under_the_answer(page):
    ui_solve(page, "3/4+1/6", show_all=True)
    assert "Another way: cross-multiply" in page.inner_text(".answer")
    assert page.locator(".answer .board .bd-op").count() >= 1
    assert no_sideways_scroll(page)
