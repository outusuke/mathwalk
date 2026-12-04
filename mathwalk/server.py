"""Tiny dependency-free web server: serves the GUI and a JSON API.

    python -m mathwalk.server            # http://127.0.0.1:8000
    python -m mathwalk.server --host 0.0.0.0 --port 8000   # inside a container
"""
import argparse
import json
import multiprocessing as mp
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

from . import solve, UnsupportedProblem, ParseError

INDEX = Path(__file__).parent / "web" / "index.html"
VENDOR = (Path(__file__).parent / "web" / "vendor").resolve()     # third-party browser code (KaTeX), served offline
_VENDOR_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2",
                 ".txt": "text/plain; charset=utf-8"}
TIMEOUT = 10        # seconds per problem
MAX_LEN = 300       # characters per problem
MEM_LIMIT = 1 << 30 # 1 GiB per solve
MAX_CONCURRENT = 4  # solves running at once; the rest get a 503
_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
       "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


_VAR_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,15}")


def _worker(conn, q, var):
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except Exception:
        pass
    try:
        conn.send((200, solve(q, var=var).to_dict()))
    except (UnsupportedProblem, ParseError) as exc:
        body = {"error": str(exc)}
        if getattr(exc, "variables", None):
            body["variables"] = exc.variables
        conn.send((400, body))
    except MemoryError:
        conn.send((500, {"error": "That problem is too large to solve."}))
    except Exception as exc:
        conn.send((500, {"error": f"Could not solve this: {exc}"}))


def solve_isolated(q, var):
    """Run in a child process so a hang/crash/memory blow-up can never take the server down."""
    if len(q) > MAX_LEN:
        return 400, {"error": f"Problem too long (max {MAX_LEN} characters)."}
    if not _slots.acquire(blocking=False):
        return 503, {"error": "The server is busy. Try again in a moment."}
    try:
        ctx = mp.get_context("fork")
        parent, child = ctx.Pipe(False)
        proc = ctx.Process(target=_worker, args=(child, q, var), daemon=True)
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
            if var is not None and not _VAR_NAME.fullmatch(var):
                return self._send(400, json.dumps({"error": "That is not a valid variable name."}).encode(), "application/json")
            code, data = solve_isolated(q, var)
            return self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json",
                              {"Retry-After": "2"} if code == 503 else None)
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
    a = ap.parse_args()
    print(f"Open http://localhost:{a.port}", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
