from mathwalk.models import plain_to_latex as f
from mathwalk import solve


def test_equation_lists_become_math():
    assert f("x = -2   or   x = 3") == r"x = -2 \quad\text{or}\quad x = 3"
    assert f("x = 2, x = 3") == r"x = 2 \quad\text{or}\quad x = 3"
    assert f("x ≠ 2") == r"x \neq 2"
    assert r"\sqrt{2}" in f("x = -sqrt(2), x = sqrt(2)")


def test_sentences_and_symbols_are_text_or_commands():
    assert f("no solution") == r"\text{no solution}"
    assert r"\cup" in f("(-∞, 2) ∪ (3, ∞)") and r"\infty" in f("(-∞, 2) ∪ (3, ∞)")
    assert f(r"\frac{1}{2}") == r"\frac{1}{2}"            # real LaTeX is left alone


def test_no_raw_text_in_step_cards():
    for q in ["sqrt(x+6)=x", "log(x)+log(x-3)=1", "3x+2y=16, 5x-4y=6", "x^2-2>0", "(x+1)/(x-2)=3"]:
        for st in solve(q).steps:
            for t in (st.before_latex, st.after_latex):
                assert "sqrt(" not in t and "*" not in t.replace(r"\*", ""), (q, st.rule, t)


def test_approx_lists_and_check_lines():
    t = f("x = 3/2 - sqrt(9 + 4*E)/2 ≈ -0.7290   or   x = 3/2 + sqrt(9 + 4*E)/2 ≈ 3.729")
    assert r"\approx -0.7290" in t and r"\approx 3.729" in t and r"\text{" in t and "sqrt(" not in t
    t = f("3*x + 2*y = 16:  16 = 16 ✓   and   5*x - 4*y = 6:  6 = 6 ✓")
    assert t.count(r"\checkmark") == 2 and "*" not in t


def test_same_variable_is_or_different_variables_is_comma():
    assert r"\text{or}" in f("x = 2, x = 3")
    assert r"\text{or}" not in f("x = 2, y = 3")


def test_interval_notation():
    t = f("(-∞, -sqrt(2)) ∪ (sqrt(2), ∞)")
    assert r"\sqrt{2}" in t and r"\cup" in t and r"\text" not in t and "sqrt(" not in t
    assert f("[1, 5)") == "[1, 5)"
