"""Periodic trig inequalities: the answer repeats every period, and a wrong answer is never returned."""
import math
import re

import pytest
import sympy as sp

from mathwalk import solve, UnsupportedProblem, server
from mathwalk import trig_inequality as TI
from mathwalk import verify as V
from mathwalk.inequality import parse_inequality

n = sp.Symbol("n")
pi = sp.pi
half = sp.Rational(1, 2)
_IVL = re.compile(r"^(.+?) (<|<=) \w+ (<|<=) (.+?)   \(n = any integer\)$")
_PT = re.compile(r"^\w+ = (.+?)   \(n = any integer\)$")


def membership(answer):
    """A function xv -> bool for the answer text. Plain float arithmetic, no SymPy solver."""
    if answer in ("No solution", "All real numbers"):
        return lambda xv: answer == "All real numbers"
    ks = range(-45, 46)
    m = _IVL.match(answer)
    if m:
        lo, hi = (sp.lambdify(n, sp.sympify(e), "math") for e in (m[1], m[4]))
        ends = [(lo(k), hi(k)) for k in ks]
        return lambda xv: any((a < xv if m[2] == "<" else a <= xv) and (xv < b if m[3] == "<" else xv <= b)
                              for a, b in ends)
    f = sp.lambdify(n, sp.sympify(_PT.match(answer)[1]), "math")
    pts = [f(k) for k in ks]
    return lambda xv: any(abs(p - xv) < 1e-9 for p in pts)


def truth(problem):
    l, op, r = parse_inequality(problem)
    x = sorted((l - r).free_symbols, key=str)[0]
    f = sp.lambdify(x, l - r, "math")
    cmp = {"<": lambda v: v < 0, "<=": lambda v: v <= 0, ">": lambda v: v > 0, ">=": lambda v: v >= 0}[op]
    return lambda xv: None if abs(f(xv)) < 1e-6 or abs(f(xv)) > 1e6 else cmp(f(xv))


PROBLEMS = [
    "sin(x)>0", "sin(x)>=0", "sin(x)<0", "sin(x)<=0", "cos(x)>0", "cos(x)<0", "cos(x)>=1/2", "cos(x)<=-1/2",
    "tan(x)>0", "tan(x)<0", "tan(x)>=1", "tan(x)<=-1", "sin(x)>1/2", "sin(x)<1/2", "sin(x)>=sqrt(2)/2",
    "sin(x)<=-sqrt(3)/2", "sin(x)>1/3", "cos(x)<-2/5", "sin(2x)>1/2", "sin(x/2)<0", "cos(3x-1)>=0",
    "sin(-2x)>1/2", "tan(2x+1)<=1", "2sin(x)-1>0", "-2cos(x)>=1", "1/2<sin(x)", "sin(x)<1", "sin(x)>-1",
    "sin(x)<=1", "sin(x)>=-1", "sin(x)>2", "cos(x)<=-3", "cos(x)>-5", "cos(x)<1", "sin(x)>0.5",
]


@pytest.mark.parametrize("problem", PROBLEMS)
def test_answer_matches_brute_force_over_many_periods(problem):
    s = solve(problem)
    assert s.verified and all(st.verified for st in s.steps), problem
    t, inside = truth(problem), membership(s.answer)
    checked = 0
    for k in range(1200):
        xv = -31.0 + 0.0517 * k + 0.0233
        want = t(xv)
        if want is None:
            continue
        assert inside(xv) == want, (problem, xv, s.answer)
        checked += 1
    assert checked > 900


def test_sin_positive_repeats_every_turn():
    s = solve("sin(x)>0")
    inside = membership(s.answer)
    assert s.verified and "n" in s.answer          # SymPy's (0, pi) has no n
    assert inside(7.0) and not inside(4.0)         # sin(7) > 0 lies outside (0, pi)


def test_exact_forms():
    assert solve("sin(x)>0").answer == "2*pi*n < x < 2*pi*n + pi   (n = any integer)"
    assert solve("tan(x)<=1").answer == "pi*n + pi/2 < x <= pi*n + 5*pi/4   (n = any integer)"
    assert solve("cos(x)>=1").answer == "x = 2*pi*n   (n = any integer)"
    assert solve("sin(x)>2").answer == "No solution"
    assert solve("sin(x)<=1").answer == "All real numbers"


@pytest.mark.parametrize("problem", ["sin(x)^2>1/4", "sin(x)>cos(x)", "x+sin(x)>0", "abs(sin(x))>1/2",
                                     "cot(x)>0", "sin(x)*cos(x)>0", "sec(x)>2"])
def test_other_periodic_inequalities_are_refused(problem):
    with pytest.raises(UnsupportedProblem):
        solve(problem)


def test_other_symbols_must_be_numbers():
    with pytest.raises(UnsupportedProblem):
        solve("sin(x)>y", var="x")


def test_a_wrong_claim_is_refused_not_returned(monkeypatch):
    monkeypatch.setattr(TI, "_claim", lambda fn, c, op: (sp.S.Zero, pi, True, True))   # not where sin > 1/2
    with pytest.raises(UnsupportedProblem):
        solve("sin(x)>1/2")


def test_proof_accepts_the_right_claim_and_rejects_wrong_ones():
    S, T = sp.sin, sp.tan
    assert V.trig_ineq_proof(S, half, ">", (pi / 6, 5 * pi / 6, True, True))
    assert V.trig_ineq_proof(S, half, ">=", (pi / 6, 5 * pi / 6, False, False))
    assert V.trig_ineq_proof(S, half, "<", (5 * pi / 6, 13 * pi / 6, True, True))
    assert V.trig_ineq_proof(T, 0, ">", (0, pi / 2, True, True))
    assert V.trig_ineq_proof(S, 2, ">", "none") and V.trig_ineq_proof(S, 1, "<=", "all")
    assert V.trig_ineq_proof(S, 0, ">", (0, pi, True, True))                    # one period of sin(x) > 0
    assert not V.trig_ineq_proof(S, half, ">", (0, pi, True, True))             # (0, pi) is not where sin > 1/2
    assert not V.trig_ineq_proof(S, half, ">", (pi / 6, 5 * pi / 6, False, False))   # ends wrongly closed
    assert not V.trig_ineq_proof(S, half, ">=", (pi / 6, 5 * pi / 6, True, True))    # ends wrongly open
    assert not V.trig_ineq_proof(S, half, ">", (5 * pi / 6, 13 * pi / 6, True, True))  # wrong arc
    assert not V.trig_ineq_proof(S, half, ">", (pi / 6, pi, True, True))        # end is not a root
    assert not V.trig_ineq_proof(S, half, "<", "all") and not V.trig_ineq_proof(S, half, "<", "none")
    assert not V.trig_ineq_proof(S, 2, ">", "all") and not V.trig_ineq_proof(S, 1, ">=", "none")
    assert not V.trig_ineq_proof(T, 0, ">", (0, pi / 2, True, False))           # tan is undefined at pi/2
    assert not V.trig_ineq_proof(T, 0, ">", (0, pi, True, True))                # spans a pole
    assert not V.trig_ineq_proof(S, sp.Symbol("y"), ">", "none")                # not a number


def test_isolate_check_catches_a_missing_flip():
    x = sp.Symbol("x")
    assert V.trig_isolate_ok(-2 * sp.sin(x), ">", 1, sp.sin(x), "<", -half)
    assert not V.trig_isolate_ok(-2 * sp.sin(x), ">", 1, sp.sin(x), ">", -half)


def test_server_answers_and_refuses():
    code, data = server.solve_isolated("sin(x)>0", None)
    assert code == 200 and data["verified"]
    assert server.solve_isolated("sin(x)^2>1/4", None)[0] == 400
