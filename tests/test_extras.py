import pytest
from mathwalk import solve


def ok(q, contains, typ=None, level="exact"):
    s = solve(q)
    assert s.check == level and s.verified == (level == "exact"), s.pretty()
    assert all(st.verified for st in s.steps), s.pretty()
    assert contains in s.answer, s.pretty()
    if typ:
        assert s.type == typ, s.pretty()
    return s


# ---- rational simplification -------------------------------------------------
def test_rational_shows_factoring_and_cancelling():
    s = ok("(x^2-4)/(x-2)", "x + 2", "simplify_rational")
    assert [st.rule for st in s.steps] == ["factor", "cancel_common_factor"]
    assert "(x - 2)*(x + 2)" in s.steps[0].after
    assert any("Difference of squares" in sb["text"] for sb in s.steps[0].substeps)
    assert "x ≠ 2" in s.answer


def test_rational_sum_of_fractions():
    ok("1/(x-1)-1/(x^2-1)", "x/(x^2 - 1)", "simplify_rational")


def test_plain_expression_still_works():
    assert solve("(x+1)^2-(x-1)^2").answer == "4*x"


# ---- limits ------------------------------------------------------------------------
@pytest.mark.parametrize("q,ans", [
    ("lim x->0 sin(x)/x", "1"), ("lim x->2 (x^2-4)/(x-2)", "4"), ("lim x->3 x^2+1", "10"),
    ("lim x->oo (3x^2+1)/(x^2-5)", "3"), ("lim x->0 (1-cos(x))/x^2", "1/2"),
    ("limit of x/exp(x) as x->oo", "0"), ("lim x->1 (x^3-1)/(x-1)", "3"),
    ("lim x→0 1/x", "does not exist"), ("lim x->0+ 1/x", "oo"),
])
def test_limits(q, ans):
    s = ok(q, ans, "limit")
    assert s.detailed


def test_lhopital_is_named():
    assert any(st.rule == "lhopital" for st in solve("lim x->0 sin(x)/x").steps)


# ---- trig equations ------------------------------------------------------------------
@pytest.mark.parametrize("q", ["sin(x)=1/2", "2cos(x)=1", "tan(x)=1", "sin(2x)=sqrt(3)/2",
                               "cos(3x-1)=0", "sin(x)=-1/2", "2sin(x)+1=0"])
def test_trig(q):
    s = ok(q, "n", "trig_equation", level="sampled")      # n is only tested over a range
    assert s.detailed and "ImageSet" not in s.answer


def test_trig_out_of_range():
    assert solve("sin(x)=2").answer == "No solution"


# ---- log equations ----------------------------------------------------------------------
def test_log_domain_and_extraneous():
    s = ok("log(x)+log(x-3)=1", "3/2 + sqrt(9 + 4*E)/2", "log_equation")
    rules = [st.rule for st in s.steps]
    assert rules[0] == "log_domain" and "reject_extraneous" in rules and rules[-1] == "check"


@pytest.mark.parametrize("q,a", [("ln(x)=2", "exp(2)"), ("2log(x)=log(4x-3)", "x = 1"), ("log(x)-log(x-3)=1", "E")])
def test_log_more(q, a):
    ok(q, a, "log_equation")


def test_e_is_eulers_number():
    from mathwalk import solve
    assert solve("d/dx e^x").answer in ("exp(x)", "e^x")
    assert solve("lim x->0 (e^x-1)/x").answer == "1"
    assert solve("lim x->oo x*e^(-x)").answer == "0"
    assert "x" in solve("e^x=5").answer


def test_trig_polynomial_substitution():
    from mathwalk import solve
    for p in ["sin(x)^2=1/4", "2sin(x)^2-sin(x)-1=0", "cos(x)^2=1",
              "tan(x)^2=3", "2cos(x)^2+cos(x)-1=0"]:
        s = solve(p)
        assert s.type == "trig_equation" and s.check == "sampled" and all(st.verified for st in s.steps), p
    assert solve("sin(x)^2=2").answer == "No solution"
    assert solve("sin(x)^2+1=0").answer == "No solution"


def test_trig_no_redundant_family():
    from mathwalk import solve
    assert solve("cos(x)=-1").answer.count("or") == 0
