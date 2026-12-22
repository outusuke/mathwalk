import pytest

from mathwalk.engine import solve
from test_web_smoke import base, browser, no_sideways_scroll, page, solve as ui_solve  # noqa: F401


@pytest.mark.parametrize("q,ans", [("sin(30°)", "1/2"), ("cos(60°)", "1/2"), ("tan(45°)", "1"), ("sin(150°)", "1/2"),
                                   ("cos(210°)", "-sqrt(3)/2"), ("tan(300°)", "-sqrt(3)"), ("sin(90°)", "1"), ("cos(90°)", "0"),
                                   ("tan(180°)", "0"), ("sin(pi/6)", "1/2"), ("cos(2*pi/3)", "-1/2"),
                                   ("sin(390°)", "1/2"), ("sin(-30°)", "-1/2")])
def test_special_angles(q, ans):
    s = solve(q)
    assert s.answer == ans and s.verified
    assert s.steps[0].walk and all(f.get("board") for f in s.steps[0].walk)


def test_tan_of_90_degrees_is_refused_like_tan_pi_over_2():
    with pytest.raises(Exception, match="undefined"):
        solve("tan(90°)")


def test_a_bare_number_is_read_as_radians_with_a_hint():
    s = solve("sin(30)")
    assert s.answer == "sin(30)" and "radians" in s.alt_forms[0] and "sin(30°)" in s.alt_forms[0]


def test_a_degree_sign_works_inside_a_longer_expression():
    assert solve("sin(30°)+1").answer == "3/2"


def test_other_angles_and_letters_are_untouched():
    assert solve("sin(x)").answer == "sin(x)"
    assert solve("sin(pi/5)").type == "arithmetic"


def test_phone_has_no_sideways_scroll(page, base):
    for q in ("sin(150°)", "cos(2*pi/3)", "tan(300°)"):
        ui_solve(page, q)
        no_sideways_scroll(page)
