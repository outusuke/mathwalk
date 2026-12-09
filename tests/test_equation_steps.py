import re
import pytest
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor
from mathwalk import solve

X = sp.Symbol("x", real=True)
TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)

PROBLEMS = [
    "2x+3=11", "3(x-1)+2=5x-7", "x^2-5x+6=0", "x^2-2x-1=0", "x^2+4x+4=0", "x/2+1/3=5", "(x+1)/(x-2)=3",
    "sqrt(x+6)=x", "|x-2|=5", "x^3-4x=0", "2^x=8", "e^x=5", "log(x)+log(x-3)=1", "x^4-5x^2+4=0",
    "x/(x-1)+1/x=2", "sqrt(2x+1)=x-1", "2x^2+3x-2=0",
]


def _side(text):
    text = text.replace("−", "-").replace("·", "*").replace("^", "**")
    return parse_expr(text, local_dict={"x": X, "e": sp.E, "ln": sp.log}, transformations=TRANSFORMS)


def _equations(text):
    """The list of alternatives in 'A = B  or  C = D', or None when the line is not a plain equation."""
    if any(mark in text for mark in (":", "✓", "×", "≠", " and ", "∈", "≈", "<", ">", "±", "√")):
        return None
    out = []
    for part in re.split(r"\s+or\s+", text.strip()):
        if part.count("=") != 1:
            return None
        left, right = part.split("=")
        out.append(_side(left) - _side(right))
    return out


def _runs(sol):
    yield "main", sol.steps
    for m in sol.methods:
        yield m["title"], m["steps"]


@pytest.mark.parametrize("problem", PROBLEMS)
def test_no_step_throws_away_a_solution(problem):
    checked = 0
    for title, steps in _runs(solve(problem)):
        for st in steps:
            try:
                before, after = _equations(st.before), _equations(st.after)
                if before is None or after is None or len(before) != 1:
                    continue
                roots = sp.solveset(before[0], X, domain=sp.S.Reals)
                if not roots.is_FiniteSet:
                    continue
                for r in roots:
                    got = [abs(complex(sp.N(alt.subs(X, r)))) < 1e-8 for alt in after]
                    assert any(got), f"{problem} [{title}] {st.rule}: x = {r} solves '{st.before}' but not '{st.after}'"
                checked += 1
            except (sp.SympifyError, TypeError, SyntaxError, ValueError, NotImplementedError):
                continue
    assert checked
