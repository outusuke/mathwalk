import subprocess
import sys
import time
import urllib.request


def test_app_starts_on_a_free_port_and_answers():
    proc = subprocess.Popen([sys.executable, "-m", "mathwalk.app", "--no-browser"], stdout=subprocess.PIPE, text=True)
    try:
        line = proc.stdout.readline()
        url = line.split(" at ")[1].split()[0]
        for _ in range(50):
            try:
                assert urllib.request.urlopen(url + "/health", timeout=3).read().strip() == b"ok"
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise AssertionError("server did not answer")
    finally:
        proc.terminate()
        proc.wait(timeout=10)
