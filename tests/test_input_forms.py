"""Pasted maths symbols are read, and what the solver can't mean is refused instead of answered."""
import warnings

import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem
from mathwalk.parser import ParseError, normalize, reads_i_as_unit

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


@pytest.mark.parametrize("q, answer", [
    ("e^(i*2)=e^(i*2)", "True"),
    ("e^(2*i)+1=0", "False"),
    ("e^(i*2)=1", "False"),
    ("e^(-i*2)*e^(i*2)=1", "True"),
    ("exp(i*2)=exp(i*2)", "True"),
])
def test_i_is_the_imaginary_unit_in_a_power_of_e_without_pi(q, answer):
    s = solve(q)
    assert s.answer == answer and s.verified and not s.alt_forms


def test_a_power_of_e_without_pi_is_not_left_as_a_letter():
    assert solve("e^(i*2)").answer == "cos(2) + I*sin(2)"


@pytest.mark.parametrize("q, unit", [
    ("e^(i*2)=e^(i*2)", True), ("sqrt(2)*i", True), ("e^(i*pi)+1=0", True),
    ("i*x=6", False), ("e^(i*t)=1", False), ("x+i=3", False), ("e^2=e^2", False),
])
def test_i_is_the_unit_only_when_no_other_letter_is_there(q, unit):
    assert reads_i_as_unit(q) is unit


def test_euler_identity_shows_the_power_of_e_before_comparing():
    s = solve("e^(i*pi)+1=0")
    assert [st.rule for st in s.steps] == ["euler_formula", "compare_sides"]
    assert "e^{" in s.steps[0].before_latex and s.steps[0].verified


def test_euler_step_works_out_cosine_and_sine():
    lines = [x["latex"] for x in solve("e^(i*pi)+1=0").steps[0].substeps]
    assert lines[:3] == [r"e^{\pi i} = \cos \pi + i\sin \pi", r"= -1 + i\cdot 0", "= -1"]
    assert r"\frac{\sqrt{3} i}{2}" in solve("e^(i*pi/3)=1/2").steps[0].substeps[-2]["latex"]


@pytest.mark.parametrize("q, shown", [
    ("e^(i*2)=e^(i*2)", "e^{2 i} = e^{2 i}"),
    ("e^(-i*2)=e^(-2*i)", "e^{- 2 i} = e^{- 2 i}"),
    ("e^(i*pi*2)=1", r"e^{2 \pi i} = 1"),
])
def test_the_euler_step_shows_the_exponent_worked_out(q, shown):
    assert solve(q).steps[0].before_latex == shown


def test_the_euler_step_shows_a_typed_fraction_without_a_stray_one():
    before = solve("1/2+sqrt(3)*i/2=e^(i*pi/3)").steps[0].before_latex
    assert before.startswith(r"\frac{\sqrt{3} i}{2} + \frac{1}{2} = ") and "cdot" not in before


@pytest.mark.parametrize("q, back", [
    ("e^(i*pi)+1=0", r"\left(-1\right) + 1 = 0"),
    ("-1=e^(i*pi)", r"-1 = \left(-1\right)"),
    ("e^(i*pi)=e^(-i*pi)", r"\left(-1\right) = \left(-1\right)"),
    ("2e^(i*pi)=-2", r"2 \left(-1\right) = -2"),
    ("exp(i*pi)=-1", r"\left(-1\right) = -1"),
    ("e^(i*2)=e^(i*2)", r"\left(\cos{\left(2 \right)} + i \sin{\left(2 \right)}\right) = "
                       r"\left(\cos{\left(2 \right)} + i \sin{\left(2 \right)}\right)"),
])
def test_euler_step_puts_the_value_back_into_the_problem(q, back):
    step = solve(q).steps[0]
    assert step.rule == "euler_formula" and step.substeps[-1]["latex"] == back
    assert step.walk[-2]["latex"] == back and step.walk[-1]["caption"] == "So we get:"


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


def test_the_unknown_keeps_its_own_name_in_the_answer():
    s = solve("3^2+4^2=c^2")
    assert s.answer == "c = -5   or   c = 5" and s.verified
