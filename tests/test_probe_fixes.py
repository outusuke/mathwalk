import pytest

from mathwalk import solve


@pytest.mark.parametrize("q, ans", [
    ("integrate abs(x) from -2 to 2", "4"),
    ("integrate x*e^(-x) from 0 to oo", "1"),
    ("integrate 1/x from 1 to oo", "oo"),
    ("integrate 1/x^2 from 1 to oo", "1"),
    ("integrate 1/(x^2+1) from -oo to oo", "pi"),
])
def test_definite_integrals_use_the_limits(q, ans):
    s = solve(q)
    assert s.answer == ans
    assert "C" not in s.answer.split() and "Integral" not in s.answer


@pytest.mark.parametrize("q", ["integrate x*e^(-x) from 0 to oo", "integrate 1/x from 1 to oo", "integrate 1/x^2 from 1 to oo"])
def test_improper_integrals_are_checked(q):
    assert solve(q).check == "exact"


def test_an_antiderivative_is_never_an_unevaluated_integral():
    assert "Integral" not in solve("integrate abs(x)").answer


@pytest.mark.parametrize("q", ["lim x->oo sin(x)", "lim x->0 sin(1/x)", "lim x->0 abs(x)/x"])
def test_limits_that_do_not_exist_say_so(q):
    assert solve(q).answer == "does not exist"


@pytest.mark.parametrize("q, ans", [("lim x->0+ abs(x)/x", "1"), ("lim x->0- abs(x)/x", "-1")])
def test_one_sided_limits_of_abs_over_x(q, ans):
    assert solve(q).answer == ans


def test_lhopital_still_gives_worked_steps_when_it_is_sound():
    s = solve("lim x->0 sin(x)/x")
    assert s.answer == "1" and s.check == "exact" and [t.rule for t in s.steps][:2] == ["indeterminate_form", "lhopital"]


@pytest.mark.parametrize("q, ans", [
    ("0x=5", "No solution"), ("0x=0", "All real numbers"), ("x-x=1", "No solution"), ("x-x=0", "All real numbers"),
    ("5=6", "False"), ("5=5", "True"), ("sqrt(2)^2=2", "True"), ("3x+0x=6", "x = 2"), ("0b+1=2", "No solution"),
])
def test_equations_with_no_unknown_left_are_decided(q, ans):
    assert solve(q).answer == ans
