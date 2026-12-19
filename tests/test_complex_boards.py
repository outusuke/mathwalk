from mathwalk.complex_expression import solve_complex_expression


def _walk(text, rule):
    sol = solve_complex_expression(text, text)
    return next(s.walk for s in sol.steps if s.rule == rule)


def test_i_squared_step_is_a_board_ending_green():
    for text, rule in [("(2+3i)(1-i)", "simplify"), ("(1+2i)/(3-i)", "simplify")]:
        frames = _walk(text, rule)
        assert all(f.get("board") for f in frames)
        assert "bd-op" in frames[1]["latex"] and "bd-res" in frames[-1]["latex"]
