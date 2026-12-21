import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("3/4 of 80", "60"), ("2/3 of 10", "20/3"), ("6/8 of 20", "15"), ("1/2 of 7", "7/2"),
                                   ("1/2 of 3/4", "3/8"), ("0.5 of 18", "9")])
def test_fraction_of_a_number(q, ans):
    assert solve(q).answer == ans


def test_whole_number_results_are_boards_with_a_second_way():
    s = solve("3/4 of 80")
    assert s.steps[0].verified and all(f.get("board") for f in s.steps[0].walk)
    assert [a["title"] for a in s.alt_walks] == ["Another way: multiply first"]
    assert all(f.get("board") for f in s.alt_walks[0]["frames"])


def test_other_sentences_with_of_are_untouched():
    assert solve("derivative of x^2").answer == "2*x"


def test_phone_has_no_sideways_scroll(page, base):
    ui_solve(page, "3/4 of 80")
    no_sideways_scroll(page)
