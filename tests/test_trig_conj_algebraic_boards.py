from mathwalk.engine import solve


def _walk(q, rule):
    return next(s.walk for s in solve(q).steps if s.rule == rule)


def test_isolate_trig_is_a_board():
    assert all(f.get("board") for f in _walk("2cos(x)=1", "isolate_trig"))


def test_conjugate_step_shows_the_conjugate_in_red():
    walk = _walk("(1+2i)/(3-i)", "conjugate")
    assert all(f.get("board") for f in walk) and "bd-op" in walk[-1]["latex"]


def test_solve_algebraic_in_a_log_equation_is_a_board():
    assert all(f.get("board") for f in _walk("log(x)+log(x-1)=1", "solve_algebraic"))
