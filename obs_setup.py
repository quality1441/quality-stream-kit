"""OBS setup helpers for the config GUI.

Create/update starter scenes over OBS WebSocket (OBS must be open).
Create/update qaulity_obs.py in the scene collection scripts list (OBS must be closed).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import time
import uuid
from typing import Any

BASE_W = 2560.0
BASE_H = 1440.0
CHAT_X = 2004.0
CHAT_Y = 120.0
CHAT_W = 492
CHAT_H = 1248
ALERT_SCENE = "Alerts Scene"
ALERT_SOURCE = "Alerts"
REWARD_ALERT_SOURCE = "RewardAlerts"
LEGACY_REWARD_ALERT_SOURCE = "RewardAlerts-BrowserSource"
MUSIC_SOURCE = "Now Playing"
# OBS_ALIGN_LEFT | OBS_ALIGN_BOTTOM (bottom-left of the bar at canvas bottom).
MUSIC_ALIGN = 9
CSS = "body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }"

SCENES = (
    ("Just Chatting", "just-chatting.html", "Just Chatting layout", "justChatting"),
    ("Be Right Back", "brb.html", "Be Right Back layout", "brb"),
    ("Starting Soon", "starting-soon.html", "Starting Soon layout", "startingSoon"),
    ("Stream Ending", "stream-ending.html", "Stream Ending layout", "streamEnding"),
)

OLD_PACK_SCRIPTS = ("chat_obs.py", "alerts_obs.py", "music_obs.py")
SCRIPT_NAME = "qaulity_obs.py"


class ObsSetupError(ValueError):
    """User-facing setup failure."""


def load_deploy_local(root: str) -> dict[str, Any]:
    path = os.path.join(root, "deploy.local.json")
    if not os.path.isfile(path):
        raise ObsSetupError(
            "Missing deploy.local.json. Copy deploy.local.example.json and set destination."
        )
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ObsSetupError("deploy.local.json must be a JSON object")
    return data


def save_deploy_local(root: str, data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ObsSetupError("deploy.local.json must be a JSON object")
    path = os.path.join(root, "deploy.local.json")
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, path)
    return data


def resolve_destination(root: str, deploy: dict[str, Any] | None = None) -> str:
    data = deploy if deploy is not None else load_deploy_local(root)
    destination = str(data.get("destination") or "").strip()
    if not destination:
        raise ObsSetupError("deploy.local.json needs a destination folder.")
    return os.path.abspath(destination)


def deploy_destination(root: str, deploy: dict[str, Any] | None = None) -> str:
    destination = resolve_destination(root, deploy)
    if not os.path.isdir(destination):
        raise ObsSetupError(
            "Deploy destination does not exist: %s. Use Browse to pick a folder, then Run deploy."
            % destination
        )
    script_path = os.path.join(destination, SCRIPT_NAME)
    if not os.path.isfile(script_path):
        raise ObsSetupError(
            "No pack at %s (missing %s). Set the destination, Run deploy, then try again."
            % (destination, SCRIPT_NAME)
        )
    return destination


def ensure_deployed(root: str, deploy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return destination info; copy the pack first when qaulity_obs.py is missing."""
    data = deploy if deploy is not None else load_deploy_local(root)
    destination = resolve_destination(root, data)
    script_path = os.path.join(destination, SCRIPT_NAME)
    if os.path.isfile(script_path):
        return {
            "destination": os.path.abspath(destination),
            "scriptPath": script_path.replace("\\", "/"),
            "deployed": False,
        }
    result = deploy_pack(root, data)
    return {
        "destination": os.path.abspath(destination),
        "scriptPath": result.get("scriptPath") or script_path.replace("\\", "/"),
        "deployed": True,
        "copied": result.get("copied"),
        "configCreated": result.get("configCreated"),
    }


def browse_directory(initial: str = "") -> str:
    """Open a native folder picker. Returns the chosen path, or empty if cancelled."""
    if os.name != "nt":
        raise ObsSetupError("Folder browse is only available on Windows.")
    start = ""
    candidate = str(initial or "").strip()
    if candidate:
        candidate = os.path.abspath(candidate)
        if os.path.isdir(candidate):
            start = candidate
        else:
            parent = os.path.dirname(candidate)
            if parent and os.path.isdir(parent):
                start = parent
    # STA apartment is required for WinForms dialogs from this process.
    lines = [
        "Add-Type -AssemblyName System.Windows.Forms",
        "$dialog = New-Object System.Windows.Forms.FolderBrowserDialog",
        "$dialog.Description = 'Choose the Quality Stream Kit deploy destination'",
        "$dialog.ShowNewFolderButton = $true",
    ]
    if start:
        lines.append(
            "$dialog.SelectedPath = '%s'" % start.replace("'", "''").replace("`", "``")
        )
    lines.extend(
        [
            "$result = $dialog.ShowDialog()",
            "if ($result -ne [System.Windows.Forms.DialogResult]::OK) { exit 1 }",
            "[Console]::Out.Write($dialog.SelectedPath)",
        ]
    )
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-STA", "-Command", "; ".join(lines)],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    if completed.returncode != 0:
        return ""
    return (completed.stdout or "").strip()



# OBS destination only needs the runtime surface. Config GUI, docs, and tests stay in the pack folder.
_DEPLOY_ROOT_FILES = frozenset(
    {
        "qaulity_obs.py",
        "bundle_config.py",
        "scenes.py",
    }
)
_DEPLOY_DIRS = frozenset({"layouts", "chat", "music", "alerts", "fonts"})
_DEPLOY_SKIP_NAMES = frozenset({"__pycache__", ".git", "stats"})
_DEPLOY_SKIP_FILES = frozenset({"config.json", "deploy.local.json", "chat-config.json"})


def _deploy_should_copy(relative: str) -> bool:
    rel = relative.replace("\\", "/").lstrip("/")
    if not rel or rel in _DEPLOY_SKIP_FILES:
        return False
    base = os.path.basename(rel)
    if base in _DEPLOY_SKIP_FILES or base.endswith(".pyc"):
        return False
    if base.startswith("test_") and base.endswith(".py"):
        return False
    if base.lower() == "readme.md":
        return False
    parts = rel.split("/")
    if any(part in _DEPLOY_SKIP_NAMES for part in parts):
        return False
    if len(parts) == 1:
        return rel in _DEPLOY_ROOT_FILES
    return parts[0] in _DEPLOY_DIRS


def deploy_pack(root: str, deploy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Copy OBS runtime files into deploy.local.json destination (same rules as deploy.ps1)."""
    import bundle_config

    root = os.path.abspath(root)
    data = deploy if deploy is not None else load_deploy_local(root)
    destination = resolve_destination(root, data)
    os.makedirs(destination, exist_ok=True)
    copied = 0
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        if rel_dir == ".":
            rel_dir = ""
        keep = []
        for name in list(dirnames):
            candidate = "%s/%s" % (rel_dir, name) if rel_dir else name
            candidate = candidate.replace("\\", "/")
            top = candidate.split("/", 1)[0]
            if name in _DEPLOY_SKIP_NAMES:
                continue
            if rel_dir == "":
                if name not in _DEPLOY_DIRS:
                    continue
            elif top not in _DEPLOY_DIRS:
                continue
            keep.append(name)
        dirnames[:] = keep
        for name in filenames:
            relative = "%s/%s" % (rel_dir, name) if rel_dir else name
            relative = relative.replace("\\", "/")
            if not _deploy_should_copy(relative):
                continue
            source = os.path.join(dirpath, name)
            target = os.path.join(destination, relative.replace("/", os.sep))
            parent = os.path.dirname(target)
            if parent:
                os.makedirs(parent, exist_ok=True)
            shutil.copy2(source, target)
            copied += 1

    dest_config = os.path.join(destination, "config.json")
    config_created = False
    if not os.path.isfile(dest_config):
        example = os.path.join(root, "config.example.json")
        if not os.path.isfile(example):
            raise ObsSetupError("Missing config.example.json; cannot seed destination config.")
        shutil.copy2(example, dest_config)
        config_created = True

    with open(dest_config, encoding="utf-8") as handle:
        raw = json.load(handle)
    cfg = bundle_config.normalize(raw if isinstance(raw, dict) else {})
    brand_path = os.path.join(destination, "config.js")
    payload = {
        "channelName": cfg["channelName"],
        "channelMark": cfg["channelMark"],
        "tagline": cfg["tagline"],
        "theme": cfg["theme"],
        "layoutChat": cfg["layoutChat"],
        "layoutGame": cfg["layoutGame"],
        "alertsEnabled": cfg.get("alertsEnabled", True),
        "momentsEnabled": cfg.get("momentsEnabled", True),
        "perks": cfg["perks"],
        "credits": cfg["credits"],
        "alerts": cfg["alerts"],
        "rewardAlerts": cfg["rewardAlerts"],
        "messageLife": cfg["messageLife"],
        "messageFade": cfg["messageFade"],
    }
    text = "window.QAULITY_CONFIG = %s;\n" % json.dumps(payload, ensure_ascii=False)
    with open(brand_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)

    return {
        "ok": True,
        "destination": destination.replace("\\", "/"),
        "copied": copied,
        "configCreated": config_created,
        "scriptPath": os.path.join(destination, SCRIPT_NAME).replace("\\", "/"),
    }


def websocket_settings(deploy: dict[str, Any]) -> dict[str, Any]:
    raw = deploy.get("obsWebsocket") if isinstance(deploy.get("obsWebsocket"), dict) else {}
    host = str(raw.get("host") or "127.0.0.1").strip() or "127.0.0.1"
    try:
        port = int(raw.get("port") or 4455)
    except (TypeError, ValueError):
        port = 4455
    if port < 1 or port > 65535:
        port = 4455
    password = raw.get("password")
    if password is None:
        password = ""
    return {
        "host": host,
        "port": port,
        "password": str(password),
    }


def merge_deploy_websocket(deploy: dict[str, Any], patch: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(deploy)
    if not isinstance(patch, dict):
        return out
    current = websocket_settings(out)
    if "host" in patch and patch.get("host") is not None:
        current["host"] = str(patch.get("host") or "127.0.0.1").strip() or "127.0.0.1"
    if "port" in patch and patch.get("port") is not None:
        try:
            current["port"] = int(patch.get("port"))
        except (TypeError, ValueError) as exc:
            raise ObsSetupError("WebSocket port must be a number") from exc
    if "password" in patch and patch.get("password") is not None:
        current["password"] = str(patch.get("password"))
    out["obsWebsocket"] = current
    return out


def obs_appdata() -> str:
    appdata = os.environ.get("APPDATA") or ""
    path = os.path.join(appdata, "obs-studio")
    if not os.path.isdir(path):
        raise ObsSetupError("OBS AppData folder not found (%s)." % path)
    return path


def _ini_value(path: str, key: str) -> str | None:
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if line.startswith("%s=" % key):
                return line.split("=", 1)[1].strip()
    return None


def scene_collection_path() -> str:
    root = obs_appdata()
    name = (
        _ini_value(os.path.join(root, "user.ini"), "SceneCollectionFile")
        or _ini_value(os.path.join(root, "global.ini"), "SceneCollectionFile")
        or "Untitled"
    )
    if name.lower().endswith(".json"):
        filename = name
    else:
        filename = name + ".json"
    path = os.path.join(root, "basic", "scenes", filename)
    if not os.path.isfile(path):
        raise ObsSetupError("Scene collection not found: %s" % path)
    return path


_OBS_PROCESS_NAMES = frozenset({"obs64.exe", "obs32.exe", "obs.exe"})
_OBS_RUNNING_CACHE: tuple[float, bool] | None = None
_OBS_RUNNING_TTL_SEC = 1.5


def _obs_is_running_toolhelp() -> bool | None:
    """Fast Windows process scan. Returns None if Toolhelp is unavailable."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:
        return None

    th32cs_snapprocess = 0x00000002
    invalid_handle_value = ctypes.c_void_p(-1).value

    class ProcessEntry32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    kernel32 = ctypes.windll.kernel32
    snapshot = kernel32.CreateToolhelp32Snapshot(th32cs_snapprocess, 0)
    if snapshot == invalid_handle_value:
        return None
    try:
        entry = ProcessEntry32W()
        entry.dwSize = ctypes.sizeof(ProcessEntry32W)
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return False
        while True:
            if entry.szExeFile.lower() in _OBS_PROCESS_NAMES:
                return True
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                return False
    finally:
        kernel32.CloseHandle(snapshot)


def _obs_is_running_tasklist() -> bool:
    # Prefer filtered queries; a full tasklist dump is much slower on Windows.
    for name in sorted(_OBS_PROCESS_NAMES):
        try:
            completed = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq %s" % name, "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                check=False,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        for line in (completed.stdout or "").splitlines():
            parts = [item.strip().strip('"') for item in line.split(",")]
            if parts and parts[0].lower() == name:
                return True
    return False


def obs_is_running(force: bool = False) -> bool:
    global _OBS_RUNNING_CACHE
    now = time.monotonic()
    if not force and _OBS_RUNNING_CACHE is not None:
        stamped, value = _OBS_RUNNING_CACHE
        if now - stamped < _OBS_RUNNING_TTL_SEC:
            return value
    detected = _obs_is_running_toolhelp()
    if detected is None:
        detected = _obs_is_running_tasklist()
    _OBS_RUNNING_CACHE = (now, bool(detected))
    return bool(detected)



def _norm_path(path: str) -> str:
    return os.path.normcase(os.path.abspath(os.path.normpath(path))).replace("\\", "/")


def _basename_lower(path: str) -> str:
    return os.path.basename(str(path or "")).lower()


def merge_scripts_tool(
    scripts: list[Any],
    script_path: str,
) -> tuple[list[dict[str, Any]], bool]:
    desired = _norm_path(script_path)
    desired_name = os.path.basename(desired).lower()
    music_settings: dict[str, Any] | None = None
    kept: list[dict[str, Any]] = []
    found = False
    changed = False

    for entry in scripts:
        if not isinstance(entry, dict):
            changed = True
            continue
        path = str(entry.get("path") or "")
        base = _basename_lower(path)
        if base in OLD_PACK_SCRIPTS:
            if base == "music_obs.py" and isinstance(entry.get("settings"), dict):
                music_settings = dict(entry.get("settings") or {})
            changed = True
            continue
        if _norm_path(path) == desired or base == desired_name:
            settings = entry.get("settings") if isinstance(entry.get("settings"), dict) else {}
            next_entry = {
                "path": script_path.replace("\\", "/"),
                "settings": dict(settings),
            }
            if _norm_path(path) != desired:
                changed = True
            if not found:
                kept.append(next_entry)
                found = True
            else:
                changed = True
            continue
        kept.append({
            "path": path,
            "settings": entry.get("settings") if isinstance(entry.get("settings"), dict) else {},
        })

    if not found:
        settings = music_settings if music_settings is not None else {}
        kept.append({
            "path": script_path.replace("\\", "/"),
            "settings": dict(settings),
        })
        changed = True
    elif music_settings:
        for entry in kept:
            if _basename_lower(str(entry.get("path") or "")) == desired_name:
                current = entry.get("settings") if isinstance(entry.get("settings"), dict) else {}
                merged = dict(current)
                for key in ("next_hotkey", "prev_hotkey"):
                    if key in music_settings and key not in merged:
                        merged[key] = music_settings[key]
                        changed = True
                entry["settings"] = merged
                break

    return kept, changed


def register_script(root: str, deploy: dict[str, Any] | None = None) -> dict[str, Any]:
    if obs_is_running():
        raise ObsSetupError(
            "OBS is running. Close OBS first, then Create / update script, then open OBS again."
        )
    ensured = ensure_deployed(root, deploy)
    destination = ensured["destination"]
    script_path = os.path.join(destination, SCRIPT_NAME)
    collection = scene_collection_path()
    with open(collection, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ObsSetupError("Scene collection JSON is invalid")
    modules = data.get("modules")
    if not isinstance(modules, dict):
        modules = {}
        data["modules"] = modules
    scripts = modules.get("scripts-tool")
    if not isinstance(scripts, list):
        scripts = []
    merged, changed = merge_scripts_tool(scripts, script_path)
    if changed:
        modules["scripts-tool"] = merged
        text = json.dumps(data, ensure_ascii=False, indent=4) + "\n"
        tmp = collection + ".qaulity.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, collection)
    return {
        "changed": changed,
        "scriptPath": script_path.replace("\\", "/"),
        "collectionPath": collection.replace("\\", "/"),
        "scriptCount": len(merged),
        "deployed": bool(ensured.get("deployed")),
        "copied": ensured.get("copied"),
        "configCreated": ensured.get("configCreated"),
    }


def _ports_from_config(cfg: dict[str, Any]) -> tuple[int, int, int]:
    ports = cfg.get("ports") if isinstance(cfg.get("ports"), dict) else {}
    try:
        chat = int(ports.get("chat") or 8765)
    except (TypeError, ValueError):
        chat = 8765
    try:
        alerts = int(ports.get("alerts") or 8766)
    except (TypeError, ValueError):
        alerts = 8766
    try:
        music = int(ports.get("music") or 8767)
    except (TypeError, ValueError):
        music = 8767
    return chat, alerts, music


class _ObsWs:
    def __init__(self, host: str, port: int, password: str, timeout: float = 8.0):
        self.host = host
        self.port = port
        self.password = password or ""
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buf = bytearray()

    def connect(self) -> None:
        raw = socket.create_connection((self.host, self.port), timeout=self.timeout)
        raw.settimeout(self.timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            "GET / HTTP/1.1\r\n"
            "Host: %s:%s\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n" % (self.host, self.port, key)
        )
        raw.sendall(req.encode("ascii"))
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = raw.recv(4096)
            if not chunk:
                raise ObsSetupError("OBS WebSocket closed during handshake")
            response += chunk
        header = response.split(b"\r\n\r\n", 1)[0].decode("latin1", "replace")
        if "101" not in header.split("\r\n", 1)[0]:
            raw.close()
            raise ObsSetupError(
                "OBS WebSocket handshake failed. Is Tools → WebSocket Server enabled?"
            )
        leftover = response.split(b"\r\n\r\n", 1)[1]
        self.sock = raw
        self._buf = bytearray(leftover)
        hello = self._recv_json()
        if hello.get("op") != 0:
            raise ObsSetupError("Unexpected OBS WebSocket hello")
        identify: dict[str, Any] = {"rpcVersion": 1}
        auth = (hello.get("d") or {}).get("authentication")
        if auth:
            if not self.password:
                raise ObsSetupError(
                    "OBS WebSocket requires a password. Set it under OBS in deploy.local.json."
                )
            secret = base64.b64encode(
                hashlib.sha256((self.password + auth["salt"]).encode("utf-8")).digest()
            ).decode("ascii")
            identify["authentication"] = base64.b64encode(
                hashlib.sha256((secret + auth["challenge"]).encode("utf-8")).digest()
            ).decode("ascii")
        self._send_json({"op": 1, "d": identify})
        identified = self._recv_json()
        if identified.get("op") != 2:
            raise ObsSetupError("OBS WebSocket authentication failed. Check the password.")

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def call(self, request_type: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        request_id = str(uuid.uuid4())
        payload = {
            "op": 6,
            "d": {
                "requestType": request_type,
                "requestId": request_id,
                "requestData": data or {},
            },
        }
        self._send_json(payload)
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            message = self._recv_json()
            if message.get("op") != 7:
                continue
            body = message.get("d") or {}
            if body.get("requestId") != request_id:
                continue
            status = body.get("requestStatus") or {}
            if not status.get("result"):
                code = status.get("code")
                comment = status.get("comment") or "request failed"
                raise ObsSetupError("%s failed (%s): %s" % (request_type, code, comment))
            return body.get("responseData") or {}
        raise ObsSetupError("Timed out waiting for OBS response: %s" % request_type)

    def _send_json(self, obj: dict[str, Any]) -> None:
        if self.sock is None:
            raise ObsSetupError("OBS WebSocket is not connected")
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        header = bytearray()
        header.append(0x81)
        mask_bit = 0x80
        length = len(raw)
        if length < 126:
            header.append(mask_bit | length)
        elif length < 65536:
            header.append(mask_bit | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(mask_bit | 127)
            header.extend(struct.pack("!Q", length))
        mask = os.urandom(4)
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(raw))
        self.sock.sendall(header + masked)

    def _recv_json(self) -> dict[str, Any]:
        opcode, payload = self._recv_frame()
        if opcode == 0x8:
            raise ObsSetupError("OBS WebSocket closed the connection")
        if opcode == 0x9:
            self._send_pong(payload)
            return self._recv_json()
        if opcode != 0x1:
            return self._recv_json()
        return json.loads(payload.decode("utf-8"))

    def _send_pong(self, payload: bytes) -> None:
        if self.sock is None:
            return
        header = bytearray([0x8A, 0x80 | len(payload)])
        mask = os.urandom(4)
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + masked)

    def _recv_exact(self, size: int) -> bytes:
        if self.sock is None:
            raise ObsSetupError("OBS WebSocket is not connected")
        while len(self._buf) < size:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ObsSetupError("OBS WebSocket closed unexpectedly")
            self._buf.extend(chunk)
        out = bytes(self._buf[:size])
        del self._buf[:size]
        return out

    def _recv_frame(self) -> tuple[int, bytes]:
        b1, b2 = self._recv_exact(2)
        opcode = b1 & 0x0F
        masked = (b2 & 0x80) != 0
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else b""
        payload = self._recv_exact(length)
        if masked:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return opcode, payload


def _input_names(client: _ObsWs) -> set[str]:
    data = client.call("GetInputList")
    names = set()
    for item in data.get("inputs") or []:
        name = item.get("inputName")
        if name:
            names.add(str(name))
    return names


def _scene_names(client: _ObsWs) -> set[str]:
    data = client.call("GetSceneList")
    names = set()
    for item in data.get("scenes") or []:
        name = item.get("sceneName")
        if name:
            names.add(str(name))
    return names


def _ensure_browser(
    client: _ObsWs,
    *,
    existing: set[str],
    scene_name: str,
    input_name: str,
    settings: dict[str, Any],
    update_existing: bool = False,
) -> None:
    if input_name in existing:
        if update_existing:
            client.call(
                "SetInputSettings",
                {
                    "inputName": input_name,
                    "inputSettings": settings,
                    "overlay": True,
                },
            )
        return
    client.call(
        "CreateInput",
        {
            "sceneName": scene_name,
            "inputName": input_name,
            "inputKind": "browser_source",
            "inputSettings": settings,
            "sceneItemEnabled": True,
        },
    )
    existing.add(input_name)


def _alerts_browser_settings(alert_port: int) -> dict[str, Any]:
    # Full canvas so fireworks can bloom around the card (card size is CSS from config).
    return {
        "is_local_file": False,
        "url": "http://127.0.0.1:%s/alert.html" % alert_port,
        "width": int(BASE_W),
        "height": int(BASE_H),
        "shutdown": False,
        "restart_when_active": False,
        "webpage_control_level": 0,
        "css": CSS,
    }


def _reward_alerts_browser_settings(chat_port: int) -> dict[str, Any]:
    # Full canvas; card size/position come from rewardAlerts in config.
    return {
        "is_local_file": False,
        "url": "http://127.0.0.1:%s/rewardalert.html" % chat_port,
        "width": int(BASE_W),
        "height": int(BASE_H),
        "shutdown": False,
        "restart_when_active": False,
        "webpage_control_level": 0,
        "css": CSS,
    }


def _place_fullscreen_source(
    client: _ObsWs,
    *,
    scene_name: str,
    source_name: str,
    scale_x: float,
    scale_y: float,
) -> None:
    _ensure_scene_item(
        client,
        scene_name=scene_name,
        source_name=source_name,
        x=0,
        y=0,
        scale_x=scale_x,
        scale_y=scale_y,
    )


def _place_alerts_fullscreen(
    client: _ObsWs,
    *,
    scene_name: str,
    scale_x: float,
    scale_y: float,
) -> None:
    _place_fullscreen_source(
        client,
        scene_name=scene_name,
        source_name=ALERT_SOURCE,
        scale_x=scale_x,
        scale_y=scale_y,
    )


def _place_reward_alerts_fullscreen(
    client: _ObsWs,
    *,
    scene_name: str,
    scale_x: float,
    scale_y: float,
) -> None:
    _place_fullscreen_source(
        client,
        scene_name=scene_name,
        source_name=REWARD_ALERT_SOURCE,
        scale_x=scale_x,
        scale_y=scale_y,
    )


def _sync_fullscreen_browser(
    client: _ObsWs,
    *,
    source_name: str,
    settings: dict[str, Any],
    scale_x: float,
    scale_y: float,
) -> None:
    inputs = _input_names(client)
    if source_name not in inputs:
        return
    client.call(
        "SetInputSettings",
        {
            "inputName": source_name,
            "inputSettings": settings,
            "overlay": True,
        },
    )
    for scene_name in sorted(_scene_names(client)):
        if _scene_item_id(client, scene_name, source_name) is None:
            continue
        _place_fullscreen_source(
            client,
            scene_name=scene_name,
            source_name=source_name,
            scale_x=scale_x,
            scale_y=scale_y,
        )


def _sync_alerts_fullscreen(
    client: _ObsWs,
    *,
    alert_port: int,
    scale_x: float,
    scale_y: float,
) -> None:
    """Resize existing Alerts to full canvas and pin scene items at 0,0."""
    _sync_fullscreen_browser(
        client,
        source_name=ALERT_SOURCE,
        settings=_alerts_browser_settings(alert_port),
        scale_x=scale_x,
        scale_y=scale_y,
    )


def _sync_reward_alerts_fullscreen(
    client: _ObsWs,
    *,
    chat_port: int,
    scale_x: float,
    scale_y: float,
) -> None:
    """Resize RewardAlerts (and legacy name) to full canvas."""
    settings = _reward_alerts_browser_settings(chat_port)
    _sync_fullscreen_browser(
        client,
        source_name=REWARD_ALERT_SOURCE,
        settings=settings,
        scale_x=scale_x,
        scale_y=scale_y,
    )
    _sync_fullscreen_browser(
        client,
        source_name=LEGACY_REWARD_ALERT_SOURCE,
        settings=settings,
        scale_x=scale_x,
        scale_y=scale_y,
    )


def _scene_item_id(client: _ObsWs, scene_name: str, source_name: str) -> int | None:
    data = client.call("GetSceneItemList", {"sceneName": scene_name})
    for item in data.get("sceneItems") or []:
        if str(item.get("sourceName") or "") == source_name:
            try:
                return int(item.get("sceneItemId"))
            except (TypeError, ValueError):
                return None
    return None


def _ensure_scene_item(
    client: _ObsWs,
    *,
    scene_name: str,
    source_name: str,
    x: float,
    y: float,
    scale_x: float,
    scale_y: float,
    alignment: int | None = None,
) -> None:
    item_id = _scene_item_id(client, scene_name, source_name)
    if item_id is None:
        created = client.call(
            "CreateSceneItem",
            {
                "sceneName": scene_name,
                "sourceName": source_name,
                "sceneItemEnabled": True,
            },
        )
        try:
            item_id = int(created.get("sceneItemId"))
        except (TypeError, ValueError) as exc:
            raise ObsSetupError("Could not add %s to %s" % (source_name, scene_name)) from exc
    transform: dict[str, Any] = {
        "positionX": float(x),
        "positionY": float(y),
        "scaleX": float(scale_x),
        "scaleY": float(scale_y),
    }
    if alignment is not None:
        transform["alignment"] = int(alignment)
    client.call(
        "SetSceneItemTransform",
        {
            "sceneName": scene_name,
            "sceneItemId": item_id,
            "sceneItemTransform": transform,
        },
    )


def create_starter_scenes(
    root: str,
    cfg: dict[str, Any],
    deploy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = deploy if deploy is not None else load_deploy_local(root)
    ensured = ensure_deployed(root, data)
    destination = ensured["destination"]
    ws = websocket_settings(data)
    chat_port, alert_port, music_port = _ports_from_config(cfg)
    scene_flags = cfg.get("scenes") if isinstance(cfg.get("scenes"), dict) else {}
    chat_enabled = cfg.get("chatEnabled") is not False
    music_enabled = cfg.get("musicEnabled") is not False
    alerts_enabled = cfg.get("alertsEnabled") is not False
    perks = cfg.get("perks") if isinstance(cfg.get("perks"), dict) else {}
    perks_enabled = perks.get("enabled") is not False
    layout_chat = cfg.get("layoutChat") if isinstance(cfg.get("layoutChat"), dict) else {}
    layout_music = cfg.get("layoutMusic") if isinstance(cfg.get("layoutMusic"), dict) else {}

    client = _ObsWs(ws["host"], ws["port"], ws["password"])
    created: list[str] = []
    skipped: list[str] = []
    try:
        client.connect()
        video = client.call("GetVideoSettings")
        try:
            canvas_w = float(video.get("baseWidth") or BASE_W)
            canvas_h = float(video.get("baseHeight") or BASE_H)
        except (TypeError, ValueError):
            canvas_w, canvas_h = BASE_W, BASE_H
        if canvas_w <= 0 or canvas_h <= 0:
            canvas_w, canvas_h = BASE_W, BASE_H
        scale_x = canvas_w / BASE_W
        scale_y = canvas_h / BASE_H
        music_h = max(32, int(round(42 * canvas_h / 1440.0)))

        scenes = _scene_names(client)
        inputs = _input_names(client)

        for scene_name, filename, layout_name, scene_key in SCENES:
            if scene_flags.get(scene_key, True) is False:
                skipped.append(scene_name)
                continue
            if scene_name in scenes:
                skipped.append(scene_name)
                continue
            client.call("CreateScene", {"sceneName": scene_name})
            scenes.add(scene_name)

            layout_path = os.path.join(destination, "layouts", filename)
            if not os.path.isfile(layout_path):
                raise ObsSetupError("Missing layout file: %s" % layout_path)

            _ensure_browser(
                client,
                existing=inputs,
                scene_name=scene_name,
                input_name=layout_name,
                settings={
                    "is_local_file": True,
                    "local_file": layout_path.replace("\\", "/"),
                    "width": int(BASE_W),
                    "height": int(BASE_H),
                    "shutdown": True,
                    "restart_when_active": True,
                    "webpage_control_level": 0,
                    "css": CSS,
                },
            )
            _ensure_scene_item(
                client,
                scene_name=scene_name,
                source_name=layout_name,
                x=0,
                y=0,
                scale_x=scale_x,
                scale_y=scale_y,
            )

            show_chat = (
                chat_enabled and layout_chat.get(scene_key, True) is not False
            )
            if show_chat:
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name="Chat",
                    settings={
                        "is_local_file": False,
                        "url": "http://127.0.0.1:%s/chat.html" % chat_port,
                        "width": CHAT_W,
                        "height": CHAT_H,
                        "shutdown": False,
                        "restart_when_active": False,
                        "webpage_control_level": 2,
                        "css": CSS,
                    },
                )
                _ensure_scene_item(
                    client,
                    scene_name=scene_name,
                    source_name="Chat",
                    x=CHAT_X * scale_x,
                    y=CHAT_Y * scale_y,
                    scale_x=scale_x,
                    scale_y=scale_y,
                )

            if alerts_enabled:
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name=ALERT_SOURCE,
                    settings=_alerts_browser_settings(alert_port),
                    update_existing=True,
                )
                _place_alerts_fullscreen(
                    client,
                    scene_name=scene_name,
                    scale_x=scale_x,
                    scale_y=scale_y,
                )

            if perks_enabled:
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name=REWARD_ALERT_SOURCE,
                    settings=_reward_alerts_browser_settings(chat_port),
                    update_existing=True,
                )
                _place_reward_alerts_fullscreen(
                    client,
                    scene_name=scene_name,
                    scale_x=scale_x,
                    scale_y=scale_y,
                )

            show_music = (
                music_enabled and layout_music.get(scene_key, True) is not False
            )
            if show_music:
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name=MUSIC_SOURCE,
                    settings={
                        "is_local_file": False,
                        "url": "http://127.0.0.1:%s/now-playing.html" % music_port,
                        "width": int(canvas_w),
                        "height": music_h,
                        "shutdown": False,
                        "restart_when_active": False,
                        "webpage_control_level": 2,
                        "css": CSS,
                    },
                )
                _ensure_scene_item(
                    client,
                    scene_name=scene_name,
                    source_name=MUSIC_SOURCE,
                    x=0,
                    y=canvas_h,
                    scale_x=1.0,
                    scale_y=1.0,
                    alignment=MUSIC_ALIGN,
                )

            if scene_name == "Stream Ending":
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name="Credits",
                    settings={
                        "is_local_file": False,
                        "url": "http://127.0.0.1:%s/endscreen.html" % chat_port,
                        "width": int(BASE_W),
                        "height": int(BASE_H),
                        "shutdown": True,
                        "restart_when_active": True,
                        "webpage_control_level": 0,
                        "css": CSS,
                    },
                )
                _ensure_scene_item(
                    client,
                    scene_name=scene_name,
                    source_name="Credits",
                    x=0,
                    y=0,
                    scale_x=scale_x,
                    scale_y=scale_y,
                )

            created.append(scene_name)

        if not alerts_enabled or scene_flags.get("alertsScene", True) is False:
            skipped.append(ALERT_SCENE)
        elif ALERT_SCENE not in scenes:
            client.call("CreateScene", {"sceneName": ALERT_SCENE})
            scenes.add(ALERT_SCENE)
            _ensure_browser(
                client,
                existing=inputs,
                scene_name=ALERT_SCENE,
                input_name=ALERT_SOURCE,
                settings=_alerts_browser_settings(alert_port),
                update_existing=True,
            )
            _place_alerts_fullscreen(
                client,
                scene_name=ALERT_SCENE,
                scale_x=scale_x,
                scale_y=scale_y,
            )
            created.append(ALERT_SCENE)
        else:
            skipped.append(ALERT_SCENE)

        # Existing installs used a card-sized Alerts source, which clips fireworks.
        if alerts_enabled:
            _sync_alerts_fullscreen(
                client,
                alert_port=alert_port,
                scale_x=scale_x,
                scale_y=scale_y,
            )
        # Add RewardAlerts only when perks are on (create skips existing scene names).
        if perks_enabled:
            scenes = _scene_names(client)
            inputs = _input_names(client)
            for scene_name, _filename, _layout_name, scene_key in SCENES:
                if scene_flags.get(scene_key, True) is False:
                    continue
                if scene_name not in scenes:
                    continue
                _ensure_browser(
                    client,
                    existing=inputs,
                    scene_name=scene_name,
                    input_name=REWARD_ALERT_SOURCE,
                    settings=_reward_alerts_browser_settings(chat_port),
                    update_existing=True,
                )
                _place_reward_alerts_fullscreen(
                    client,
                    scene_name=scene_name,
                    scale_x=scale_x,
                    scale_y=scale_y,
                )
            _sync_reward_alerts_fullscreen(
                client,
                chat_port=chat_port,
                scale_x=scale_x,
                scale_y=scale_y,
            )
    finally:
        client.close()

    return {
        "created": created,
        "skipped": skipped,
        "destination": destination.replace("\\", "/"),
        "deployed": bool(ensured.get("deployed")),
        "copied": ensured.get("copied"),
        "configCreated": ensured.get("configCreated"),
    }
