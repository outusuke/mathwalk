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


def test_euler_identity_shows_the_power_of_e_before_comparing():
    s = solve("e^(i*pi)+1=0")
    assert [st.rule for st in s.steps] == ["euler_formula", "compare_sides"]
    assert "e^{" in s.steps[0].before_latex and s.steps[0].verified


def test_euler_step_works_out_cosine_and_sine():
    lines = [x["latex"] for x in solve("e^(i*pi)+1=0").steps[0].substeps]
    assert lines == [r"e^{i \pi} = \cos \pi + i\sin \pi", r"= -1 + i\cdot 0", "= -1"]
    assert r"\frac{\sqrt{3} i}{2}" in solve("e^(i*pi/3)=1/2").steps[0].substeps[-1]["latex"]


def test_false_complex_identity_is_reported_false():
    assert solve("e^(i*pi/3)=1/2").answer == "False"


@pytest.mark.parametrize("q, ans", [
    ("e^(i*pi)=x", "x = -1"),
    ("x=e^(i*pi/2)", "x = I"),
    ("x+e^(i*pi/3)=1", "x = 1/2 - sqrt(3)*I/2"),
    ("x^2=e^(i*pi/2)", "x = sqrt(2)*(-1 - I)/2   or   x = sqrt(2)*(1 + I)/2"),
    ("e^(i*pi)<x", "x > -1"),
])
def test_i_is_the_imaginary_unit_in_an_euler_style_problem(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified


def test_cubic_with_a_complex_constant_lists_all_three_roots():
    s = solve("x^3=e^(i*pi/3)")
    assert s.answer.count(" = ") == 3 and s.verified


@pytest.mark.parametrize("q, msg", [
    ("e^(i*pi*x)=1", "infinitely many"),
    ("e^(i*pi/3)<1", "put in order"),
    ("x+y=e^(i*pi/2), x-y=1", "Systems with non-real"),
])
def test_complex_problems_that_cannot_be_answered_completely_are_refused(q, msg):
    with pytest.raises(UnsupportedProblem, match=msg):
        solve(q)


def test_i_is_still_an_ordinary_letter_elsewhere():
    s = solve("2i+3=11")
    assert s.answer == "i = 4" and s.verified


def test_the_unknown_keeps_its_own_name_in_the_answer():
    s = solve("3^2+4^2=c^2")
    assert s.answer == "c = -5   or   c = 5" and s.verified
