import pytest

from mathwalk import solve
from mathwalk.parser import ParseError, parse

PAYLOADS = [
    "__import__('os').mkdir('pwned')",
    "(1).__class__",
    "x.__class__",
    "open('pwned','w')",
    "[c for c in ().__class__.__bases__]",
    "(lambda: 1)()",
]


@pytest.mark.parametrize("q", PAYLOADS)
def test_code_is_rejected_and_never_runs(q, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ParseError):
        parse(q)
    with pytest.raises(Exception):
        solve(q)
    assert not (tmp_path / "pwned").exists()


def test_builtin_names_are_plain_symbols():
    assert {s.name for s in parse("open").free_symbols} == {"o", "p", "n"}


@pytest.mark.parametrize("q,ans", [("2x+3=11", "x = 4"), ("abs(x)=3", "x = -3   or   x = 3"), ("|x-2|=5", "x = -3   or   x = 7")])
def test_normal_input_still_parses(q, ans):
    assert solve(q).answer == ans


def test_gamma_and_N_are_ordinary_variables():
    assert parse("N+gamma").free_symbols == {parse("N"), parse("gamma")}
