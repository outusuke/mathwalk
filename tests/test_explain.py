"""The sentence in `explain` must match the maths in before/after."""
import re
import warnings

import pytest
import sympy as sp

import mathwalk.linear as linear
from mathwalk import solve
from mathwalk import verify as V
from test_inequality_domain import PROBLEMS as DOMAIN
from test_trig_walks import QS as TRIG
from test_verification import PROBLEMS

warnings.filterwarnings("ignore")
x = sp.Symbol("x")
ALL = list(dict.fromkeys(list(PROBLEMS) + TRIG + DOMAIN + [
    "3(x-1)+2=5x-7", "x/2+x/3=5", "4x-7=2x+9", "2x+3<=11", "-3x>6", "x/3-1>=2", "x^2-5x+6>0", "2x+3=2x+3", "7x=7"]))
REL = re.compile(r"\s(<=|>=|<|>|=)\s")
SAYS = [(re.compile(r"^Add (.+?) to both sides"), "+"), (re.compile(r"^Subtract (.+?) from both sides"), "-"),
        (re.compile(r"^Multiply both sides by (.+?)(?:,| to |\.|$)"), "*"), (re.compile(r"^Divide both sides by (.+?)(?:\.| to |$)"), "/")]


def sides(text):
    left, _, right = REL.split(text, maxsplit=1)
    return sp.sympify(left.replace("^", "**")), sp.sympify(right.replace("^", "**"))


def sentence_matches_maths(step) -> bool:
    """Reads the number back out of the sentence and applies it to before; independent of balance()."""
    for pattern, op in SAYS:
        m = pattern.match(step.explain)
        if m:
            k = sp.sympify(m.group(1).replace("^", "**"))
            (bl, br), (al, ar) = sides(step.before), sides(step.after)
            f = {"+": lambda e: e + k, "-": lambda e: e - k, "*": lambda e: e * k, "/": lambda e: e / k}[op]
            return V.is_zero(al - f(bl)) and V.is_zero(ar - f(br))
    return True


def both_sides_steps(q):
    try:
        return [st for st in solve(q, var="x").steps if re.match(r"^(Add|Subtract|Multiply|Divide) .*both sides", st.explain)]
    except Exception:
        return []


def test_there_are_both_sides_steps_to_check():
    assert sum(len(both_sides_steps(q)) for q in ALL) >= 10


@pytest.mark.parametrize("q", ALL)
def test_every_both_sides_sentence_matches_its_maths(q):
    for st in both_sides_steps(q):
        assert sentence_matches_maths(st), (q, st.rule, st.explain, st.before, st.after)
        assert st.verified, (q, st.rule)


def test_balanced_is_exact():
    before = sp.Eq(2 * x + 3, 11, evaluate=False)
    assert V.balanced(before, sp.Eq(2 * x, 8, evaluate=False), "-", 3)
    assert not V.balanced(before, sp.Eq(2 * x, 8, evaluate=False), "-", 4)
    assert not V.balanced(before, sp.Eq(2 * x, 8, evaluate=False), "+", 3)
    half = sp.Eq(x + sp.Rational(3, 2), sp.Rational(11, 2), evaluate=False)
    assert V.balanced(before, half, "/", 2) and not V.balanced(before, half, "/", 3)
    assert not V.balanced(before, sp.Eq(x + 2, 5, evaluate=False), "/", 2)      # the right side is wrong


def test_a_wrong_number_in_the_sentence_is_caught(monkeypatch):
    real = linear.balance
    monkeypatch.setattr(linear, "balance", lambda b, a, op, k: (real(b, a, op, k + 1)[0], real(b, a, op, k)[1]))
    steps = both_sides_steps("2x+3=11")
    assert steps and not all(sentence_matches_maths(st) for st in steps)       # the scan notices


def test_a_step_that_is_not_that_operation_is_not_verified(monkeypatch):
    monkeypatch.setattr(V, "balanced", lambda *a: False)
    assert not solve("2x+3=11").verified
    assert not solve("2x+3<=11").verified


# every other sentence: a number it quotes must appear in the problem, before, after or substeps
NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
BENIGN = {("reject_extraneous", "0"), ("scale_equations", "1"), ("critical_angles", "2"),
          ("limit_of_reciprocal_powers", "0"), ("write_answer", "0")}      # the word "0", "equation 1", "2π"


@pytest.mark.parametrize("q", ALL)
def test_numbers_quoted_in_a_sentence_come_from_the_step(q):
    try:
        s = solve(q, var="x")
    except Exception:
        return
    for st in s.steps:
        have = set(NUM.findall(" ".join([str(st.before), str(st.after), s.problem] + [sb["text"] for sb in st.substeps])))
        missing = {n for n in NUM.findall(st.explain) if n not in have and (st.rule, n) not in BENIGN}
        assert not missing, (q, st.rule, missing, st.explain)
