import subprocess
import sys

HANG = "x^2+y^2=1, y=x^3"   # sympy's solve does not return for this one


def cli(*args):
    return subprocess.run([sys.executable, "-m", "mathwalk", *args], capture_output=True, text=True, timeout=60)


def test_a_problem_that_never_finishes_is_stopped_with_a_message():
    r = cli(HANG, "--timeout", "2")
    assert r.returncode == 2 and r.stdout == ""
    assert r.stderr.strip() == "error: This took longer than 2s, so it was stopped. Try a simpler problem."


def test_the_limit_does_not_touch_problems_that_finish():
    r = cli("2x+3=11", "--timeout", "5")
    assert r.returncode == 0 and "x = 4" in r.stdout


def test_zero_means_no_limit():
    r = cli("2x+3=11", "--timeout", "0")
    assert r.returncode == 0 and "x = 4" in r.stdout
