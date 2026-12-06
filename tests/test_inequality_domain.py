"""Inequalities with ln, sqrt or other functions that aren't defined everywhere: the answer must respect the domain."""
import operator

import pytest
import sympy as sp

import mathwalk.inequality as ineq
from mathwalk import solve
from mathwalk.inequality import parse_inequality

x = sp.Symbol("x")
OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
PROBLEMS = ["ln(x)<=1", "ln(x)>0", "sqrt(x)<2", "sqrt(x+1)>x", "sqrt(x)>=-1", "sqrt(x-2)<=3",
            "ln(x-1)*(x-3)<0", "ln(x)/(x-2)>0", "1/sqrt(x)<1"]


def holds(l, op, r, t):
    lv, rv = (sp.simplify(e.subs(x, t)) for e in (l, r))
    if lv.is_real is not True or rv.is_real is not True:      # undefined or not real at t: not a solution
        return False
    return bool(OPS[op](lv, rv))


@pytest.mark.parametrize("q", PROBLEMS)
def test_answer_matches_the_original_inequality(q):
    s = solve(q)
    assert s.check == "exact" and s.verified and all(st.verified for st in s.steps), s.pretty()
    l, op, r = parse_inequality(q)
    text = s.answer.replace("   or   ", " or ")
    env = {"e": sp.E, "sqrt": sp.sqrt, "pi": sp.pi}
    for k in range(-48, 97):                                       # -6 to 12 in steps of 1/8, exact rationals
        t = sp.Rational(k, 8)
        assert bool(eval(text, env, {"x": t})) == holds(l, op, r, t), (q, t, s.answer)


def test_ln_answer_text():
    assert solve("ln(x)<=1").answer == "x > 0 and x <= e"
    assert solve("sqrt(x)<2").answer == "x >= 0 and x < 4"


def test_the_domain_is_a_step_and_is_checked(monkeypatch):
    s = solve("ln(x)<=1")
    assert [st.rule for st in s.steps if st.rule == "domain"] and s.steps[1].after == "x > 0"
    monkeypatch.setattr(ineq, "_domain_ok", lambda *a: False)
    s = solve("ln(x)<=1")
    assert not s.verified and s.check == "none"


def test_a_domain_that_disagrees_with_the_function_is_not_verified():
    f = sp.log(x) - 1
    assert ineq._domain_ok(f, sp.Interval.open(0, sp.oo), {sp.Integer(0)}, x)
    assert not ineq._domain_ok(f, sp.Interval(0, sp.oo), {sp.Integer(0)}, x)      # ln(0) is not defined
    assert not ineq._domain_ok(f, sp.Interval.open(-1, sp.oo), {sp.Integer(-1)}, x)   # ln(-1/2) is not real
