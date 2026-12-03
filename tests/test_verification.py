"""Steps need a real check, and the checks must be able to fail."""
import ast
import pathlib

import pytest
import sympy as sp

from mathwalk import solve, advanced
from mathwalk import verify as V

x, y = sp.symbols("x y")
R = sp.S.Reals


def E(l, r):
    return sp.Eq(l, r, evaluate=False)


def test_equiv_and_implies():
    assert V.equiv(E(2 * x + 3, 11), E(2 * x, 8), x)
    assert not V.equiv(E(2 * x + 3, 11), E(2 * x, 9), x)
    # squaring keeps every solution but can add fake ones
    assert V.implies(E(sp.sqrt(x + 2), x), E(x + 2, x ** 2), x, R)
    assert not V.implies(E(x + 2, x ** 2), E(sp.sqrt(x + 2), x), x, R)
    assert not V.implies(E(sp.sqrt(x + 2), x), E(x + 3, x ** 2), x, R)


def test_roots_and_empty():
    assert V.roots_are(E(x ** 2, 4), [2, -2], x)
    assert not V.roots_are(E(x ** 2, 4), [2], x)
    assert V.has_no_solution(E(2 ** x, -3), x)
    assert not V.has_no_solution(E(2 ** x, 3), x)


def test_linear_systems():
    S = [x, y]
    assert V.lin_equiv([E(x + y, 3), E(x - y, 1)], [E(2 * x + 2 * y, 6), E(-x + y, -1)], S)
    assert not V.lin_equiv([E(x + y, 3), E(x - y, 1)], [E(x + y, 3), E(x - y, 2)], S)
    assert V.lin_equiv([E(x + y, 3), E(x + y, 4)], [E(x + y, 1), E(x + y, 2)], S)      # both inconsistent
    assert not V.lin_equiv([E(x + y, 3), E(x + y, 4)], [E(x + y, 3), E(x - y, 2)], S)
    assert V.lin_implies([E(x + y, 3), E(x - y, 1)], [E(2 * x, 4)], S)
    assert not V.lin_implies([E(x + y, 3), E(x - y, 1)], [E(2 * x, 5)], S)


def test_undecidable_means_false_not_true():
    assert V.lin_equiv([E(x * y, 1)], [E(x * y, 1)], [x, y]) is False


def test_sampled_checks_catch_incomplete_answers():
    # SymPy returns only (0, pi) for sin(x) > 0, which is incomplete
    assert not V.ineq_agrees(sp.Gt, sp.sin(x), sp.Integer(0), x, sp.Interval.open(0, sp.pi))
    assert V.ineq_agrees(sp.Gt, sp.Integer(2) * x, sp.Integer(4), x, sp.Interval.open(2, sp.oo))
    assert not V.ineq_agrees(sp.Gt, sp.Integer(2) * x, sp.Integer(4), x, sp.Interval.open(3, sp.oo))


def test_wrong_root_is_flagged(monkeypatch):
    monkeypatch.setattr(advanced, "_inner", lambda eq, v: ([sp.Integer(5)], []))
    s = solve("1/x+1/2=1")
    assert not s.verified
    assert "solve_polynomial" in [st.rule for st in s.steps if not st.verified]


def test_solution_is_unverified_if_any_step_is(monkeypatch):
    import mathwalk.engine as eng
    from mathwalk.models import Solution, make_step

    def fake(problem, var=None):
        s = Solution(problem=problem, type="t")
        s.steps = [make_step("a", "ok", x, x, True), make_step("b", "unchecked", x, x)]   # default = unverified
        return s
    monkeypatch.setattr(eng, "_solve", fake)
    assert not eng.solve("whatever").verified


PROBLEMS = [
    "2x+3=11", "3(x-1)+2=5x-7", "x^2-5x+6=0", "x^2+3x+1=0", "x^2+x+1=0",
    "1/x+1/2=1", "(x+1)/(x-2)=3/(x-2)", "2/(x+1)=1/(x-3)",
    "sqrt(x+2)=x", "sqrt(2x+1)=x-1", "2^x=8", "3^x=7", "2^x=-3",
    "|2x-1|=5", "|x|+3=2", "x^3-6x^2+11x-6=0", "x^4-5x^2+4=0",
    "sin(x)=2", "sin(x)^2+sin(x)+1=0",
    "ln(x)=2", "ln(x)+ln(x-1)=ln(2)", "ln(x+1)-ln(x)=1", "ln(x^2)=4",
    "x+y=5, x-y=1", "2x+3y=12, x-y=1", "x+2y=4, 2x+4y=8", "x+y=1, x+y=2", "3x+2y=7, 5x-2y=1",
    "2x+3<11", "-2x+4>=10", "x+1>x", "x^2-4>0", "(x-1)/(x+2)<=0", "(x^2-4)/(x-2)>=0", "x/(x^2-4)<=0",
    "d/dx x^2*sin(x)", "integrate x^2 from 0 to 1", "lim x->2 (x^2-4)/(x-2)", "(x^2-4)/(x-2)",
    "288/11", "1/2+1/3", "12.5/2.5",
    "sin(x)>0", "cos(2x-1)<=1/2", "tan(x)>1",
    "lim x->0 1/x^2", "lim x->0 1/x", "lim x->oo (3x^2+1)/(x^2-5)", "lim x->0 sin(x)/x",
    "integrate x/(x^2+1)", "integrate x^2 sin(x)", "integrate 2x*cos(x^2)", "integrate sin(x) from 0 to pi",
]


@pytest.mark.parametrize("problem", PROBLEMS)
def test_every_step_is_verified(problem):
    s = solve(problem)
    assert s.verified, problem
    assert all(st.verified for st in s.steps), (problem, [st.rule for st in s.steps if not st.verified])


# every step is exact, but the answer's n is only tested over a range, so the solution is sampled
SAMPLED_PROBLEMS = ["sin(x)=1/2", "cos(3x-1)=0", "2sin(x)^2-sin(x)-1=0", "tan(x)^2=3"]


@pytest.mark.parametrize("problem", SAMPLED_PROBLEMS)
def test_trig_equations_are_sampled_not_exact(problem):
    s = solve(problem)
    assert s.check == "sampled" and not s.verified, problem
    assert all(st.verified for st in s.steps), problem


def test_cancelled_factor_keeps_its_restriction():
    s = solve("(x^2-4)/(x-2)>=0")
    crit = next(st for st in s.steps if st.rule == "critical_points")
    assert "x - 2" in crit.before          # the factor is still visible, so x = 2 is explained
    assert crit.verified


def test_equal_infinite_sides_agree():
    s = solve("lim x->0 1/x^2")
    assert s.answer == "oo"                                   # was "does not exist"
    side = next(st for st in s.steps if st.rule == "compare_sides")
    assert "agree" in side.after and "disagree" not in side.after
    assert solve("lim x->0 1/x").answer == "does not exist"   # opposite infinities still disagree


def test_u_substitution_shows_the_integrand_it_substitutes_into():
    s = solve("integrate x/(x^2+1)")
    usub = next(st for st in s.steps if st.rule == "u_substitution")
    assert usub.before.startswith("∫ 2*x/(x^2 + 1)")          # was ∫ x/(x^2+1) dx -> ∫ 1/u du, off by 1/2
    assert all(st.verified for st in s.steps)


SAMPLED_HELPERS = {"ineq_agrees", "eq_agrees", "limit_agrees"}


def test_no_step_is_hardcoded_verified():
    src = pathlib.Path(__file__).parents[1] / "mathwalk"
    skip = {"models.py"}                    # defines make_step and Step
    strict = {"make_step", "_step", "Step"}       # must pass a check
    helpers = {"push", "add"}                     # default is False; only a literal True is wrong
    names = strict | helpers
    offenders = []
    for f in sorted(src.glob("*.py")):
        if f.name in skip:
            continue
        for node in ast.walk(ast.parse(f.read_text())):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)
            if fn not in names:
                continue
            arg = None
            for k in node.keywords:
                if k.arg in ("verified", "ok"):
                    arg = k.value
                if k.arg == "check":
                    # the level must come from V.sampled(...), never a literal string
                    forwarded = isinstance(k.value, ast.Name) and k.value.id == "check"    # a helper passing its own parameter on
                    if not (forwarded or (isinstance(k.value, ast.Call) and getattr(k.value.func, "attr", None) == "sampled")):
                        offenders.append(f"{f.name}:{node.lineno} check= is not V.sampled(...)")
                    arg = k.value
            if arg is None:
                idx = {"Step": 6, "push": 5, "add": 6}.get(fn, 4)
                if len(node.args) > idx:
                    arg = node.args[idx]
            if arg is not None and any(isinstance(n, ast.Attribute) and n.attr in SAMPLED_HELPERS
                                       for n in ast.walk(arg)) and not (
                    isinstance(arg, ast.Call) and getattr(arg.func, "attr", None) == "sampled"):
                offenders.append(f"{f.name}:{node.lineno} sampled check passed as verified")
            literal_true = isinstance(arg, ast.Constant) and arg.value is True
            if literal_true or (arg is None and fn in strict):
                offenders.append(f"{f.name}:{node.lineno}")
    assert not offenders, "steps with no real check: " + ", ".join(offenders)
