import time

import pytest

from mathwalk import solve
from mathwalk.walks import factor_pairs


def old_pairs(n):
    out = set()
    for d in range(1, abs(n) + 1):
        if n % d == 0:
            for p, q in ((d, n // d), (-d, -n // d)):
                out.add((min(p, q), max(p, q)))
    return sorted(out)


@pytest.mark.parametrize("n", [n for n in range(-60, 61) if n] + [360, -720, 997])
def test_factor_pairs_match_brute_force(n):
    assert factor_pairs(n) == old_pairs(n)


@pytest.mark.parametrize("q", ["x^2-100000000001x+100000000000=0", "sqrt(100000000000031)"])
def test_huge_numbers_do_not_hang(q):
    t = time.time()
    solve(q)
    assert time.time() - t < 5


def test_sqrt_takes_out_the_square_factor():
    assert solve("sqrt(72)").answer == "6*sqrt(2)"
