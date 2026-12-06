import pytest

from mathwalk import solve
from mathwalk.parser import ParseError


@pytest.mark.parametrize("q", [
    "solve x+1=3", "find x: 2x=4", "x+1=3 for x", "simplify 2x+3x", "calculate 12*3", "2 plus 3",
    "half of 10", "10 percent of 50", "x squared = 9", "sinx = 1", "x^2 = four",
])
def test_words_are_refused_instead_of_becoming_products_of_letters(q):
    with pytest.raises(ParseError, match="recognise the word"):
        solve(q)


@pytest.mark.parametrize("q, ans", [
    ("2xy+3", "2*x*y + 3"),
    ("abc", "a*b*c"),
    ("sin x = 1", "x = 2*pi*n + pi/2   (n = any integer)"),
    ("pi x = 3", "x = 3/pi"),
    ("theta+1=3", "theta = 2"),
    ("2alpha=6", "alpha = 3"),
    ("arcsin(1/2)", "pi/6"),
    ("arctan(x)=1", "x = tan(1)"),
])
def test_ordinary_input_is_still_understood(q, ans):
    assert solve(q).answer == ans
