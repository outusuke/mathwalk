"""Start the solver on a free local port and open it in the browser."""
import argparse
import threading
import webbrowser
from http.server import ThreadingHTTPServer

from .server import _CTX, ClientLimits, Handler


def main() -> None:
    ap = argparse.ArgumentParser(prog="mathwalk-app", description="Open MathSteps in your browser")
    ap.add_argument("--port", type=int, default=0, help="port to use (default: any free port)")
    ap.add_argument("--no-browser", action="store_true", help="only print the address")
    a = ap.parse_args()
    Handler.limits = ClientLimits(per_minute=0)
    if _CTX.get_start_method() == "forkserver":
        from multiprocessing import forkserver
        forkserver.ensure_running()
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    print(f"MathSteps is running at {url}  (press Ctrl+C to stop)", flush=True)
    if not a.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
