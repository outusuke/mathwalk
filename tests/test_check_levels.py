"""Every step and solution says how it was checked: exact, sampled or none."""
import json
import math
import re

import pytest
import sympy as sp

import mathwalk.engine as eng
import mathwalk.inequality as ineq
from mathwalk import solve
from mathwalk import verify as V
from mathwalk.models import Solution, Step, make_step, weakest

x = sp.Symbol("x")
RESIDUAL = 1e-9


def test_a_caller_can_only_ask_for_sampled_or_none():
    assert make_step("r", "e", x, x).check == "none"
    assert make_step("r", "e", x, x, check="sampled").check == "sampled"
    assert make_step("r", "e", x, x, True).check == "exact"
    for bad in ("exact", "proven", ""):
        with pytest.raises(ValueError):
            make_step("r", "e", x, x, check=bad)


def test_verified_always_follows_check():
    st = make_step("r", "e", x, x, True)
    assert st.verified and st.check == "exact"
    st.fail()
    assert not st.verified and st.check == "none"
    sm = make_step("r", "e", x, x, check="sampled")
    assert not sm.verified


def test_weakest_order():
    assert weakest("exact", "sampled") == "sampled"
    assert weakest("sampled", "none", "exact") == "none"
    assert weakest("exact") == "exact"


@pytest.mark.parametrize("steps, own_check, own_verified, want", [
    (["exact", "exact"], "exact", True, "exact"),
    (["exact", "sampled"], "exact", True, "sampled"),
    (["sampled", "none"], "exact", True, "none"),
    (["exact", "exact"], "sampled", True, "sampled"),       # the solver's own answer-level check is sampled
    (["exact", "exact"], "exact", False, "none"),           # the solver's own cross-check failed
    (["exact", "sampled"], "exact", False, "sampled"),      # a failed flag can only lower exact, not hide a weaker level
])
def test_solution_check_is_the_weakest(monkeypatch, steps, own_check, own_verified, want):
    def fake(problem, var=None):
        s = Solution(problem=problem, type="t", check=own_check, verified=own_verified)
        s.steps = [make_step("r", "e", x, x, lv == "exact", check="sampled" if lv == "sampled" else "none")
                   for lv in steps]
        return s
    monkeypatch.setattr(eng, "_solve", fake)
    s = eng.solve("whatever")
    assert s.check == want and s.verified == (want == "exact")


def test_json_has_check_on_solution_and_steps():
    for q, level in (("2x+3=11", "exact"), ("x^5-x-1=0", "sampled")):
        d = json.loads(solve(q).to_json())
        assert d["check"] == level and d["verified"] == (level == "exact")
        for st in d["steps"]:
            assert st["verified"] == (st["check"] == "exact")


def test_satisfies_does_not_accept_a_near_miss():
    eq = sp.Eq(x, 0, evaluate=False)
    assert V.satisfies(eq, x, 0)
    assert not V.satisfies(eq, x, sp.Rational(1, 10 ** 11))      # was True: passed on a 1e-9 tolerance


def test_period_family_is_proved_without_substituting_n():
    th = sp.Symbol("th")
    tan_eq = sp.Eq(sp.tan(th), -sp.sqrt(3), evaluate=False)
    assert V.periodic_members_ok(tan_eq, th, sp.tan, sp.pi, [-sp.pi / 3])
    assert not V.periodic_members_ok(tan_eq, th, sp.tan, sp.pi, [sp.pi / 3])        # not a solution
    assert not V.periodic_members_ok(tan_eq, th, sp.tan, sp.pi / 2, [-sp.pi / 3])   # wrong period


# ---- SymPy fallbacks: right answers, sampled only ----------------------------------
@pytest.mark.parametrize("q", ["x^5-x-1=0", "2^x=3^(x-1)"])
def test_generic_equation_is_sampled(q, monkeypatch):
    s = solve(q)
    assert s.check == "sampled" and not s.verified and s.steps[0].check == "sampled"
    lhs, rhs = q.split("=")
    expr = sp.sympify(lhs.replace("^", "**")) - sp.sympify(rhs.replace("^", "**"))
    roots = sp.FiniteSet(sp.sympify(s.answer.split("=", 1)[1]))
    assert len(roots) == 1 and abs(sp.N(expr.subs(x, list(roots)[0]), 30)) < RESIDUAL
    monkeypatch.setattr(V, "eq_agrees", lambda *a: False)
    assert solve(q).check == "none"


@pytest.mark.parametrize("q, value, point", [("lim x->0 x*ln(x)", "0", sp.Rational(1, 10 ** 12)),
                                              ("lim x->oo x^(1/x)", "1", sp.Integer(10) ** 8)])
def test_limit_fallback_is_sampled(q, value, point, monkeypatch):
    s = solve(q)
    assert s.answer == value and s.check == "sampled" and not s.verified
    f = sp.sympify(q.split(" ", 2)[2].replace("^", "**"))
    assert abs(sp.N(f.subs(x, point), 30) - sp.sympify(value)) < 1e-6
    monkeypatch.setattr(V, "limit_agrees", lambda *a: False)
    assert solve(q).check == "none"


def test_inequality_fallback_is_sampled(monkeypatch):
    monkeypatch.setattr(ineq, "_solve_sign_table", lambda *a, **k: None)     # force the SymPy fallback
    s = solve("x^3-x>0")
    assert s.type == "inequality_generic" and s.check == "sampled" and not s.verified
    for k in range(-400, 401):
        t = sp.Rational(k, 100)
        if t in (-1, 0, 1):
            continue
        assert eval(s.answer.replace("   or   ", " or "), {"x": t}) == (t ** 3 - t > 0), t
    monkeypatch.setattr(V, "ineq_agrees", lambda *a: False)
    assert solve("x^3-x>0").check == "none"


# ---- trig equations: proved with the unit circle ----
def _family(sol):
    n = sp.Symbol("n", integer=True)
    pieces = re.sub(r"\s*\(n = any integer\)", "", sol.answer).split("   or   ")
    return [sp.lambdify(n, sp.sympify(p.split("=", 1)[1]), "math") for p in pieces]


@pytest.mark.parametrize("q, f", [
    ("sin(x)=1/2", lambda t: math.sin(t) - 0.5),
    ("cos(3x-1)=0", lambda t: math.cos(3 * t - 1)),
    ("tan(x)^2=3", lambda t: math.tan(t) ** 2 - 3),
    ("2sin(x)^2-sin(x)-1=0", lambda t: 2 * math.sin(t) ** 2 - math.sin(t) - 1),
    ("tan(x)=5", lambda t: math.tan(t) - 5),
    ("cos(x)=2/7", lambda t: math.cos(t) - 2 / 7),
    ("sin(2x+1)=-1/3", lambda t: math.sin(2 * t + 1) + 1 / 3),
    ("2cos(x)^2+cos(x)-1=0", lambda t: 2 * math.cos(t) ** 2 + math.cos(t) - 1),
])
def test_trig_answer_matches_the_problem_everywhere_we_look(q, f):
    s = solve(q)
    assert s.check == "exact" and s.verified and all(st.verified for st in s.steps)
    matches_everywhere(s, q, f)


def matches_everywhere(s, q, f):
    fam = [g(k) for g in _family(s) for k in range(-12, 13)]
    assert all(abs(f(t)) < 1e-9 for t in fam)                                 # sound
    for i in range(-80000, 80000):                                             # nothing missed on [-8, 8]
        t = i / 10000
        near = abs(math.cos(t)) > 1e-3 or "tan" not in q
        if near and abs(f(t)) < 1e-6:
            assert min(abs(t - r) for r in fam) < 2e-3, (q, t)


@pytest.mark.parametrize("fn, c, members, want", [
    (sp.sin, sp.Rational(1, 2), [sp.pi / 6, 5 * sp.pi / 6], True),
    (sp.sin, sp.Rational(1, 2), [sp.pi / 6], False),                              # misses a root
    (sp.sin, sp.Rational(1, 2), [sp.pi / 6, 5 * sp.pi / 6, sp.pi / 2], False),    # extra angle
    (sp.sin, sp.Rational(1, 2), [sp.pi / 6, -sp.pi / 6], False),                  # wrong second angle
    (sp.sin, 1, [sp.pi / 2], True),
    (sp.cos, sp.Rational(1, 2), [sp.pi / 3, -sp.pi / 3], True),
    (sp.cos, sp.Rational(1, 2), [sp.pi / 3, 2 * sp.pi / 3], False),
    (sp.tan, 1, [sp.pi / 4], True),
    (sp.tan, 1, [sp.pi / 4, sp.pi / 2], False),                                   # a pole is not a root
    (sp.tan, 1, [sp.pi / 4 + sp.pi], True),                                       # same class mod pi
    (sp.sin, sp.Rational(1, 3), [sp.asin(sp.Rational(1, 3)), sp.pi - sp.asin(sp.Rational(1, 3))], True),
])
def test_trig_eq_proof(fn, c, members, want):
    assert V.trig_eq_proof(fn, c, members) is want


def test_unproved_trig_answer_is_sampled_not_exact(monkeypatch):
    monkeypatch.setattr(V, "trig_eq_proof", lambda *a: False)
    s = solve("tan(x)=5")
    assert s.check == "sampled" and not s.verified


def test_trig_answer_that_fails_its_range_test_is_none(monkeypatch):
    monkeypatch.setattr(sp, "solveset", lambda *a, **k: sp.FiniteSet(1))     # SymPy's reference disagrees
    assert solve("sin(x)=1/2").check == "none"


# ---- an answer with no steps still gets a check ----------------------------------
def test_answer_with_no_steps_is_checked(monkeypatch):
    s = solve("x+x")
    assert s.steps == [] and s.answer == "2*x" and s.check == "exact"
    monkeypatch.setattr(eng, "same_expr_real", lambda a, b: False)
    s = solve("x+x")
    assert not s.verified and s.check == "none"


# ---- how it is shown -------------------------------------------------------------
def test_pretty_text_for_each_level(monkeypatch):
    exact = solve("2x+3=11").pretty()
    assert "sampled" not in exact and "NOT CHECKED" not in exact and "Not proven" not in exact
    sampled = solve("x^5-x-1=0").pretty()
    assert "(sampled, not proven)" in sampled
    assert sampled.rstrip().endswith("Not proven. The answer agrees at test points only.")
    monkeypatch.setattr(V, "eq_agrees", lambda *a: False)
    none = solve("x^5-x-1=0").pretty()
    assert "(NOT CHECKED)" in none and "at least one step was not checked" in none
