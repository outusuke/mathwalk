import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("3^x+3^(-x)=2", "x = 0"),
    ("2^(2x)-5*2^x+4=0", "x = 0   or   x = 2"),
    ("4^x-3*2^x+2=0", "x = 0   or   x = 1"),
    ("9^x-4*3^x-5=0", "x = log(5)/log(3)"),
    ("5^(x+1)+5^(-x)=6", "x = -1   or   x = 0"),
    ("4^x+2^x+1=0", "No solution"),
    ("4^x+2^(x+1)=8", "x = 1"),
])
def test_exponentials_that_are_quadratic_in_a_power_are_proven(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"


def test_the_substitution_is_shown():
    rules = [st.rule for st in solve("2^(2x)-5*2^x+4=0").steps]
    assert rules[0] == "substitute_power" and "solve_for_u" in rules and rules[-1] == "check"


def test_unrelated_bases_are_solved_numerically_not_by_substitution():
    s = solve("2^x+3^x=5")
    assert s.type == "equation_numeric" and s.answer == "x = 1"
