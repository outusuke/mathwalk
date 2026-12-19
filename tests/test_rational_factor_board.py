from mathwalk.engine import solve


def test_factor_step_of_a_fraction_is_a_board():
    sol = solve("(x^2-4)/(x^2-x-2)")
    walk = next(s.walk for s in sol.steps if s.rule == "factor")
    assert all(f.get("board") for f in walk)
    assert "bd-res" in walk[1]["latex"] and "bd-res" in walk[-1]["latex"]
