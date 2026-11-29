"""Add the starter scenes when those names are not already in OBS.

Existing scenes are left alone. Positions are the 2560x1440 layout,
scaled to the current canvas.
"""

import os

import obspython as obs

BASE_W = 2560.0
BASE_H = 1440.0
CHAT_X = 2004.0
CHAT_Y = 120.0
CHAT_W = 492
CHAT_H = 1248
ALERT_W = 540
ALERT_H = 120
ALERT_X = 1010.0
ALERT_Y = 180.0
CSS = "body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }"


def _alert_box():
    width, height, x, y = ALERT_W, ALERT_H, ALERT_X, ALERT_Y
    try:
        import bundle_config
        alerts = bundle_config.load().get("alerts") or {}
        width = int(alerts.get("width") or width)
        height = int(alerts.get("height") or height)
        x = float(alerts.get("x") if alerts.get("x") is not None else x)
        y = float(alerts.get("y") if alerts.get("y") is not None else y)
    except Exception:
        pass
    return width, height, x, y

SCENES = (
    ("Just Chatting", "just-chatting.html", "Just Chatting layout"),
    ("Be Right Back", "brb.html", "Be Right Back layout"),
    ("Starting Soon", "starting-soon.html", "Starting Soon layout"),
    ("Stream Ending", "stream-ending.html", "Stream Ending layout"),
)


def _root():
    return os.path.dirname(os.path.abspath(__file__))


def _scale():
    try:
        info = obs.obs_video_info()
        if not obs.obs_get_video_info(info):
            return 1.0, 1.0
        width = float(info.base_width or BASE_W)
        height = float(info.base_height or BASE_H)
    except Exception:
        return 1.0, 1.0
    if width <= 0 or height <= 0:
        return 1.0, 1.0
    return width / BASE_W, height / BASE_H


def _scene_names():
    names = []
    sources = obs.obs_frontend_get_scenes()
    if not sources:
        return names
    for source in sources:
        names.append(obs.obs_source_get_name(source))
        obs.obs_source_release(source)
    return names


def _browser(name, url, local, width, height, shutdown, refresh, control):
    existing = obs.obs_get_source_by_name(name)
    if existing is not None:
        return existing
    settings = obs.obs_data_create()
    obs.obs_data_set_bool(settings, "is_local_file", bool(local))
    if local:
        obs.obs_data_set_string(settings, "local_file", url)
    else:
        obs.obs_data_set_string(settings, "url", url)
    obs.obs_data_set_int(settings, "width", int(width))
    obs.obs_data_set_int(settings, "height", int(height))
    obs.obs_data_set_bool(settings, "shutdown", bool(shutdown))
    obs.obs_data_set_bool(settings, "restart_when_active", bool(refresh))
    obs.obs_data_set_int(settings, "webpage_control_level", int(control))
    obs.obs_data_set_string(settings, "css", CSS)
    source = obs.obs_source_create("browser_source", name, settings, None)
    obs.obs_data_release(settings)
    return source


def _place(scene, source, x, y, scale_x, scale_y):
    item = obs.obs_scene_add(scene, source)
    if item is None:
        return
    pos = obs.vec2()
    pos.x = x
    pos.y = y
    scale = obs.vec2()
    scale.x = scale_x
    scale.y = scale_y
    obs.obs_sceneitem_set_pos(item, pos)
    obs.obs_sceneitem_set_scale(item, scale)


def _ports():
    chat = 8765
    alerts = 8766
    try:
        import bundle_config
        cfg = bundle_config.load()
        chat = cfg["ports"]["chat"]
        alerts = cfg["ports"]["alerts"]
    except Exception:
        pass
    return chat, alerts


def create(props, prop):
    names = set(_scene_names())
    scale_x, scale_y = _scale()
    chat_port, alert_port = _ports()
    root = _root()
    made = []
    chat = None
    alerts = None
    try:
        for scene_name, filename, layout_name in SCENES:
            if scene_name in names:
                obs.script_log(obs.LOG_INFO, "%s already exists. Left it alone." % scene_name)
                continue
            scene = obs.obs_scene_create(scene_name)
            if scene is None:
                obs.script_log(obs.LOG_WARNING, "Could not create %s." % scene_name)
                continue
            layout = _browser(
                layout_name,
                os.path.join(root, "layouts", filename),
                True,
                int(BASE_W),
                int(BASE_H),
                True,
                True,
                0,
            )
            if chat is None:
                chat = _browser(
                    "Chat",
                    "http://127.0.0.1:%s/chat.html" % chat_port,
                    False,
                    CHAT_W,
                    CHAT_H,
                    False,
                    False,
                    2,
                )
            alert_w, alert_h, alert_x0, alert_y0 = _alert_box()
            if alerts is None:
                alerts = _browser(
                    "Alerts",
                    "http://127.0.0.1:%s/alert.html" % alert_port,
                    False,
                    alert_w,
                    alert_h,
                    False,
                    False,
                    0,
                )
            if layout is not None:
                _place(scene, layout, 0, 0, scale_x, scale_y)
            if chat is not None:
                _place(scene, chat, CHAT_X * scale_x, CHAT_Y * scale_y, scale_x, scale_y)
            if alerts is not None:
                canvas_w = scale_x * BASE_W
                canvas_h = scale_y * BASE_H
                if canvas_h > canvas_w:
                    fit = canvas_w / BASE_W
                    alert_x = (canvas_w - alert_w * fit) / 2
                    alert_y = canvas_h * 0.08
                    _place(scene, alerts, alert_x, alert_y, fit, fit)
                else:
                    _place(scene, alerts, alert_x0 * scale_x, alert_y0 * scale_y, scale_x, scale_y)
            if scene_name == "Stream Ending":
                credits = _browser(
                    "Credits",
                    "http://127.0.0.1:%s/endscreen.html" % chat_port,
                    False,
                    int(BASE_W),
                    int(BASE_H),
                    True,
                    True,
                    0,
                )
                if credits is not None:
                    _place(scene, credits, 0, 0, scale_x, scale_y)
                    obs.obs_source_release(credits)
            if layout is not None:
                obs.obs_source_release(layout)
            obs.obs_scene_release(scene)
            made.append(scene_name)
    finally:
        if chat is not None:
            obs.obs_source_release(chat)
        if alerts is not None:
            obs.obs_source_release(alerts)
    if made:
        obs.script_log(obs.LOG_INFO, "Created %s." % ", ".join(made))
    else:
        obs.script_log(obs.LOG_INFO, "Starter scenes were already there.")
    return True
