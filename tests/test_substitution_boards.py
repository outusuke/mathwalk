from mathwalk.engine import solve


def _walk(q, rule):
    return next(s.walk for s in solve(q).steps if s.rule == rule)


def test_exponential_substitution_steps_are_boards():
    for rule in ("substitute_power", "solve_for_u", "back_substitute"):
        walk = _walk("5^(2x)-3*5^x+2=0", rule)
        assert all(f.get("board") for f in walk)
        assert "bd-res" in walk[-1]["latex"]


def test_trig_substitution_steps_are_boards():
    for rule in ("substitute", "solve_for_u"):
        walk = _walk("2sin(x)^2-sin(x)-1=0", rule)
        assert all(f.get("board") for f in walk)
