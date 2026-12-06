import pytest
import sympy as sp

from mathwalk import solve
from mathwalk.parser import parse


@pytest.mark.parametrize("q, ans", [
    ("ln(x)=1", "x = e"),
    ("e+1", "1 + e"),
    ("ln(x)<=1", "x > 0 and x <= e"),
    ("x^2=e^2", "x = -e   or   x = e"),
])
def test_eulers_number_is_written_as_e_not_E(q, ans):
    assert solve(q).answer == ans


def test_the_printed_text_reads_back_as_the_same_number():
    assert parse(solve("e+1").answer) == 1 + sp.E


def test_latex_still_uses_e():
    assert "E" not in solve("ln(x)=1").answer_latex
