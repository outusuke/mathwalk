import pytest

from mathwalk import solve
from mathwalk.parser import ParseError


@pytest.mark.parametrize("q", ["2x=3,5", "2x+3=11,5", "1<x<3"])
def test_bad_input_is_a_parse_error(q):
    with pytest.raises(ParseError):
        solve(q)


def test_square_root_of_a_fraction():
    assert solve("sqrt(1/2)").answer == "sqrt(2)/2"


def test_linear_with_a_single_rational_coefficient():
    assert solve("(1+sqrt(2))*x=3-sqrt(2)").answer.startswith("x =")
