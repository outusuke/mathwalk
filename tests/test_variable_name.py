"""Solving for t (or any letter) gives the same answer and step maths as solving for x, with the letter swapped.
The wording in explain and substeps still says "x" in places; only the maths is compared."""
import re
import warnings

import pytest

from mathwalk import solve

warnings.filterwarnings("ignore")
QS = ["2x+3=11", "3(x-1)+2=5x-7", "x/2+x/3=5", "2x+3<=11", "-3x>6", "x^2-5x+6=0", "x^2+3x+1=0", "x^2+x+1=0",
      "x^2-5x+6>0", "1/x+1/2=1", "(x+1)/(x-2)=3/(x-2)", "sqrt(x+2)=x", "2^x=8", "ln(x)=2", "ln(x+1)-ln(x)=1",
      "sin(x)=1/2", "tan(x)=1", "sin(x)=cos(x)", "ln(x)<=1", "sqrt(x)<2", "|x-1|=3", "x^3-x=0", "x^2=9"]


def swap(text, name):
    return re.sub(r"(?<![A-Za-z])x(?![A-Za-z])", name, text)


def fields(s):
    out = [s.answer, s.answer_latex]
    for st in s.steps:
        out += [st.before, st.after, st.before_latex, st.after_latex]
    return out


@pytest.mark.parametrize("q", QS)
def test_another_letter_changes_nothing_but_the_letter(q):
    base = solve(q)
    other = solve(swap(q, "t"))
    assert other.check == base.check and len(other.steps) == len(base.steps)
    for a, b in zip(fields(base), fields(other)):
        assert swap(str(a), "t") == str(b), (q, a, b)
