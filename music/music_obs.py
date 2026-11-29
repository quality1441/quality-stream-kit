"""OBS script. LoFi and High Intensity.

Starts both paused. Ctrl+Shift+Right and Ctrl+Shift+Left move only the
playlist that is playing. The track name comes from that VLC source.
"""

import ctypes
import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

import obspython as obs

SOURCES = ("LoFi", "High Intensity")
LABEL = "Now Playing"
# Full canvas width, one line at the bottom edge.
# OBS_ALIGN_LEFT | OBS_ALIGN_BOTTOM, so this point is the bottom-left corner.
LABEL_ALIGN = 9
PAGE = "http://127.0.0.1:8767/now-playing.html"
PORT = 8767
AUDIO_EXT = (
    ".wav",
    ".mp3",
    ".flac",
    ".ogg",
    ".m4a",
    ".aac",
    ".opus",
    ".wma",
    ".aiff",
    ".aif",
)

hk_next = obs.OBS_INVALID_HOTKEY_ID
hk_prev = obs.OBS_INVALID_HOTKEY_ID
pause_left = 0
last_name = ""
last_title = ""
warned_name = False
empty_polls = 0
placed = False
retiring_label = False
_state_lock = threading.Lock()
_state = {"playing": False, "items": []}
_httpd = None


def script_description():
    return (
        "Keeps LoFi and High Intensity paused when OBS opens. "
        "Ctrl+Shift+Right and Ctrl+Shift+Left change the track on the playlist that is playing. "
        "A one-line bar spans the bottom of the canvas. "
        "It reads Now Playing and the track name, and fills across as the song plays. "
        "Each new track uses the next theme color."
    )


def _apply_config():
    global SOURCES, PORT, PAGE
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if root not in sys.path:
            sys.path.insert(0, root)
        import bundle_config
        cfg = bundle_config.load()
        SOURCES = tuple(cfg["musicSources"])
        PORT = cfg["ports"]["music"]
        PAGE = "http://127.0.0.1:%s/now-playing.html" % PORT
    except Exception:
        return


def script_load(settings):
    global hk_next, hk_prev, pause_left, placed
    _apply_config()
    hk_next = obs.obs_hotkey_register_frontend(
        "qaulity_music_next",
        "QAULITY music: next track on the playlist that is playing",
        on_next,
    )
    hk_prev = obs.obs_hotkey_register_frontend(
        "qaulity_music_prev",
        "QAULITY music: previous track on the playlist that is playing",
        on_prev,
    )
    _load_hotkey(settings, "next_hotkey", hk_next, "OBS_KEY_RIGHT")
    _load_hotkey(settings, "prev_hotkey", hk_prev, "OBS_KEY_LEFT")
    _clear_playlist_hotkeys()
    placed = False
    _start_server()
    obs.obs_frontend_add_event_callback(_on_frontend)
    try:
        _ensure_label()
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Now Playing was not added: %s" % exc)
    obs.timer_add(_refresh_title, 500)
    obs.script_log(
        obs.LOG_INFO,
        "Music: LoFi and High Intensity pause at launch. "
        "Ctrl+Shift+Right and Ctrl+Shift+Left move only the one that is playing.",
    )


def _on_frontend(event):
    global pause_left, placed
    if event in (obs.OBS_FRONTEND_EVENT_EXIT, obs.OBS_FRONTEND_EVENT_SCRIPTING_SHUTDOWN):
        obs.timer_remove(_startup_pause)
        obs.timer_remove(_refresh_title)
        obs.timer_remove(_retry_label)
        return
    if event != obs.OBS_FRONTEND_EVENT_FINISHED_LOADING:
        return
    placed = False
    try:
        _ensure_label()
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Now Playing was not added: %s" % exc)
    pause_left = 6
    obs.timer_remove(_startup_pause)
    obs.timer_add(_startup_pause, 400)


def script_unload():
    global hk_next, hk_prev
    obs.timer_remove(_startup_pause)
    obs.timer_remove(_refresh_title)
    obs.timer_remove(_retry_label)
    _stop_server()
    obs.obs_frontend_remove_event_callback(_on_frontend)
    if hk_next != obs.OBS_INVALID_HOTKEY_ID:
        obs.obs_hotkey_unregister(hk_next)
        hk_next = obs.OBS_INVALID_HOTKEY_ID
    if hk_prev != obs.OBS_INVALID_HOTKEY_ID:
        obs.obs_hotkey_unregister(hk_prev)
        hk_prev = obs.OBS_INVALID_HOTKEY_ID


def script_save(settings):
    _save_hotkey(settings, "next_hotkey", hk_next)
    _save_hotkey(settings, "prev_hotkey", hk_prev)


def on_next(pressed):
    if pressed:
        _step(True)


def on_prev(pressed):
    if pressed:
        _step(False)


def _bind_default(hotkey_id, key_name):
    arr = obs.obs_data_array_create()
    item = obs.obs_data_create()
    obs.obs_data_set_string(item, "key", key_name)
    obs.obs_data_set_bool(item, "shift", True)
    obs.obs_data_set_bool(item, "control", True)
    obs.obs_data_set_bool(item, "alt", False)
    obs.obs_data_set_bool(item, "command", False)
    obs.obs_data_array_push_back(arr, item)
    obs.obs_data_release(item)
    obs.obs_hotkey_load(hotkey_id, arr)
    obs.obs_data_array_release(arr)


def _load_hotkey(settings, key, hotkey_id, default_key):
    if settings is None or not obs.obs_data_has_user_value(settings, key):
        _bind_default(hotkey_id, default_key)
        return
    arr = obs.obs_data_get_array(settings, key)
    if arr is not None:
        obs.obs_hotkey_load(hotkey_id, arr)
        obs.obs_data_array_release(arr)


def _save_hotkey(settings, key, hotkey_id):
    if hotkey_id == obs.OBS_INVALID_HOTKEY_ID:
        return
    arr = obs.obs_hotkey_save(hotkey_id)
    obs.obs_data_set_array(settings, key, arr)
    obs.obs_data_array_release(arr)


_libobs = None
_HOTKEY_FN = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p)
_SCENE_FN = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)


def _lib():
    global _libobs
    if _libobs is not None:
        return _libobs
    lib = ctypes.CDLL("obs.dll")
    lib.obs_enum_hotkeys.argtypes = [_HOTKEY_FN, ctypes.c_void_p]
    lib.obs_enum_hotkeys.restype = None
    lib.obs_hotkey_get_name.argtypes = [ctypes.c_void_p]
    lib.obs_hotkey_get_name.restype = ctypes.c_char_p
    lib.obs_hotkey_load.argtypes = [ctypes.c_size_t, ctypes.c_void_p]
    lib.obs_hotkey_load.restype = None
    lib.obs_enum_scenes.argtypes = [_SCENE_FN, ctypes.c_void_p]
    lib.obs_enum_scenes.restype = None
    lib.obs_source_get_name.argtypes = [ctypes.c_void_p]
    lib.obs_source_get_name.restype = ctypes.c_char_p
    _libobs = lib
    return lib


def _raw(obj):
    this = getattr(obj, "this", obj)
    return ctypes.c_void_p(int(this))


def _clear_playlist_hotkeys():
    ids = []

    def take(data, hid, hotkey):
        raw = _lib().obs_hotkey_get_name(hotkey)
        if raw:
            name = raw.decode("utf-8", "replace")
            if name in ("VLCSource.PlaylistNext", "VLCSource.PlaylistPrev"):
                ids.append(hid)
        return True

    try:
        callback = _HOTKEY_FN(take)
        _lib().obs_enum_hotkeys(callback, None)
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Could not list music hotkeys: %s" % exc)
        return
    if not ids:
        return
    empty = obs.obs_data_array_create()
    for hid in ids:
        _lib().obs_hotkey_load(hid, _raw(empty))
    obs.obs_data_array_release(empty)
    obs.script_log(
        obs.LOG_INFO,
        "Cleared the old playlist next and previous keys so only the playing playlist moves.",
    )


def _with_source(name, fn):
    source = obs.obs_get_source_by_name(name)
    if source is None:
        return None
    try:
        return fn(source)
    finally:
        obs.obs_source_release(source)


def _startup_pause():
    global pause_left
    if pause_left <= 0:
        obs.timer_remove(_startup_pause)
        return
    pause_left -= 1
    for name in SOURCES:
        def pause(source):
            state = obs.obs_source_media_get_state(source)
            if state in (
                obs.OBS_MEDIA_STATE_PLAYING,
                obs.OBS_MEDIA_STATE_OPENING,
                obs.OBS_MEDIA_STATE_BUFFERING,
            ):
                obs.obs_source_media_play_pause(source, True)
        _with_source(name, pause)
    if pause_left <= 0:
        obs.timer_remove(_startup_pause)
        obs.obs_frontend_save()


def _step(forward):
    for name in SOURCES:
        def go(source, forward=forward):
            if obs.obs_source_media_get_state(source) != obs.OBS_MEDIA_STATE_PLAYING:
                return
            if forward:
                obs.obs_source_media_next(source)
            else:
                obs.obs_source_media_previous(source)
        _with_source(name, go)


def _media_tag(source, tag):
    handler = obs.obs_source_get_proc_handler(source)
    data = obs.calldata_create()
    obs.calldata_set_string(data, "tag_id", tag)
    obs.proc_handler_call(handler, "get_metadata", data)
    value = obs.calldata_string(data, "tag_data") or ""
    obs.calldata_destroy(data)
    return value.strip()


def _strip_index(name):
    return re.sub(r"^\d+\.\s+", "", name).strip()


def _file_name(raw):
    if not raw:
        return ""
    path = raw
    if "://" in raw:
        parsed = urlparse(raw)
        path = unquote(parsed.path or "")
        if len(path) > 3 and path[0] == "/" and path[2] == ":":
            path = path[1:]
    path = path.replace("\\", "/")
    base = os.path.basename(path)
    ext = os.path.splitext(base)[1].lower()
    if ext not in AUDIO_EXT:
        return ""
    return _strip_index(os.path.splitext(base)[0])


def _track_name(source):
    title = _media_tag(source, "title")
    url = _media_tag(source, "url")
    from_file = _file_name(url) or _file_name(title)
    if title and "://" not in title and "/" not in title and "\\" not in title:
        ext = os.path.splitext(title)[1].lower()
        if ext in AUDIO_EXT:
            return _file_name(title) or from_file
        if not ext or " " in ext or len(ext) > 5:
            cleaned = _strip_index(title)
            if cleaned:
                return cleaned
    return from_file


def _publish(items):
    global _state
    with _state_lock:
        _state = {"playing": bool(items), "items": items}


def _page_file():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "now-playing.html")


def _font_file():
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Anton-Regular.ttf"))


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read(self, path, content_type):
        try:
            with open(path, "rb") as handle:
                body = handle.read()
        except OSError:
            self.send_error(404)
            return
        self._send(body, content_type)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/now.json":
            with _state_lock:
                body = json.dumps(_state).encode("utf-8")
            self._send(body, "application/json")
            return
        if path == "/anton.ttf":
            self._read(_font_file(), "font/ttf")
            return
        if path in ("/", "/now-playing.html"):
            self._read(_page_file(), "text/html; charset=utf-8")
            return
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if path == "/config.js":
            self._read(os.path.join(root, "config.js"), "text/javascript; charset=utf-8")
            return
        if path == "/layouts/theme.js":
            self._read(os.path.join(root, "layouts", "theme.js"), "text/javascript; charset=utf-8")
            return
        self.send_error(404)


class _Server(ThreadingHTTPServer):
    allow_reuse_address = True


def _start_server():
    global _httpd
    if _httpd is not None:
        return
    try:
        httpd = _Server(("127.0.0.1", PORT), _Handler)
    except OSError as exc:
        obs.script_log(obs.LOG_WARNING, "Now Playing page did not start: %s" % exc)
        return
    httpd.daemon_threads = True
    thread = threading.Thread(target=httpd.serve_forever, name="qaulity-now-playing", daemon=True)
    thread.start()
    _httpd = httpd
    page = _page_file()
    if os.path.isfile(page):
        obs.script_log(obs.LOG_INFO, "Now Playing page is %s" % page)
    else:
        obs.script_log(obs.LOG_WARNING, "Now Playing page was not found at %s" % page)


def _stop_server():
    global _httpd
    httpd = _httpd
    _httpd = None
    if httpd is None:
        return
    httpd.shutdown()
    httpd.server_close()


def _track_line(source):
    title = _track_name(source)
    if not title:
        return None
    position = obs.obs_source_media_get_time(source)
    duration = obs.obs_source_media_get_duration(source) or 0
    if position is None or position < 0:
        position = 0
    return {
        "title": title,
        "position": int(position),
        "duration": int(duration),
    }


def _refresh_title():
    global last_name, last_title, warned_name, empty_polls
    playing = []
    missing = False
    for name in SOURCES:
        def check(source, name=name):
            nonlocal missing
            state = obs.obs_source_media_get_state(source)
            if state != obs.OBS_MEDIA_STATE_PLAYING:
                return
            item = _track_line(source)
            if item is None:
                missing = True
            else:
                playing.append(item)
        _with_source(name, check)
    if not playing and not missing:
        empty_polls = 0
        if last_name:
            last_name = ""
            last_title = ""
            _publish([])
        return
    if playing:
        empty_polls = 0
        warned_name = False
        title_key = "  ".join(item["title"] for item in playing)
        if title_key != last_name:
            last_name = title_key
            if title_key != last_title:
                last_title = title_key
                obs.script_log(obs.LOG_INFO, "Now playing: %s" % title_key)
        _publish(playing)
        return
    empty_polls += 1
    if empty_polls >= 6 and not warned_name:
        warned_name = True
        obs.script_log(
            obs.LOG_WARNING,
            "The playing playlist did not report a track name.",
        )


def _canvas():
    try:
        info = obs.obs_video_info()
        if obs.obs_get_video_info(info):
            width = int(info.base_width or 0)
            height = int(info.base_height or 0)
            if width > 0 and height > 0:
                return width, height
    except Exception:
        pass
    return 2560, 1440


def _bar_size():
    width, height = _canvas()
    bar_h = max(32, int(round(42 * height / 1440.0)))
    return width, bar_h, float(height)


def _make_label():
    width, bar_h, _canvas_h = _bar_size()
    settings = obs.obs_data_create()
    obs.obs_data_set_string(settings, "url", PAGE)
    obs.obs_data_set_int(settings, "width", width)
    obs.obs_data_set_int(settings, "height", bar_h)
    obs.obs_data_set_bool(settings, "shutdown", False)
    obs.obs_data_set_bool(settings, "restart_when_active", False)
    obs.obs_data_set_int(settings, "webpage_control_level", 2)
    obs.obs_data_set_string(
        settings,
        "css",
        "body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }",
    )
    source = obs.obs_source_create("browser_source", LABEL, settings, None)
    obs.obs_data_release(settings)
    return source


def _retry_label():
    _ensure_label()
    if placed or not retiring_label:
        obs.timer_remove(_retry_label)


def _fit_label(source):
    width, bar_h, _canvas_h = _bar_size()
    settings = obs.obs_source_get_settings(source)
    obs.obs_data_set_string(settings, "url", PAGE)
    obs.obs_data_set_int(settings, "width", width)
    obs.obs_data_set_int(settings, "height", bar_h)
    obs.obs_data_set_bool(settings, "shutdown", False)
    obs.obs_data_set_string(
        settings,
        "css",
        "body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }",
    )
    obs.obs_source_update(source, settings)
    obs.obs_data_release(settings)
    try:
        handler = obs.obs_source_get_proc_handler(source)
        data = obs.calldata_create()
        obs.proc_handler_call(handler, "refresh", data)
        obs.calldata_destroy(data)
    except Exception:
        return


def _place_item(item):
    _width, _bar_h, canvas_h = _bar_size()
    pos = obs.vec2()
    pos.x = 0.0
    pos.y = canvas_h
    obs.obs_sceneitem_set_alignment(item, LABEL_ALIGN)
    obs.obs_sceneitem_set_pos(item, pos)
    obs.obs_sceneitem_set_order(item, obs.OBS_ORDER_MOVE_TOP)


def _scene_has(scene, *names):
    for name in names:
        item = obs.obs_scene_find_source(scene, name)
        if item is not None:
            return True
    return False


def _detach_old_label():
    scene_names = []

    def take_scene(data, source):
        raw = _lib().obs_source_get_name(source)
        if raw:
            scene_names.append(raw.decode("utf-8", "replace"))
        return True

    try:
        callback = _SCENE_FN(take_scene)
        _lib().obs_enum_scenes(callback, None)
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Could not list scenes: %s" % exc)
        return
    for scene_name in scene_names:
        scene_source = obs.obs_get_source_by_name(scene_name)
        if scene_source is None:
            continue
        scene = obs.obs_scene_from_source(scene_source)
        if scene is not None:
            item = obs.obs_scene_find_source(scene, LABEL)
            if item is not None:
                obs.obs_sceneitem_remove(item)
        obs.obs_source_release(scene_source)


def _music_targets():
    """Return (enabled, kit_allowed_names, kit_all_names).

    kit_allowed_names / kit_all_names are None when config could not be read
    (legacy: only scenes that already have a music VLC source).
    """
    try:
        import bundle_config

        cfg = bundle_config.load()
        if cfg.get("musicEnabled") is False:
            return False, set(), set(bundle_config.SCENE_NAME_BY_KEY.values())
        scenes = cfg.get("scenes") if isinstance(cfg.get("scenes"), dict) else {}
        layout_music = (
            cfg.get("layoutMusic") if isinstance(cfg.get("layoutMusic"), dict) else {}
        )
        kit_all = set()
        allowed = set()
        for key, name in bundle_config.SCENE_NAME_BY_KEY.items():
            if key == "alertsScene":
                continue
            kit_all.add(name)
            if scenes.get(key, True) is False:
                continue
            if layout_music.get(key, True) is False:
                continue
            allowed.add(name)
        return True, allowed, kit_all
    except Exception:
        return True, None, None


def _ensure_label():
    global placed, retiring_label, last_name, last_title
    if placed:
        return
    music_enabled, kit_allowed, kit_all = _music_targets()
    if not music_enabled:
        placed = True
        return
    label = obs.obs_get_source_by_name(LABEL)
    if label is not None and not (obs.obs_source_get_id(label) or "").startswith("browser"):
        _detach_old_label()
        if not obs.obs_source_removed(label):
            obs.obs_source_remove(label)
        obs.obs_source_release(label)
        if not retiring_label:
            retiring_label = True
            obs.script_log(
                obs.LOG_INFO,
                "Replacing Now Playing with the full-width progress bar.",
            )
            obs.timer_add(_retry_label, 400)
        return
    if label is None:
        label = _make_label()
        last_name = ""
        last_title = ""
    retiring_label = False
    if label is None:
        obs.script_log(obs.LOG_WARNING, "Could not create the Now Playing text.")
        return
    _fit_label(label)
    scene_names = []

    def take_scene(data, source):
        raw = _lib().obs_source_get_name(source)
        if raw:
            scene_names.append(raw.decode("utf-8", "replace"))
        return True

    callback = _SCENE_FN(take_scene)
    _lib().obs_enum_scenes(callback, None)
    added = 0
    for scene_name in scene_names:
        scene_source = obs.obs_get_source_by_name(scene_name)
        if scene_source is None:
            continue
        scene = obs.obs_scene_from_source(scene_source)
        want = False
        if kit_allowed is not None and kit_all is not None:
            if scene_name in kit_allowed:
                want = True
            elif scene_name in kit_all:
                want = False
            elif _scene_has(scene, "LoFi", "High Intensity", "MusicGroup"):
                want = True
        elif _scene_has(scene, "LoFi", "High Intensity", "MusicGroup"):
            want = True
        if scene is not None and want:
            item = obs.obs_scene_find_source(scene, LABEL)
            if item is None:
                item = obs.obs_scene_add(scene, label)
                if item is not None:
                    added += 1
            if item is not None:
                _place_item(item)
        obs.obs_source_release(scene_source)
    obs.obs_source_release(label)
    if scene_names:
        placed = True
    if added:
        obs.script_log(
            obs.LOG_INFO,
            "Now Playing is on %d scenes, one line across the bottom." % added,
        )
