import pytest

from mathwalk.engine import solve


def _why(q):
    return " ".join(st.explain for st in solve(q).steps)


@pytest.mark.parametrize("q,words", [("-4*-5", "A negative times a negative is positive."), ("-4*5", "the product is negative"),
                                     ("-3-5", "keep the minus sign"), ("7-10", "The number with the bigger size, -10, is negative"),
                                     ("-3+8", "so the answer is positive"), ("-6+6", "they cancel"),
                                     ("5+(-8)", "adding a negative number is the same as subtracting"),
                                     ("10-(-4)", "subtracting a negative number is the same as adding")])
def test_sign_rules_are_explained(q, words):
    assert words in _why(q)


@pytest.mark.parametrize("q,ans", [("-4*-5", "20"), ("7-10", "-3"), ("-3-5", "-8"), ("-3+8", "5"), ("-6+6", "0"), ("-12+5", "-7"),
                                   ("10-(-4)", "14"), ("5+(-8)", "-3")])
def test_answers_are_unchanged(q, ans):
    assert solve(q).answer == ans


def test_plain_positive_sums_get_no_sign_note():
    assert _why("4+5") == "Add/subtract: 4 + 5 = 9."
