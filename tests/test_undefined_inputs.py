import pytest

from mathwalk import solve
from mathwalk.parser import ParseError


@pytest.mark.parametrize("q", ["1/0", "0/0", "5/0", "x/0=1", "x = 1/0", "ln(0)", "tan(pi/2)", "oo-oo"])
def test_undefined_values_are_refused_not_answered(q):
    with pytest.raises(ParseError, match="undefined"):
        solve(q)


@pytest.mark.parametrize("q", ["x ≠ 2", "x != 2", "2 ≠ 3"])
def test_not_equal_is_refused_with_a_clear_message(q):
    with pytest.raises(ParseError, match="not equal"):
        solve(q)


@pytest.mark.parametrize("q", ["lim x->0 1/x", "lim x->oo 1/x", "integrate 1/x from 1 to 2"])
def test_limits_and_integrals_that_mention_poles_still_work(q):
    solve(q)
