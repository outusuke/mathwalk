import os
import subprocess
import sys

CODE = """
import sys
sys.modules['_posixshmem'] = None
from mathwalk import server
assert server.solve_isolated('2x+3=7', 'x')[0] == 200
"""


def test_in_process_mode_needs_no_posix_shared_memory():
    env = dict(os.environ, MATHWALK_IN_PROCESS="1")
    r = subprocess.run([sys.executable, "-c", CODE], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
