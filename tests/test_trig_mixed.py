"""a*sin + b*cos = c is written as one sine, then solved and proved like any single-function trig equation."""
import math

import pytest

from mathwalk import solve
from mathwalk import verify as V
from test_check_levels import matches_everywhere

S2 = math.sqrt(2)
CASES = [
    ("sin(x)=cos(x)", lambda t: math.sin(t) - math.cos(t)),
    ("sin(x)+cos(x)=1", lambda t: math.sin(t) + math.cos(t) - 1),
    ("sqrt(3)sin(x)+cos(x)=2", lambda t: math.sqrt(3) * math.sin(t) + math.cos(t) - 2),
    ("sin(2x)=cos(2x)", lambda t: math.sin(2 * t) - math.cos(2 * t)),
    ("3sin(x)+4cos(x)=5", lambda t: 3 * math.sin(t) + 4 * math.cos(t) - 5),
    ("2sin(x)-cos(x)=1", lambda t: 2 * math.sin(t) - math.cos(t) - 1),
    ("sin(x)-cos(x)=1/2", lambda t: math.sin(t) - math.cos(t) - 0.5),
]


@pytest.mark.parametrize("q, f", CASES)
def test_mixed_sin_cos_is_exact_and_matches_the_problem(q, f):
    s = solve(q)
    assert s.type == "trig_equation" and s.detailed and "ImageSet" not in s.answer
    assert s.steps[0].rule == "combine_sin_cos"
    assert s.check == "exact" and s.verified and all(st.verified for st in s.steps), s.pretty()
    matches_everywhere(s, q, f)


def test_sin_equals_cos_answer():
    s = solve("sin(x)=cos(x)")
    assert s.answer == "x = 2*pi*n + pi/4   or   x = 2*pi*n - 3*pi/4   (n = any integer)"


def test_amplitude_too_small_has_no_solution():
    s = solve("sin(x)+cos(x)=2")
    assert s.answer == "No solution" and s.check == "exact"


def test_unproved_mixed_answer_is_sampled_not_exact(monkeypatch):
    monkeypatch.setattr(V, "trig_eq_proof", lambda *a: False)
    s = solve("sin(x)=cos(x)")
    assert s.check == "sampled" and not s.verified


def test_a_wrong_combination_step_is_not_verified(monkeypatch):
    import sympy as sp
    monkeypatch.setattr(sp, "expand_trig", lambda e: e + 1)     # the identity check can no longer hold
    s = solve("sin(x)=cos(x)")
    assert not s.steps[0].verified and s.check == "none"
