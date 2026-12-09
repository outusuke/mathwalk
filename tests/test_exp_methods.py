import pytest

from mathwalk import solve

SAME_BASE = ["2^x=8", "3^(x+1)=81", "2^(2x-1)=32", "5^x=125", "2^x=1/8", "3*2^x=24", "2^(x^2)=16", "10^x=1000",
             "6^x=36", "9^(2x-1)=81"]
COMMON_BASE = ["4^x=8", "(1/2)^x=4", "9^x=27", "8^x=32", "4^(x+1)=32", "25^x=125", "27^x=9", "4^x=2", "4^x=1/8"]


def titles(sol):
    return [m["title"] for m in sol.methods]


@pytest.mark.parametrize("q", SAME_BASE + COMMON_BASE)
def test_both_methods_are_verified_and_agree(q):
    sol = solve(q)
    assert sol.verified and len(sol.methods) == 2
    for m in sol.methods:
        assert m["answer"] == sol.answer and m["check"] == "exact", m["title"]
        assert all(st.verified for st in m["steps"]), [(m["title"], st.rule) for st in m["steps"] if not st.verified]


@pytest.mark.parametrize("q", SAME_BASE)
def test_same_base_is_the_default_and_logs_are_the_alternative(q):
    sol = solve(q)
    assert titles(sol) == ["By the same base", "By taking logarithms"]
    assert [m["default"] for m in sol.methods] == [True, False]
    assert "same_base" in [s.rule for s in sol.methods[0]["steps"]]
    assert "take_log" in [s.rule for s in sol.methods[1]["steps"]]


@pytest.mark.parametrize("q", COMMON_BASE)
def test_logs_are_the_default_and_a_common_base_is_the_alternative(q):
    sol = solve(q)
    assert titles(sol) == ["By taking logarithms", "By a common base"]
    assert [s.rule for s in sol.methods[1]["steps"]][-4:] == ["common_base", "same_base", "solve_exponent", "check"]


def test_default_steps_are_unchanged():
    sol = solve("2^x=8")
    assert [s.rule for s in sol.steps] == ["same_base", "solve_exponent", "check"]
    assert sol.steps == sol.methods[0]["steps"]


def test_common_base_steps():
    steps = solve("4^x=8").methods[1]["steps"]
    assert steps[0].after == "2^(2*x) = 2^3" and steps[1].after == "2*x = 3" and steps[2].after == "x = 3/2"


def test_isolating_the_power_comes_first_in_both_methods():
    sol = solve("3*2^x=24")
    assert [m["steps"][0].rule for m in sol.methods] == ["isolate_power", "isolate_power"]


@pytest.mark.parametrize("q", ["2^x=5", "3^x=7", "2^(2x)=3", "e^x=5", "2^x=-3", "4^x-3*2^x+2=0", "2^x=3^(x-1)"])
def test_no_picker_when_only_one_method_applies(q):
    assert solve(q).methods == []
