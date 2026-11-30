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
ALERT_SCENE = "Alerts Scene"
ALERT_SOURCE = "Alerts"
REWARD_ALERT_SOURCE = "RewardAlerts"
LEGACY_REWARD_ALERT_SOURCE = "RewardAlerts-BrowserSource"
MUSIC_SOURCE = "Now Playing"
MUSIC_ALIGN = 9
CSS = "body { background-color: rgba(0, 0, 0, 0); margin: 0; overflow: hidden; }"


SCENES = (
    ("Just Chatting", "just-chatting.html", "Just Chatting layout", "justChatting"),
    ("Be Right Back", "brb.html", "Be Right Back layout", "brb"),
    ("Starting Soon", "starting-soon.html", "Starting Soon layout", "startingSoon"),
    ("Stream Ending", "stream-ending.html", "Stream Ending layout", "streamEnding"),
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


def _browser(name, url, local, width, height, shutdown, refresh, control, update_existing=False):
    existing = obs.obs_get_source_by_name(name)
    if existing is not None:
        if update_existing:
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
            obs.obs_source_update(existing, settings)
            obs.obs_data_release(settings)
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


def _place_or_move(scene, source, x, y, scale_x, scale_y):
    name = obs.obs_source_get_name(source)
    item = obs.obs_scene_find_source(scene, name) if name else None
    if item is None:
        _place(scene, source, x, y, scale_x, scale_y)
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
    music = 8767
    try:
        import bundle_config
        cfg = bundle_config.load()
        chat = cfg["ports"]["chat"]
        alerts = cfg["ports"]["alerts"]
        music = cfg["ports"]["music"]
    except Exception:
        pass
    return chat, alerts, music


def _create_flags():
    scene_flags = {}
    layout_chat = {}
    layout_music = {}
    chat_enabled = True
    music_enabled = True
    alerts_enabled = True
    perks_enabled = True
    try:
        import bundle_config
        cfg = bundle_config.load()
        raw_scenes = cfg.get("scenes")
        if isinstance(raw_scenes, dict):
            scene_flags = raw_scenes
        raw_chat = cfg.get("layoutChat")
        if isinstance(raw_chat, dict):
            layout_chat = raw_chat
        raw_music = cfg.get("layoutMusic")
        if isinstance(raw_music, dict):
            layout_music = raw_music
        chat_enabled = cfg.get("chatEnabled") is not False
        music_enabled = cfg.get("musicEnabled") is not False
        alerts_enabled = cfg.get("alertsEnabled") is not False
        perks = cfg.get("perks")
        if isinstance(perks, dict):
            perks_enabled = perks.get("enabled") is not False
    except Exception:
        pass
    return (
        scene_flags,
        layout_chat,
        layout_music,
        chat_enabled,
        music_enabled,
        alerts_enabled,
        perks_enabled,
    )


def _place_music(scene, source, canvas_h):
    item = obs.obs_scene_add(scene, source)
    if item is None:
        return
    pos = obs.vec2()
    pos.x = 0.0
    pos.y = float(canvas_h)
    obs.obs_sceneitem_set_alignment(item, MUSIC_ALIGN)
    obs.obs_sceneitem_set_pos(item, pos)
    try:
        obs.obs_sceneitem_set_order(item, obs.OBS_ORDER_MOVE_TOP)
    except Exception:
        pass


def create(props, prop):
    names = set(_scene_names())
    scale_x, scale_y = _scale()
    chat_port, alert_port, music_port = _ports()
    (
        scene_flags,
        layout_chat,
        layout_music,
        chat_enabled,
        music_enabled,
        alerts_enabled,
        perks_enabled,
    ) = _create_flags()
    root = _root()
    made = []
    chat = None
    alerts = None
    reward_alerts = None
    music = None
    canvas_w = scale_x * BASE_W
    canvas_h = scale_y * BASE_H
    music_h = max(32, int(round(42 * canvas_h / 1440.0)))
    try:
        for scene_name, filename, layout_name, scene_key in SCENES:
            if scene_flags.get(scene_key, True) is False:
                obs.script_log(obs.LOG_INFO, "%s is disabled in config. Skipped." % scene_name)
                continue
            if scene_name in names:
                obs.script_log(obs.LOG_INFO, "%s already exists. Left it alone." % scene_name)
                continue
            scene = obs.obs_scene_create(scene_name)
            if scene is None:
                obs.script_log(obs.LOG_WARNING, "Could not create %s." % scene_name)
                continue
            show_chat = chat_enabled and layout_chat.get(scene_key, True) is not False
            show_music = music_enabled and layout_music.get(scene_key, True) is not False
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
            if show_chat and chat is None:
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
            if alerts_enabled and alerts is None:
                alerts = _browser(
                    ALERT_SOURCE,
                    "http://127.0.0.1:%s/alert.html" % alert_port,
                    False,
                    int(BASE_W),
                    int(BASE_H),
                    False,
                    False,
                    0,
                    True,
                )
            if perks_enabled and reward_alerts is None:
                reward_alerts = _browser(
                    REWARD_ALERT_SOURCE,
                    "http://127.0.0.1:%s/rewardalert.html" % chat_port,
                    False,
                    int(BASE_W),
                    int(BASE_H),
                    False,
                    False,
                    0,
                    True,
                )
            if show_music and music is None:
                music = _browser(
                    MUSIC_SOURCE,
                    "http://127.0.0.1:%s/now-playing.html" % music_port,
                    False,
                    int(canvas_w),
                    music_h,
                    False,
                    False,
                    2,
                )
            if layout is not None:
                _place(scene, layout, 0, 0, scale_x, scale_y)
            if show_chat and chat is not None:
                _place(scene, chat, CHAT_X * scale_x, CHAT_Y * scale_y, scale_x, scale_y)
            if alerts_enabled and alerts is not None:
                _place(scene, alerts, 0, 0, scale_x, scale_y)
            if perks_enabled and reward_alerts is not None:
                _place(scene, reward_alerts, 0, 0, scale_x, scale_y)
            if show_music and music is not None:
                _place_music(scene, music, canvas_h)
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
            names.add(scene_name)

        if not alerts_enabled or scene_flags.get("alertsScene", True) is False:
            obs.script_log(obs.LOG_INFO, "%s is disabled in config. Skipped." % ALERT_SCENE)
        elif ALERT_SCENE not in names:
            scene = obs.obs_scene_create(ALERT_SCENE)
            if scene is not None:
                if alerts is None:
                    alerts = _browser(
                        ALERT_SOURCE,
                        "http://127.0.0.1:%s/alert.html" % alert_port,
                        False,
                        int(BASE_W),
                        int(BASE_H),
                        False,
                        False,
                        0,
                        True,
                    )
                if alerts is not None:
                    _place(scene, alerts, 0, 0, scale_x, scale_y)
                obs.obs_scene_release(scene)
                made.append(ALERT_SCENE)
            else:
                obs.script_log(obs.LOG_WARNING, "Could not create %s." % ALERT_SCENE)
        else:
            obs.script_log(obs.LOG_INFO, "%s already exists. Left it alone." % ALERT_SCENE)

        def _sync_fullscreen(source_name, url, log_label):
            source = obs.obs_get_source_by_name(source_name)
            if source is None:
                return
            settings = obs.obs_data_create()
            obs.obs_data_set_bool(settings, "is_local_file", False)
            obs.obs_data_set_string(settings, "url", url)
            obs.obs_data_set_int(settings, "width", int(BASE_W))
            obs.obs_data_set_int(settings, "height", int(BASE_H))
            obs.obs_data_set_bool(settings, "shutdown", False)
            obs.obs_data_set_bool(settings, "restart_when_active", False)
            obs.obs_data_set_int(settings, "webpage_control_level", 0)
            obs.obs_data_set_string(settings, "css", CSS)
            obs.obs_source_update(source, settings)
            obs.obs_data_release(settings)
            for scene_name in names:
                scene_source = obs.obs_get_source_by_name(scene_name)
                if scene_source is None:
                    continue
                scene = obs.obs_scene_from_source(scene_source)
                if scene is not None:
                    _place_or_move(scene, source, 0, 0, scale_x, scale_y)
                obs.obs_source_release(scene_source)
            obs.obs_source_release(source)
            obs.script_log(obs.LOG_INFO, "%s browser source set to full canvas." % log_label)

        # Add RewardAlerts onto existing layout scenes only when perks are on.
        if perks_enabled:
            if reward_alerts is None:
                reward_alerts = _browser(
                    REWARD_ALERT_SOURCE,
                    "http://127.0.0.1:%s/rewardalert.html" % chat_port,
                    False,
                    int(BASE_W),
                    int(BASE_H),
                    False,
                    False,
                    0,
                    True,
                )
            if reward_alerts is not None:
                for scene_name, _filename, _layout_name, scene_key in SCENES:
                    if scene_flags.get(scene_key, True) is False:
                        continue
                    if scene_name not in names:
                        continue
                    scene_source = obs.obs_get_source_by_name(scene_name)
                    if scene_source is None:
                        continue
                    scene = obs.obs_scene_from_source(scene_source)
                    if scene is not None:
                        _place_or_move(scene, reward_alerts, 0, 0, scale_x, scale_y)
                    obs.obs_source_release(scene_source)

        # Resize existing Alerts / RewardAlerts to full canvas.
        if alerts_enabled:
            _sync_fullscreen(
                ALERT_SOURCE,
                "http://127.0.0.1:%s/alert.html" % alert_port,
                "Alerts",
            )
        if perks_enabled:
            _sync_fullscreen(
                REWARD_ALERT_SOURCE,
                "http://127.0.0.1:%s/rewardalert.html" % chat_port,
                "RewardAlerts",
            )
            _sync_fullscreen(
                LEGACY_REWARD_ALERT_SOURCE,
                "http://127.0.0.1:%s/rewardalert.html" % chat_port,
                LEGACY_REWARD_ALERT_SOURCE,
            )
    finally:
        if chat is not None:
            obs.obs_source_release(chat)
        if alerts is not None:
            obs.obs_source_release(alerts)
        if reward_alerts is not None:
            obs.obs_source_release(reward_alerts)
        if music is not None:
            obs.obs_source_release(music)
    if made:
        obs.script_log(obs.LOG_INFO, "Created %s." % ", ".join(made))
    else:
        obs.script_log(obs.LOG_INFO, "Starter scenes were already there.")
    return True
