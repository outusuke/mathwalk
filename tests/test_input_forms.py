"""Pasted maths symbols are read, and what the solver can't mean is refused instead of answered."""
import warnings

import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem
from mathwalk.parser import ParseError, normalize

warnings.filterwarnings("ignore")


@pytest.mark.parametrize("pasted, plain", [
    ("x² - 5x + 6 = 0", "x^2 - 5x + 6 = 0"),
    ("φ = (1 + √5) / 2", "φ = (1 + sqrt(5)) / 2"),
    ("√(b² - 4ac)", "sqrt(b^2 - 4ac)"),
    ("2π r = 6", "2 pi r = 6"),
    ("a · b", "a * b"),
])
def test_symbols_are_normalised(pasted, plain):
    assert " ".join(normalize(pasted).split()) == plain


def test_pasted_golden_ratio_gives_the_same_answer_as_plain_text():
    a, b = solve("φ = (1 + √5) / 2", var="φ"), solve("phi = (1 + sqrt(5)) / 2", var="phi")
    assert a.verified and a.answer.replace("φ", "phi") == b.answer == "phi = 1/2 + sqrt(5)/2"


def test_plus_minus_is_refused_not_misread():
    with pytest.raises(ParseError, match="two equations"):
        solve("x = (-b ± √(b² - 4ac)) / 2a", var="x")


@pytest.mark.parametrize("q", ["e^(i*pi)+1=0", "e^(iπ) + 1 = 0", "e^(2*i*pi)=1", "e^(i*pi/3)=1/2+sqrt(3)*i/2"])
def test_euler_identities_are_checked_as_complex_numbers(q):
    s = solve(q)
    assert s.answer == "True" and s.verified


def test_false_complex_identity_is_reported_false():
    assert solve("e^(i*pi/3)=1/2").answer == "False"


def test_euler_with_an_unknown_is_still_refused():
    with pytest.raises(UnsupportedProblem, match="imaginary unit"):
        solve("e^(i*pi)=x")


def test_i_is_still_an_ordinary_letter_elsewhere():
    s = solve("2i+3=11")
    assert s.answer == "i = 4" and s.verified


def test_the_unknown_keeps_its_own_name_in_the_answer():
    s = solve("3^2+4^2=c^2")
    assert s.answer == "c = -5   or   c = 5" and s.verified
