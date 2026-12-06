import pytest

from mathwalk import solve
from mathwalk.engine import LOG_NOTE


@pytest.mark.parametrize("q", ["log(x)=2", "log(100)", "integrate log(x)", "log(x, 2)+log(x)=3", "log (2x) = 3"])
def test_plain_log_is_explained_as_natural_log(q):
    assert LOG_NOTE in solve(q).alt_forms


@pytest.mark.parametrize("q", ["ln(x)=2", "log(x, 10)=2", "log10(x)=2", "log2(8)", "x+1=3"])
def test_no_note_when_the_base_is_not_in_doubt(q):
    assert LOG_NOTE not in solve(q).alt_forms


@pytest.mark.parametrize("q, ans", [("log10(100)", "2"), ("log2(8)", "3"), ("log10(x)=2", "x = 100"), ("log2(x)=3", "x = 8")])
def test_log10_and_log2_use_their_base(q, ans):
    assert solve(q).answer == ans
