import pytest

from mathwalk import solve
from mathwalk.engine import UnsupportedProblem


@pytest.mark.parametrize("q, answer", [
    ("(4+3i)(2-i)", "11 + 2*I"),
    ("(3+2i)+(5-7i)", "8 - 5*I"),
    ("(2+i)(2-i)", "5"),
    ("i^2", "-1"),
    ("i^3", "-I"),
    ("(1+i)^2", "2*I"),
    ("(1+i)/(1-i)", "I"),
    ("1/i", "-I"),
])
def test_arithmetic_with_i_reaches_a_plus_bi(q, answer):
    s = solve(q)
    assert s.answer == answer and s.verified


def test_product_shows_the_expansion_then_i_squared():
    s = solve("(4+3i)(2-i)")
    assert [st.rule for st in s.steps] == ["expand", "simplify"]
    assert "i^{2}" in s.steps[0].after_latex


def test_division_uses_the_conjugate():
    assert [st.rule for st in solve("(1+i)/(1-i)").steps] == ["conjugate", "expand", "simplify"]


def test_a_fraction_plus_a_number_is_put_over_one_bottom_first():
    s = solve("1/i+1")
    assert [st.rule for st in s.steps] == ["one_fraction", "conjugate", "expand", "simplify"]
    assert s.steps[0].before_latex == r"1 + \frac{1}{i}" and s.steps[0].after_latex == r"\frac{i + 1}{i}"
    assert s.steps[1].after_latex == r"\frac{\left(i + 1\right)\left(- i\right)}{i\left(- i\right)}"
    assert s.answer == "1 - I" and s.verified


@pytest.mark.parametrize("q", ["1/i+1", "1/i", "(1+i)/(1-i)", "(2+i)/(3-i)+1", "2/(1+i)+1/i", "3/(2i)", "1/(1+i)+1/(1-i)"])
def test_fraction_steps_join_up_and_never_print_a_bare_minus_before_i(q):
    s = solve(q)
    assert s.verified and all(st.verified for st in s.steps)
    assert all(a.after == b.before for a, b in zip(s.steps, s.steps[1:]))
    assert not any(bad in text for st in s.steps for text in (st.before_latex, st.after_latex) for bad in ("- i i", "1 \\frac"))


def test_a_bottom_that_is_already_real_has_no_conjugate_step():
    s = solve("1/(1+i)+1/(1-i)")
    assert [st.rule for st in s.steps] == ["one_fraction", "expand", "simplify"] and s.answer == "1"


def test_i_next_to_other_letters_stays_a_variable():
    assert "I" not in solve("i*x+i*x").answer


@pytest.mark.parametrize("q, answer", [
    ("(2-i)^3=(2-i)^3", "True"),
    ("(4+3i)(2-i)=11+2i", "True"),
    ("(4+3i)(2-i)=10", "False"),
    ("i^2=-1", "True"),
])
def test_equations_in_i_alone_compare_two_complex_numbers(q, answer):
    s = solve(q)
    assert s.answer == answer and s.verified
    assert "x" not in " ".join(st.explain for st in s.steps).replace("mix", "")


def test_equation_in_i_multiplies_out_both_sides_first():
    assert [st.rule for st in solve("(4+3i)(2-i)=11+2i").steps] == ["expand", "compare_sides"]


@pytest.mark.parametrize("q", ["(4+3i)(2-i)=11+2i", "(4+3i)(2-i)=10", "(2-i)^3=(2-i)^3", "i^2=-1", "2i+3=11", "e^(i*pi)+1=0"])
def test_the_compare_step_starts_from_where_the_step_before_ended(q):
    s = solve(q)
    assert all(a.after == b.before and a.after_latex == b.before_latex for a, b in zip(s.steps, s.steps[1:]))


def test_the_compare_step_shows_both_sides_multiplied_out():
    s = solve("(4+3i)(2-i)=11+2i")
    assert s.steps[1].before_latex == "11 + 2 i = 11 + 2 i" and s.steps[1].after == "true"


@pytest.mark.parametrize("q, answer", [("2i+3=11", "False"), ("i^2=4", "False"), ("i^2+1=0", "True"), ("i^2=-1", "True")])
def test_i_alone_is_always_the_imaginary_unit(q, answer):
    assert solve(q).answer == answer


@pytest.mark.parametrize("q, var", [("i*x=6", "x"), ("i*x=6", "i"), ("2i*x=6", "x"), ("x^2+i=0", "x"), ("i*x+y=6", "x")])
def test_i_next_to_another_letter_is_refused_not_given_an_odd_answer(q, var):
    with pytest.raises(UnsupportedProblem, match="read as an ordinary letter"):
        solve(q, var=var)


def test_i_next_to_another_letter_still_solves_when_the_answer_holds_for_every_value():
    s = solve("x+i=3", var="x")
    assert s.answer == "x = 3 - i" and s.verified


def test_other_letters_in_a_coefficient_are_left_as_they_were():
    assert solve("y*x=6", var="x").type == "equation_generic"


@pytest.mark.parametrize("q, unit_answer, letter_answer", [
    ("i^2=4", "False", "i = -2   or   i = 2"),
    ("2i+3=11", "False", "i = 4"),
    ("i+1", "1 + I", "i + 1"),
])
def test_i_is_var_turns_the_imaginary_unit_off(q, unit_answer, letter_answer):
    assert solve(q).answer == unit_answer
    s = solve(q, i_is_var=True)
    assert s.answer == letter_answer and s.verified
