"""Start the solver on a free local port and show it in its own window."""
import argparse
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer

from .server import _CTX, ClientLimits, Handler


def _show_window(url: str) -> bool:
    try:
        from PySide6.QtCore import QUrl
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWidgets import QApplication
    except ImportError:
        return False
    app = QApplication(sys.argv[:1])
    view = QWebEngineView()
    view.setWindowTitle("MathSteps")
    view.resize(1000, 800)
    view.load(QUrl(url))
    view.show()
    app.exec()
    return True


def main() -> None:
    ap = argparse.ArgumentParser(prog="mathwalk-app", description="Open MathSteps in its own window")
    ap.add_argument("--port", type=int, default=0, help="port to use (default: any free port)")
    ap.add_argument("--no-browser", action="store_true", help="only print the address")
    ap.add_argument("--browser", action="store_true", help="use the web browser instead of a window")
    a = ap.parse_args()
    Handler.limits = ClientLimits(per_minute=0)
    if _CTX.get_start_method() == "forkserver":
        from multiprocessing import forkserver
        forkserver.ensure_running()
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    print(f"MathSteps is running at {url}  (press Ctrl+C to stop)", flush=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    if not (a.no_browser or a.browser) and _show_window(url):
        httpd.shutdown()
        return
    if not a.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        httpd.shutdown()


if __name__ == "__main__":
    main()
