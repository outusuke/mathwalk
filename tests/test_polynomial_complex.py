import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, n_roots", [
    ("x^4+1=0", 4),
    ("x^4=-16", 4),
    ("x^5+x=0", 5),
    ("x^3-1=0", 3),
])
def test_polynomials_list_every_complex_root(q, n_roots):
    s = solve(q)
    assert len(s.answer.split("   or   ")) == n_roots
    assert s.check == "exact"


def test_irreducible_quartic_is_not_reported_as_no_solution():
    assert solve("x^4+1=0").answer != "No solution"


def test_roots_without_a_short_closed_form_say_complex_roots_exist():
    s = solve("x^5-x+1=0")
    assert s.check == "sampled"
    assert any("complex" in a for a in s.alt_forms)


def test_fully_real_polynomial_gets_no_complex_note():
    assert not solve("x^3-2x+1=0").alt_forms


def test_root_order_does_not_depend_on_the_hash_seed():
    import os
    import subprocess
    import sys
    code = "from mathwalk import solve; print(solve('x^4+1=0').answer)"
    outs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": str(seed)}).stdout for seed in (1, 2, 3, 4)}
    assert len(outs) == 1
