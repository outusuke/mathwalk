import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q, answer", [
    ("1 1/2 + 2 1/3", "23/6"), ("3 3/4 × 2", "15/2"), ("1 3/4 - 2 1/2", "-3/4"), ("-1 1/2 + 1/2", "-1"),
    ("2/3 ÷ 4/5", "5/6"), ("3 ÷ 4/5", "15/4"), ("2/3 ÷ 4", "1/6"),
])
def test_mixed_numbers_and_fraction_division_read_the_way_a_beginner_means_them(q, answer):
    assert solve(q).answer == answer


def test_algebra_with_a_number_before_a_fraction_is_untouched():
    assert solve("x^2 3/4").answer == "3*x^2/4"
    assert solve("2 x + 3 = 5").answer == "x = 1"


def _walk(q, word):
    return next((w for w in solve(q).alt_walks if word in w["title"]), None)


def test_mixed_numbers_get_a_board_that_changes_to_fractions_and_back():
    walk = _walk("1 1/2 + 2 1/3", "Mixed numbers")
    assert all(f.get("board") for f in walk["frames"])
    assert "bd-op" in walk["frames"][1]["latex"] and r"3\dfrac{5}{6}" in walk["frames"][-1]["latex"]


def test_fraction_division_gets_keep_change_flip():
    walk = _walk("2/3 ÷ 4/5", "keep, change, flip")
    assert all(f.get("board") for f in walk["frames"]) and "bd-op" in walk["frames"][1]["latex"]


def test_these_boards_show_inline_on_a_phone(page):
    ui_solve(page, "1 1/2 + 2 1/3", show_all=True)
    assert page.locator(".answer .board .bd-op").count() >= 1
    assert no_sideways_scroll(page)
