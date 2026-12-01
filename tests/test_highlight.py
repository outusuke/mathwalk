import re

import pytest

from mathwalk import solve
from mathwalk.highlight import highlight

PROBLEMS = ["2x+3=11", "x^2-5x+6=0", "(x+1)/(x-2)=3", "sqrt(x+6)=x", "x^3-4x=0", "sin(x)=1/2",
            "2sin(x)^2-sin(x)-1=0", "3x+2y=16, 5x-4y=6", "x+y=5, x-y=1", "d/dx x^2*sin(x)",
            "integrate x^2 sin(x)", "lim x->0 sin(x)/x", "x^2-5x+6>0", "|x-2|=5", "log(x)+log(x-3)=1"]


def unmark(s: str) -> str:
    """Remove every \\htmlClass{hl-..}{ ... } wrapper, keeping the contents."""
    while True:
        m = re.search(r"\\htmlClass\{hl-(?:old|new)\}\{", s)
        if not m:
            return s
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(s[i], 0)
            i += 1
        s = s[:m.start()] + s[m.end():i - 1] + s[i:]


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


def test_marks_changed_parts_only():
    b, a = highlight("2 x + 3 = 11", "2 x = 8")
    assert "\\htmlClass{hl-old}{+ 3}" in b and "\\htmlClass{hl-new}{8}" in a
    assert "2 x" in b and "2 x" in a            # the shared part stays unmarked


def test_marks_inside_scripts_and_fractions_not_whole_term():
    b, a = highlight("x^{2} + 1 = 0", "x^{3} + 1 = 0")
    assert b.startswith("x^{\\htmlClass{hl-old}{2}}") and a.startswith("x^{\\htmlClass{hl-new}{3}}")
    b, a = highlight(r"\frac{x + 1}{x - 2}", r"\frac{x + 1}{x - 3}")
    assert b.startswith(r"\frac{x + 1}") and "hl-old}{2}" in b and "hl-new}{3}" in a


def test_no_marks_when_nothing_is_shared():
    assert highlight(r"\frac{1}{2} + \frac{1}{3}", r"\frac{5}{6}") == ("", "")
    assert highlight("x = 1", "x = 1") == ("", "")
    assert highlight("", "x") == ("", "")


def test_text_arguments_keep_their_spaces():
    b, a = highlight(r"x - 2 = 0 \quad\text{ or }\quad y = 1", r"x = 2 \quad\text{ or }\quad y = 1")
    assert r"\text{ or }" in b and r"\text{ or }" in a


def test_environment_is_diffed_cell_by_cell():
    b, a = highlight(r"\begin{cases}x + y = 5 \\ x - y = 1\end{cases}",
                     r"\begin{cases}x + y = 5 \\ 2 x = 6\end{cases}")
    assert b.startswith(r"\begin{cases} x + y = 5") and b.endswith(r"\end{cases}")
    assert "hl-old" in b and "hl-new" in a


@pytest.mark.parametrize("bad", ["x = {", "}", r"\left( x", "x^", r"\begin{cases} x"])
def test_unparseable_input_falls_back_to_no_marks(bad):
    assert highlight(bad, "x = 1") == ("", "")


@pytest.mark.parametrize("problem", PROBLEMS)
def test_marking_never_changes_the_math(problem):
    """Removing the marks must give back exactly the original LaTeX (modulo spacing)."""
    for st in solve(problem).steps:
        if st.before_hl or st.after_hl:
            assert norm(unmark(st.before_hl)) == norm(st.before_latex), st.rule
            assert norm(unmark(st.after_hl)) == norm(st.after_latex), st.rule


def test_most_equation_steps_get_marks():
    steps = [st for p in PROBLEMS[:10] for st in solve(p).steps]
    assert sum(1 for st in steps if st.before_hl) >= len(steps) // 2


def test_steps_expose_marks_in_json():
    d = solve("2x+3=11").to_dict()["steps"][0]
    assert "hl-old" in d["before_hl"] and "hl-new" in d["after_hl"]
