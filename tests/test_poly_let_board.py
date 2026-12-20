from mathwalk.engine import solve


def test_let_u_step_of_a_quartic_is_a_board():
    sol = solve("x^4-5x^2+4=0")
    steps = [s for m in sol.methods for s in m["steps"]] if sol.methods else sol.steps
    walks = [s["walk"] if isinstance(s, dict) else s.walk for s in steps if (s["rule"] if isinstance(s, dict) else s.rule) == "substitute"]
    assert walks and all(f.get("board") for f in walks[0])
    assert "bd-op" in walks[0][1]["latex"] and "bd-res" in walks[0][-1]["latex"]
