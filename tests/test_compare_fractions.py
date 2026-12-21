import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q, answer", [
    ("3/4 > 5/7", "True"), ("3/4 < 5/7", "False"), ("2/3 >= 4/6", "True"),
    ("0.5 < 3/4", "True"), ("1/2+1/3 > 4/5", "True"), ("1/2 > 1/2", "False"),
])
def test_comparing_numbers_with_a_fraction_is_answered_true_or_false(q, answer):
    assert solve(q).answer == answer


def test_the_comparison_is_a_board_with_the_common_bottom_in_red():
    walk = solve("3/4 > 5/7").steps[0].walk
    assert all(f.get("board") for f in walk)
    assert "bd-op" in walk[1]["latex"] and r"\dfrac{21}{28}" in walk[2]["latex"] and "bd-res" in walk[-1]["latex"]


def test_plain_whole_number_comparisons_and_algebra_are_unchanged():
    with pytest.raises(ValueError, match="No variable"):
        solve("1<2")
    assert solve("x-x<1").answer == "All real numbers"
    assert solve("2x+3<7").answer.startswith("x")


def test_the_comparison_shows_on_a_phone(page):
    ui_solve(page, "3/4 > 5/7", show_all=True)
    assert "True" in page.inner_text(".answer")
    assert no_sideways_scroll(page)
