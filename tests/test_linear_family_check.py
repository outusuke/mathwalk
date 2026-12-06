import pytest
import sympy as sp

from mathwalk import solve
from mathwalk import verify as V

x, y, z = sp.symbols("x y z")


@pytest.mark.parametrize("q, ans", [
    ("x+y+z=6, x-y=0", "x = 3 - z/2, y = 3 - z/2"),
    ("x+y+z=3, x-y+z=1, y=1", "x = 2 - z, y = 1"),
    ("x+y=1, 2x+2y=2, 3x+3y=3", "x = 1 - y"),
    ("x+y+z=6, x+y+z=7", "No solution"),
])
def test_underdetermined_and_contradictory_linear_systems_are_proven(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "exact"


def test_a_family_that_is_too_small_is_not_accepted():
    eqs = [x + y + z - 6]
    assert not V.linear_system_complete(eqs, [x, y, z], [{x: 6 - y - z, y: 0}])[0]


def test_a_missing_solution_set_is_not_accepted():
    assert not V.linear_system_complete([x + y - 1], [x, y], [])[0]


def test_nonlinear_systems_are_left_to_the_other_check():
    assert not V.linear_system_complete([x * y - 1, x - y], [x, y], [{x: 1, y: 1}])[0]
