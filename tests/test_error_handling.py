import pytest
import sympy as sp

from mathwalk import solve, transcendental, verify as V

x = sp.Symbol("x")


def _raiser(exc):
    def f(*a, **k):
        raise exc
    return f


def test_a_bug_inside_a_solver_is_not_hidden_by_the_fallback(monkeypatch):
    monkeypatch.setattr(transcendental, "solve_log", _raiser(NameError("typo")))
    with pytest.raises(NameError):
        solve("ln(x)=2")


@pytest.mark.parametrize("exc", [ValueError("x"), NotImplementedError(), TypeError("x"), ZeroDivisionError()])
def test_a_solver_that_cannot_handle_a_problem_falls_back_to_the_next_one(monkeypatch, exc):
    monkeypatch.setattr(transcendental, "solve_log", _raiser(exc))
    assert solve("ln(x)=2").answer


def test_memory_errors_are_not_turned_into_unverified_answers(monkeypatch):
    monkeypatch.setattr(V, "is_zero", _raiser(MemoryError()))
    with pytest.raises(MemoryError):
        V.satisfies(sp.Eq(x, 1, evaluate=False), x, 1)


def test_a_check_sympy_cannot_decide_counts_as_failed(monkeypatch):
    monkeypatch.setattr(V, "is_zero", _raiser(TypeError("x")))
    assert V.satisfies(sp.Eq(x, 1, evaluate=False), x, 1) is False
