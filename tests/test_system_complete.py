"""A generic system's answer is exact only when it is proved that no solution is missing."""
import itertools
import warnings

import pytest
import sympy as sp

import mathwalk.systems as systems
from mathwalk import solve
from mathwalk import verify as V
from mathwalk.engine import UnsupportedProblem
from mathwalk.parser import parse_equation

warnings.filterwarnings("ignore")
x, y = sp.symbols("x y")
SYSTEMS = ["x*y=6, x+y=5", "x^2+y^2=25, x=3", "x^2+y^2=25, x*y=12", "x^2=y, y=x+2", "x^2-y=0, y^2-x=0",
           "x^2+y^2=1, x+y=3", "x^2+y^2=1, x^2+y^2=4", "x*y=1, x^2=4"]


@pytest.mark.parametrize("q", SYSTEMS)
def test_generic_system_is_exact_and_matches_the_original_equations(q):
    s = solve(q)
    assert s.type in ("system_generic", "nonlinear_system") and s.check == "exact" and s.verified, s.pretty()
    assert s.steps[-1].rule == "check_completeness" and s.steps[-1].verified
    eqs = [parse_equation(t) for t in q.split(",")]
    fs = [e.lhs - e.rhs for e in eqs]
    if s.answer == "No solution":
        assert V.system_complete(fs, [x, y], [])[0]
        return
    for part in s.answer.split("   or   "):
        val = {sp.Symbol(k.split("=")[0].strip()): sp.sympify(k.split("=")[1]) for k in part.split(", ")}
        assert all(abs(sp.N(f.subs(val), 50)) < 1e-40 for f in fs), (q, part)       # every answer is a solution


@pytest.mark.parametrize("q", ["x*y=6, x+y=5", "x^2-y=0, y^2-x=0", "x^2=y, y=x+2"])
def test_no_solution_is_missing_by_brute_force(q):
    s = solve(q)
    fs = [parse_equation(t).lhs - parse_equation(t).rhs for t in q.split(",")]
    found = [complex(sp.N(sp.sympify(p.split("=")[1]))) for part in s.answer.split("   or   ") for p in part.split(", ")]
    pts = {tuple(round(c.real, 6) + 1j * round(c.imag, 6) for c in (a, b)) for a, b in zip(found[::2], found[1::2])}
    # real grid search for roots of the system; each must be one of the answers
    for a, b in itertools.product([i / 4 for i in range(-48, 49)], repeat=2):
        if all(abs(float(f.subs({x: a, y: b}))) < 1e-9 for f in fs):
            assert (round(a, 6) + 0j, round(b, 6) + 0j) in pts, (q, a, b)


def test_system_complete_counts_multiplicity():
    f = [x ** 2 + y ** 2 - 25, x - 3]
    ok, n = V.system_complete(f, [x, y], [{x: 3, y: 4}, {x: 3, y: -4}])
    assert ok and n == 2
    assert V.system_complete(f, [x, y], [{x: 3, y: 4}])[0] is False                  # one solution missing
    assert V.system_complete([(x - 1) ** 2, y], [x, y], [{x: 1, y: 0}])[0] is False   # double root: 1 found, 2 counted


def test_equal_solutions_listed_twice_do_not_fake_completeness():
    f = [x ** 2 + y ** 2 - 25, x - 3]
    assert V.system_complete(f, [x, y], [{x: 3, y: 4}, {x: 3, y: 4}])[0] is False


def test_a_system_that_cannot_be_counted_is_not_exact():
    ok, _ = V.system_complete([sp.sin(x) - y, x + y - 1], [x, y], [{x: 0, y: 1}])
    assert ok is False
    f = [x ** 2 - 2, y - x]
    assert V.system_complete(f, [x, y], [{x: sp.sqrt(2), y: sp.sqrt(2)}])[0] is False   # -sqrt(2) missing


def test_unproved_completeness_lowers_the_solution(monkeypatch):
    monkeypatch.setattr(V, "system_complete", lambda *a: (False, None))
    monkeypatch.setattr(V, "system_scan", lambda *a: None)
    s = solve("x*y=6, x+y=5")
    assert not s.verified and s.check == "none" and s.steps[0].verified


def test_transcendental_system_is_refused_not_crashed():
    with pytest.raises(UnsupportedProblem):
        solve("sin(x)=y, x+y=1")
