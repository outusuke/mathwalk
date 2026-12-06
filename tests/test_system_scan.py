import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem
from mathwalk import verify as V
import sympy as sp

x, y = sp.symbols("x y")


@pytest.mark.parametrize("q, ans", [
    ("y=2^x, y=8", "x = 3, y = 8"),
    ("x/y=2, x+y=9", "x = 6, y = 3"),
])
def test_systems_beyond_the_exact_check_are_searched_numerically(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert s.check == "sampled"
    assert "searches found nothing new" in s.steps[-1].after


def test_a_missed_real_solution_is_refused_instead_of_shown_incomplete(monkeypatch):
    # solve() sometimes returns one Lambert-W root of y=x^2, y=2^x and drops x = 2 and x = 4
    real = sp.solve
    monkeypatch.setattr(sp, "solve", lambda *a, **k: [{x: 2, y: 4}] if k.get("dict") else real(*a, **k))
    with pytest.raises(UnsupportedProblem):
        solve("y=x^2, y=2^x")


def test_polynomial_systems_keep_the_exact_proof():
    assert solve("x*y=6, x+y=5").check == "exact"


def test_scan_reports_a_missed_root_and_accepts_a_complete_list():
    eqs = [y - sp.Integer(2) ** x, y - 8]
    assert V.system_scan(eqs, [x, y], [{x: 3, y: 8}]) > 0
    assert V.system_scan([x * y - 6, x + y - 5], [x, y], [{x: 2, y: 3}]) is False


def test_scan_declines_other_than_two_unknowns():
    z = sp.Symbol("z")
    assert V.system_scan([x + y + z - 1], [x, y, z], [{x: 1, y: 0, z: 0}]) is None


@pytest.mark.parametrize("seed", ["1", "2", "5"])
def test_the_refusal_does_not_depend_on_the_hash_seed(seed):
    import os
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "mathwalk", "y=x^2, y=2^x"], capture_output=True, text=True, timeout=120,
                       env={**os.environ, "PYTHONHASHSEED": seed})
    assert r.returncode == 2 and "beyond what the solver can do" in r.stderr
