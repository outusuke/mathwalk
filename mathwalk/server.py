"""Tiny dependency-free web server: serves the GUI and a JSON API.

    python -m mathwalk.server            # http://127.0.0.1:8000
    python -m mathwalk.server --host 0.0.0.0 --port 8000   # inside a container
"""
import argparse
import collections
import json
import math
import ctypes
import multiprocessing as mp
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

from . import solve, UnsupportedProblem, ParseError
from .latex_input import latex_to_text

INDEX = Path(__file__).parent / "web" / "index.html"
VENDOR = (Path(__file__).parent / "web" / "vendor").resolve()     # third-party browser code (KaTeX), served offline
_VENDOR_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2",
                 ".txt": "text/plain; charset=utf-8"}
TIMEOUT = 10        # seconds per problem
MAX_LEN = 300       # characters per problem
MAX_LATEX = 1000    # characters of editor LaTeX per problem
MEM_LIMIT = 1 << 30 # 1 GiB per solve
MAX_CONCURRENT = 4  # solves running at once; the rest get a 503
_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
RATE_PER_MINUTE = 60    # solves per client address
MAX_PER_CLIENT = 2      # solves one client may have running at once
# Children come from a fork server, not from this threaded process: forking while other threads hold locks can deadlock the child.
_CTX = None if os.environ.get("MATHWALK_IN_PROCESS") else mp.get_context("forkserver" if "forkserver" in mp.get_all_start_methods() else "spawn")
if _CTX and _CTX.get_start_method() == "forkserver":
    _CTX.set_forkserver_preload(["mathwalk"])
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


_VAR_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,15}")


class ClientLimits:
    """Sliding one-minute window plus a cap on solves in flight, per client address."""

    def __init__(self, per_minute=RATE_PER_MINUTE, max_inflight=MAX_PER_CLIENT, clock=time.monotonic):
        self.per_minute, self.max_inflight, self._clock = per_minute, max_inflight, clock
        self._lock = threading.Lock()
        self._hits = {}
        self._busy = {}

    def enter(self, who):
        """None if allowed (call leave() afterwards), else the seconds to wait."""
        now = self._clock()
        with self._lock:
            if self.max_inflight and self._busy.get(who, 0) >= self.max_inflight:
                return 1
            if self.per_minute:
                hits = self._hits.setdefault(who, collections.deque())
                while hits and now - hits[0] >= 60:
                    hits.popleft()
                if len(hits) >= self.per_minute:
                    return max(1, math.ceil(60 - (now - hits[0])))
                hits.append(now)
                if len(self._hits) > 10_000:
                    self._hits = {k: v for k, v in self._hits.items() if v and now - v[-1] < 60}
            self._busy[who] = self._busy.get(who, 0) + 1
        return None

    def leave(self, who):
        with self._lock:
            if self._busy.get(who, 0) <= 1:
                self._busy.pop(who, None)
            else:
                self._busy[who] -= 1


def _answer(q, var, i_is_var):
    try:
        return 200, solve(q, var=var, i_is_var=i_is_var).to_dict()
    except (UnsupportedProblem, ParseError) as exc:
        body = {"error": str(exc)}
        if getattr(exc, "variables", None):
            body["variables"] = exc.variables
        return 400, body
    except MemoryError:
        return 500, {"error": "That problem is too large to solve."}
    except Exception as exc:
        return 500, {"error": f"Could not solve this: {exc}"}


def _worker(conn, q, var, i_is_var):
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except Exception:
        pass
    conn.send(_answer(q, var, i_is_var))


def _solve_in_thread(q, var, i_is_var):
    """For platforms without usable child processes (Android): solve in a thread and interrupt it on timeout."""
    box = []
    worker = threading.Thread(target=lambda: box.append(_answer(q, var, i_is_var)), daemon=True)
    worker.start()
    worker.join(TIMEOUT)
    if worker.is_alive():
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(worker.ident), ctypes.py_object(TimeoutError))
        worker.join(1)
        return 500, {"error": f"This took longer than {TIMEOUT}s, so it was stopped. Try a simpler problem."}
    return box[0]


def solve_isolated(q, var, i_is_var=False):
    """Run in a child process so a hang/crash/memory blow-up can never take the server down."""
    if len(q) > MAX_LEN:
        return 400, {"error": f"Problem too long (max {MAX_LEN} characters)."}
    if not _slots.acquire(blocking=False):
        return 503, {"error": "The server is busy. Try again in a moment."}
    try:
        if os.environ.get("MATHWALK_IN_PROCESS"):
            return _solve_in_thread(q, var, i_is_var)
        parent, child = _CTX.Pipe(False)
        proc = _CTX.Process(target=_worker, args=(child, q, var, i_is_var), daemon=True)
        proc.start()
        child.close()
        try:
            if parent.poll(TIMEOUT):
                return parent.recv()
            return 500, {"error": f"This took longer than {TIMEOUT}s, so it was stopped. Try a simpler problem."}
        except EOFError:
            return 500, {"error": "The solver crashed on this input (likely too big)."}
        finally:
            if proc.is_alive():
                proc.kill()
            proc.join(1)
    finally:
        _slots.release()


def vendor_file(url_path: str):
    """Map '/vendor/katex/katex.min.js' to a file inside VENDOR, or None. Anything that resolves outside VENDOR
    (../, absolute paths, encoded dots, backslashes, NUL bytes, symlinks pointing out) is refused."""
    rel = unquote(url_path[len("/vendor/"):])
    if not rel or "\x00" in rel or "\\" in rel:
        return None
    try:
        target = (VENDOR / rel).resolve()
    except (OSError, ValueError):
        return None
    return target if VENDOR in target.parents and target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    timeout = 15    # drop clients that stall mid-request
    limits = None   # a ClientLimits; main() turns it on

    def _send(self, code, body: bytes, ctype: str, headers: dict | None = None):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **(headers or {})}.items():
                self.send_header(k, v)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass  # browser went away; nothing to do

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            return self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8", {"Content-Security-Policy": CSP})
        if url.path == "/api/solve":
            q = parse_qs(url.query).get("q", [""])[0]
            var = parse_qs(url.query).get("var", [None])[0] or None
            i_is_var = parse_qs(url.query).get("ivar", [""])[0] == "1"
            if var is not None and not _VAR_NAME.fullmatch(var):
                return self._send(400, json.dumps({"error": "That is not a valid variable name."}).encode(), "application/json")
            who = self.client_address[0]
            wait = self.limits.enter(who) if self.limits else None
            if wait is not None:
                return self._send(429, json.dumps({"error": f"Too many requests. Try again in {wait} s."}).encode(),
                                  "application/json", {"Retry-After": str(wait)})
            try:
                code, data = solve_isolated(q, var, i_is_var)
            finally:
                if self.limits:
                    self.limits.leave(who)
            return self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json",
                              {"Retry-After": "2"} if code == 503 else None)
        if url.path == "/api/latex":
            q = parse_qs(url.query).get("q", [""])[0]
            try:
                if len(q) > MAX_LATEX:
                    raise ParseError(f"Problem too long (max {MAX_LATEX} characters).")
                code, data = 200, {"text": latex_to_text(q)}
            except ParseError as exc:
                code, data = 400, {"error": str(exc)}
            return self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json")
        if url.path.startswith("/vendor/"):
            f = vendor_file(url.path)
            if f is None:
                return self._send(404, b"not found", "text/plain")
            return self._send(200, f.read_bytes(), _VENDOR_TYPES.get(f.suffix, "application/octet-stream"),
                              {"Cache-Control": "public, max-age=86400"})
        if url.path == "/health":
            return self._send(200, b"ok", "text/plain")
        self._send(404, b"not found", "text/plain")

    def log_message(self, *a):  # quiet
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--rate", type=int, default=RATE_PER_MINUTE, help="solves per minute per client address, 0 = no limit")
    a = ap.parse_args()
    Handler.limits = ClientLimits(per_minute=a.rate)
    if _CTX.get_start_method() == "forkserver":
        from multiprocessing import forkserver
        forkserver.ensure_running()     # import the solver now, not on the first request
    print(f"Open http://localhost:{a.port}", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
