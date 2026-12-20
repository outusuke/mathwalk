import pytest

from mathwalk.engine import solve
from mathwalk.parser import ParseError
from test_web_smoke import base, browser, no_sideways_scroll, page  # noqa: F401


@pytest.mark.parametrize("text, words", [
    ("x=", "empty"), ("log(x)=", "empty"), ("d/dx", "empty"), ("2x+", "unfinished"), ("3+", "unfinished"),
    ("(x+1", "brackets"), ("x+1)", "brackets"),
])
def test_unreadable_input_gets_a_plain_message(text, words):
    with pytest.raises(ParseError) as err:
        solve(text)
    assert words in str(err.value) and "invalid syntax" not in str(err.value)


def _ask(page, text):
    page.goto(page.base)
    page.fill("#q", text)
    page.click("#go")
    page.wait_for_selector(".answer:not([hidden]), .step")


def test_a_bare_expression_says_there_is_nothing_to_simplify(page):
    _ask(page, "2x+3")
    assert "Nothing to simplify" in page.inner_text(".answer")
    _ask(page, "3/4+1/6")
    assert "Nothing to" not in page.inner_text("#out")
