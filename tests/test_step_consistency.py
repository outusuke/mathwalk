import re
import pytest
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor
from mathwalk import solve

X = sp.Symbol("x", real=True)
TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
POINTS = (0.7, 1.3, 2.1)
SKIP_RULES = {"u_substitution", "back_substitute", "combine"}

PROBLEMS = [
    "d/dx x^2*sin(x)", "d/dx (x^2+1)/(x-3)", "d/dx sin(x)/x", "d/dx exp(3x)*cos(x)", "d/dx ln(x^2+1)",
    "integrate x^2*sin(x)", "integrate x*exp(x)", "integrate x*cos(x)", "integrate ln(x)", "integrate x^2*exp(x)",
    "integrate x*ln(x)", "integrate atan(x)", "integrate exp(x)*sin(x)", "integrate x^3*exp(x)",
    "integrate 3x^2+2x", "integrate cos(3x)", "integrate 1/(x^2+1)", "integrate x/(x^2+1)", "integrate sin(x)^2",
    "integrate x*exp(x^2)", "integrate 2x*(x^2+1)^3", "integrate (x+1)/(x^2+2x+5)", "integrate 1/(x^2-1)",
]


def _read(text):
    text = text.replace("✓", "").strip().replace("−", "-").replace("·", "*").replace("^", "**")
    while "d/dx[" in text:
        start = text.index("d/dx[")
        depth, i = 1, start + 5
        while depth:
            depth += {"[": 1, "]": -1}.get(text[i], 0)
            i += 1
        text = text[:start] + "Derivative(" + text[start + 5:i - 1] + ", x)" + text[i:]
    text = re.sub(r"∫ (.+?) d([a-z])(?=$|[ )+*/-])", lambda m: f"Integral({m.group(1)}, {m.group(2)})", text)
    return parse_expr(text, local_dict={"x": X, "e": sp.E, "ln": sp.log, "Derivative": sp.Derivative, "Integral": sp.Integral},
                      transformations=TRANSFORMS, evaluate=True)


def _function_of_x(e, differentiate):
    return sp.diff(e, X).doit() if differentiate else e.doit()


def _same(a, b):
    for p in POINTS:
        va, vb = complex(sp.N(a.subs(X, p))), complex(sp.N(b.subs(X, p)))
        if abs(va - vb) > 1e-8 * (1 + abs(vb)):
            return False
    return True


def _runs(sol):
    yield "main", sol.steps
    for m in sol.methods:
        yield m["title"], m["steps"]


@pytest.mark.parametrize("problem", PROBLEMS)
def test_each_calculus_step_keeps_the_value(problem):
    checked = 0
    for title, steps in _runs(solve(problem)):
        for st in steps:
            if st.rule in SKIP_RULES or "du" in st.after or "du" in st.before:
                continue
            try:
                before, after = _read(st.before), _read(st.after)
                both = before.has(sp.Integral) or after.has(sp.Integral)
                a, b = _function_of_x(before, both), _function_of_x(after, both)
            except Exception:
                continue
            if (a.free_symbols | b.free_symbols) - {X}:
                continue
            checked += 1
            assert _same(a, b), f"{problem} [{title}] {st.rule}: {st.before}  =>  {st.after}"
    assert checked
