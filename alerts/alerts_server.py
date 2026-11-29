"""Serves the alert page on 127.0.0.1 only.

OBS can load alerts_obs.py instead of running this file.
The page is http://127.0.0.1:8766/alert.html
"""

import os
import sys
import threading
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(ROOT)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)
HOST = "127.0.0.1"
PORT = 8766
FONT = os.path.join(PARENT, "fonts", "Anton-Regular.ttf")

try:
    import bundle_config
except ImportError:
    bundle_config = None


def listen_port():
    if bundle_config is None:
        return PORT
    try:
        return bundle_config.load()["ports"]["alerts"]
    except Exception:
        return PORT


def _chat_port():
    if bundle_config is None:
        return 8765
    try:
        return int(bundle_config.load()["ports"]["chat"])
    except Exception:
        return 8765


def _tell_chat(kind, name):
    url = "http://127.0.0.1:%s/credit?%s" % (
        _chat_port(),
        urllib.parse.urlencode({"kind": kind, "name": name}),
    )
    try:
        urllib.request.urlopen(url, timeout=2).read()
    except OSError:
        return


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        self._forward_credit()
        path = self.path.split("?", 1)[0]
        if path == "/anton.ttf":
            try:
                with open(FONT, "rb") as handle:
                    body = handle.read()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "font/ttf")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/config.js":
            brand = os.path.join(PARENT, "config.js")
            try:
                with open(brand, "rb") as handle:
                    body = handle.read()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def _forward_credit(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/alert.html":
            return
        query = urllib.parse.parse_qs(parsed.query)
        kind = ((query.get("type") or [""])[0] or "").strip().lower()
        platform = ((query.get("platform") or [""])[0] or "").strip().lower()
        name = ((query.get("name") or [""])[0] or "").strip()
        if kind == "follow" and platform == "youtube":
            credit = "subscriber"
        elif kind == "follow":
            credit = "follow"
        elif kind == "sub" and platform != "youtube":
            credit = "sub"
        elif kind == "member":
            credit = "member"
        else:
            return
        if not name:
            return
        threading.Thread(target=_tell_chat, args=(credit, name), name="credit", daemon=True).start()


class QuietHTTPServer(ThreadingHTTPServer):
    """A browser source closes its socket when the scene hides it. That is not a crash."""

    def handle_error(self, request, client_address):
        error = sys.exc_info()[1]
        if isinstance(error, (ConnectionError, BrokenPipeError, TimeoutError)):
            return
        super().handle_error(request, client_address)


class Service:
    def __init__(self):
        self._httpd = None
        self._thread = None

    def start(self):
        if self._httpd is not None:
            return
        httpd = QuietHTTPServer((HOST, listen_port()), Handler)
        thread = threading.Thread(target=httpd.serve_forever, name="qaulity-alerts", daemon=True)
        thread.start()
        self._httpd = httpd
        self._thread = thread

    def stop(self):
        httpd = self._httpd
        self._httpd = None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None


def main():
    service = Service()
    service.start()
    print("Alerts on http://%s:%s/alert.html" % (HOST, listen_port()))
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        service.stop()


if __name__ == "__main__":
    main()
