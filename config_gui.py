"""One-click config GUI for Quality Stream Kit.

Opens a short-lived loopback page. No OBS and no separate service required.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import bundle_config
import kit_export
import obs_setup
import streamerbot_pack

ROOT = bundle_config.ROOT
UI_DIR = os.path.join(ROOT, "config-ui")
CHAT_DIR = os.path.join(ROOT, "chat")
ALERTS_DIR = os.path.join(ROOT, "alerts")
MUSIC_DIR = os.path.join(ROOT, "music")
LAYOUTS_DIR = os.path.join(ROOT, "layouts")
FONTS_DIR = os.path.join(ROOT, "fonts")
AVOID_PORTS = {8765, 8766, 8767}
_LAST_EXPORT_PATH = ""

# Same URL shapes as the OBS chat / alerts / music servers, so ?demo=1 pages work here.
DEMO_FILES = {
    "/chat.html": (CHAT_DIR, "chat.html"),
    "/chat.css": (CHAT_DIR, "chat.css"),
    "/endscreen.html": (CHAT_DIR, "endscreen.html"),
    "/endscreen.css": (CHAT_DIR, "endscreen.css"),
    "/rewardalert.html": (CHAT_DIR, "rewardalert.html"),
    "/rewardalert.css": (CHAT_DIR, "rewardalert.css"),
    "/trophy.png": (CHAT_DIR, "trophy.png"),
    "/alert.html": (ALERTS_DIR, "alert.html"),
    "/now-playing.html": (MUSIC_DIR, "now-playing.html"),
    "/theme.js": (LAYOUTS_DIR, "theme.js"),
    "/effects.js": (LAYOUTS_DIR, "effects.js"),
    "/anton.ttf": (FONTS_DIR, "Anton-Regular.ttf"),
}


def _read_raw(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Config must be a JSON object")
    return data


def current_config():
    if os.path.isfile(bundle_config.CONFIG_PATH):
        return bundle_config.normalize(_read_raw(bundle_config.CONFIG_PATH))
    if os.path.isfile(bundle_config.EXAMPLE_PATH):
        return bundle_config.normalize(_read_raw(bundle_config.EXAMPLE_PATH))
    return bundle_config.normalize({})


def example_config():
    if os.path.isfile(bundle_config.EXAMPLE_PATH):
        return bundle_config.normalize(_read_raw(bundle_config.EXAMPLE_PATH))
    return bundle_config.normalize({})


def deploy_local_payload():
    try:
        deploy = obs_setup.load_deploy_local(ROOT)
    except obs_setup.ObsSetupError as exc:
        return {
            "ok": True,
            "exists": False,
            "error": str(exc),
            "destination": "",
            "obsWebsocket": {
                "host": "127.0.0.1",
                "port": 4455,
                "password": "",
            },
            "obsRunning": obs_setup.obs_is_running(),
        }
    ws = obs_setup.websocket_settings(deploy)
    destination = str(deploy.get("destination") or "").strip()
    script_ready = False
    if destination:
        script_ready = os.path.isfile(
            os.path.join(os.path.abspath(destination), obs_setup.SCRIPT_NAME)
        )
    return {
        "ok": True,
        "exists": True,
        "destination": destination,
        "scriptReady": script_ready,
        "obsWebsocket": ws,
        "obsRunning": obs_setup.obs_is_running(),
    }


def save_config(data):
    if not isinstance(data, dict):
        raise ValueError("Body must be a JSON object")
    cfg = bundle_config.normalize(data)
    text = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    tmp = bundle_config.CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, bundle_config.CONFIG_PATH)
    bundle_config.write_brand_js()
    return cfg


def _json_bytes(payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return status, body, "application/json; charset=utf-8"


def _safe_join(base, relative):
    relative = relative.replace("\\", "/").lstrip("/")
    if ".." in relative.split("/"):
        return None
    path = os.path.normpath(os.path.join(base, *relative.split("/")))
    base_norm = os.path.normpath(base)
    if path != base_norm and not path.startswith(base_norm + os.sep):
        return None
    return path


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".ico": "image/x-icon",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "QaulityConfigGUI/1.0"

    def log_message(self, format, *args):
        return

    def _send(self, status, body, content_type, extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid JSON: %s" % exc) from exc
        return data

    def do_GET(self):
        self._handle_read()

    def do_HEAD(self):
        self._handle_read()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/config":
                cfg = save_config(self._read_json())
                status, body, ctype = _json_bytes({"ok": True, "config": cfg})
                self._send(status, body, ctype)
                return
            if path == "/api/streamerbot-pack":
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Body must be a JSON object")
                pack = streamerbot_pack.build_pack(bundle_config.normalize(data))
                status, body, ctype = _json_bytes({"ok": True, **pack})
                self._send(status, body, ctype)
                return
            if path == "/api/deploy-local":
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Body must be a JSON object")
                try:
                    deploy = obs_setup.load_deploy_local(ROOT)
                except obs_setup.ObsSetupError:
                    deploy = {
                        "destination": str(data.get("destination") or "").strip(),
                        "obsWebsocket": {
                            "host": "127.0.0.1",
                            "port": 4455,
                            "password": "",
                        },
                    }
                if data.get("destination") is not None:
                    deploy["destination"] = str(data.get("destination") or "").strip()
                deploy = obs_setup.merge_deploy_websocket(deploy, data.get("obsWebsocket"))
                obs_setup.save_deploy_local(ROOT, deploy)
                status, body, ctype = _json_bytes(deploy_local_payload())
                self._send(status, body, ctype)
                return
            if path == "/api/browse-folder":
                data = self._read_json()
                if not isinstance(data, dict):
                    data = {}
                chosen = obs_setup.browse_directory(str(data.get("initial") or "").strip())
                status, body, ctype = _json_bytes(
                    {"ok": True, "path": chosen, "cancelled": not bool(chosen)}
                )
                self._send(status, body, ctype)
                return
            if path == "/api/deploy":
                data = self._read_json()
                if not isinstance(data, dict):
                    data = {}
                try:
                    deploy = obs_setup.load_deploy_local(ROOT)
                except obs_setup.ObsSetupError:
                    deploy = {
                        "destination": "",
                        "obsWebsocket": {
                            "host": "127.0.0.1",
                            "port": 4455,
                            "password": "",
                        },
                    }
                if data.get("destination") is not None:
                    deploy["destination"] = str(data.get("destination") or "").strip()
                deploy = obs_setup.merge_deploy_websocket(deploy, data.get("obsWebsocket"))
                if not str(deploy.get("destination") or "").strip():
                    raise obs_setup.ObsSetupError(
                        "Set a deploy destination first, then Run deploy."
                    )
                obs_setup.save_deploy_local(ROOT, deploy)
                result = obs_setup.deploy_pack(ROOT, deploy)
                payload = deploy_local_payload()
                payload.update(result)
                status, body, ctype = _json_bytes(payload)
                self._send(status, body, ctype)
                return
            if path == "/api/obs/scenes":
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Body must be a JSON object")
                cfg = bundle_config.normalize(data.get("config") if isinstance(data.get("config"), dict) else data)
                try:
                    deploy = obs_setup.load_deploy_local(ROOT)
                except obs_setup.ObsSetupError:
                    deploy = {
                        "destination": "",
                        "obsWebsocket": {
                            "host": "127.0.0.1",
                            "port": 4455,
                            "password": "",
                        },
                    }
                if data.get("destination") is not None:
                    deploy["destination"] = str(data.get("destination") or "").strip()
                deploy = obs_setup.merge_deploy_websocket(deploy, data.get("obsWebsocket"))
                if data.get("saveWebsocket"):
                    obs_setup.save_deploy_local(ROOT, deploy)
                result = obs_setup.create_starter_scenes(ROOT, cfg, deploy)
                status, body, ctype = _json_bytes({"ok": True, **result})
                self._send(status, body, ctype)
                return
            if path == "/api/obs/script":
                data = self._read_json()
                if not isinstance(data, dict):
                    data = {}
                try:
                    deploy = obs_setup.load_deploy_local(ROOT)
                except obs_setup.ObsSetupError:
                    deploy = {
                        "destination": "",
                        "obsWebsocket": {
                            "host": "127.0.0.1",
                            "port": 4455,
                            "password": "",
                        },
                    }
                if data.get("destination") is not None:
                    deploy["destination"] = str(data.get("destination") or "").strip()
                deploy = obs_setup.merge_deploy_websocket(deploy, data.get("obsWebsocket"))
                if data.get("saveWebsocket"):
                    obs_setup.save_deploy_local(ROOT, deploy)
                result = obs_setup.register_script(ROOT, deploy)
                status, body, ctype = _json_bytes({"ok": True, **result})
                self._send(status, body, ctype)
                return
            if path == "/api/export":
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Body must be a JSON object")
                mode = str(data.get("mode") or "").strip().lower()
                if mode not in kit_export.MODES:
                    raise ValueError("mode must be kit or backup")
                parent = str(data.get("destination") or "").strip() or None
                cfg = data.get("config") if isinstance(data.get("config"), dict) else None
                result = kit_export.export_kit(
                    root=ROOT, parent=parent, mode=mode, config=cfg
                )
                global _LAST_EXPORT_PATH
                _LAST_EXPORT_PATH = str(result.get("path") or "")
                status, body, ctype = _json_bytes(result)
                self._send(status, body, ctype)
                return
            if path == "/api/export/open":
                data = self._read_json()
                if not isinstance(data, dict):
                    raise ValueError("Body must be a JSON object")
                path_open = os.path.abspath(str(data.get("path") or "").strip())
                if not path_open or not os.path.isdir(path_open):
                    raise ValueError("Folder not found")
                allowed = os.path.abspath(_LAST_EXPORT_PATH) if _LAST_EXPORT_PATH else ""
                if not allowed or path_open != allowed:
                    raise ValueError("Open only works for the folder from this session’s last export or backup")
                if os.name == "nt":
                    subprocess.Popen(["explorer", path_open], close_fds=True)
                else:
                    subprocess.Popen(["xdg-open", path_open], close_fds=True)
                status, body, ctype = _json_bytes({"ok": True, "path": path_open})
                self._send(status, body, ctype)
                return
            if path == "/api/reset":
                cfg = save_config(example_config())
                status, body, ctype = _json_bytes({"ok": True, "config": cfg})
                self._send(status, body, ctype)
                return
            if path == "/api/shutdown":
                status, body, ctype = _json_bytes({"ok": True})
                self._send(status, body, ctype)
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            self._send(404, b'{"error":"not found"}', "application/json; charset=utf-8")
        except (obs_setup.ObsSetupError, kit_export.KitExportError) as exc:
            status, body, ctype = _json_bytes({"ok": False, "error": str(exc)}, 400)
            self._send(status, body, ctype)
        except ValueError as exc:
            status, body, ctype = _json_bytes({"ok": False, "error": str(exc)}, 400)
            self._send(status, body, ctype)
        except OSError as exc:
            status, body, ctype = _json_bytes({"ok": False, "error": str(exc)}, 500)
            self._send(status, body, ctype)

    def _serve_file(self, file_path):
        if not file_path or not os.path.isfile(file_path):
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        ext = os.path.splitext(file_path)[1].lower()
        ctype = CONTENT_TYPES.get(ext, "application/octet-stream")
        with open(file_path, "rb") as handle:
            body = handle.read()
        self._send(200, body, ctype)

    def _serve_demo_stubs(self, path):
        """Lightweight JSON stubs so demo pages do not 404 on optional fetches."""
        if path == "/album":
            status, body, ctype = _json_bytes({"tracks": []})
            self._send(status, body, ctype)
            return True
        if path == "/now.json":
            status, body, ctype = _json_bytes({
                "playing": True,
                "items": [{"title": "Sample Track", "duration": 180000, "position": 20000}],
            })
            self._send(status, body, ctype)
            return True
        if path == "/stats":
            status, body, ctype = _json_bytes({"day": "", "demo": True})
            self._send(status, body, ctype)
            return True
        if path == "/events":
            # One hello then close. Demo pages skip EventSource; this is a quiet stub.
            payload = (
                "data: {\"type\":\"hello\",\"text\":\"Config GUI preview\",\"maxLines\":50}\n\n"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
            return True
        return False

    def _handle_read(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path in ("/", "/config-ui", "/config-ui/"):
                path = "/config-ui/index.html"
            if path == "/api/config":
                status, body, ctype = _json_bytes(current_config())
                self._send(status, body, ctype)
                return
            if path == "/api/example":
                status, body, ctype = _json_bytes(example_config())
                self._send(status, body, ctype)
                return
            if path == "/api/streamerbot-pack":
                pack = streamerbot_pack.build_pack(current_config())
                status, body, ctype = _json_bytes({"ok": True, **pack})
                self._send(status, body, ctype)
                return
            if path == "/api/deploy-local":
                status, body, ctype = _json_bytes(deploy_local_payload())
                self._send(status, body, ctype)
                return
            if path == "/api/export":
                status, body, ctype = _json_bytes(
                    {
                        "ok": True,
                        "modes": list(kit_export.MODES),
                        "defaultParent": kit_export.default_parent(ROOT),
                    }
                )
                self._send(status, body, ctype)
                return
            if self._serve_demo_stubs(path):
                return

            mapped = DEMO_FILES.get(path)
            if mapped:
                folder, name = mapped
                self._serve_file(_safe_join(folder, name))
                return

            if path.startswith("/config-ui/"):
                relative = path[len("/config-ui/") :]
                file_path = _safe_join(UI_DIR, relative or "index.html")
            elif path.startswith("/alerts/"):
                file_path = _safe_join(ALERTS_DIR, path[len("/alerts/") :])
            else:
                file_path = _safe_join(ROOT, path)

            self._serve_file(file_path)
        except OSError as exc:
            self._send(500, str(exc).encode("utf-8"), "text/plain; charset=utf-8")


def pick_port():
    for _ in range(40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        if port not in AVOID_PORTS:
            return port
    raise SystemExit("Could not find a free loopback port")


def main():
    if not os.path.isdir(UI_DIR):
        raise SystemExit("Missing config-ui folder next to config_gui.py")

    if not os.path.isfile(bundle_config.CONFIG_PATH):
        save_config(example_config())
    else:
        bundle_config.write_brand_js()

    port = pick_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = "http://127.0.0.1:%s/config-ui/" % port
    print("Quality Stream Kit config GUI")
    print("Open %s" % url)
    print("Close this window to stop.")
    threading.Timer(0.35, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
