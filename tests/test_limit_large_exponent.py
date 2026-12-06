import subprocess
import sys

import pytest

CODE = "from mathwalk import solve; s = solve({!r}); print(s.answer)"


@pytest.mark.parametrize("q, ans", [
    ("lim x->oo (1+1/x)^x", "e"),
    ("lim x->oo (1+2/x)^x", "exp(2)"),
    ("lim x->oo (x/(x+1))^x", "exp(-1)"),
])
def test_limits_with_a_huge_exponent_finish_quickly(q, ans):
    out = subprocess.run([sys.executable, "-c", CODE.format(q)], capture_output=True, text=True, timeout=60, check=True)
    assert out.stdout.strip() == ans
