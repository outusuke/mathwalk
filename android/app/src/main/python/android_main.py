import os
import threading
from http.server import ThreadingHTTPServer

os.environ["MATHWALK_IN_PROCESS"] = "1"

from mathwalk.server import ClientLimits, Handler

_port = None


def start() -> int:
    global _port
    if _port is None:
        Handler.limits = ClientLimits(per_minute=0)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        _port = httpd.server_address[1]
    return _port
