"""OBS script. Starts the chat combiner while OBS is open.

Tools, Scripts, +, then this file. Uses chat-config.json beside it.
Do not also run chat_server.py. Both want port 8765.
"""

import importlib
import os
import sys
import threading

import obspython as obs

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import chat_server
import mic_level

service = None
watching_output = False
_pending_alert = None
_alert_lock = threading.Lock()
_mic_pinned = False
_mic_wait = 0.0
_sfx_stopped = False


def _obs_log(msg, warning=False):
    obs.script_log(obs.LOG_WARNING if warning else obs.LOG_INFO, msg)


def _queue_alert(msg):
    global _pending_alert
    with _alert_lock:
        _pending_alert = msg


def _show_alert(msg):
    try:
        import ctypes
        box = ctypes.windll.user32.MessageBoxW
        box.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
        box.restype = ctypes.c_int
        # Topmost warning dialog. OK is the only button.
        box(None, msg, "QAULITY chat", 0x00050030)
    except Exception:
        obs.script_log(obs.LOG_WARNING, msg)


def _message(exc):
    if isinstance(exc, SystemExit):
        return str(exc.code or exc)
    return str(exc)


def script_description():
    return (
        "Runs the Twitch and YouTube chat combiner while OBS is open. "
        "YouTube chat comes from the website, and the API key is only the backup if that feed breaks. "
        "If the website feed breaks, a dialog opens and the script log records it. "
        "YouTube checks wait until OBS is streaming or recording. "
        "Settings stay in chat-config.json next to this script. "
        "Point the chat browser source at http://127.0.0.1:8765/chat.html."
    )


def _output_active():
    return bool(obs.obs_frontend_streaming_active() or obs.obs_frontend_recording_active())


def _apply_youtube_checks():
    if service is None:
        return
    if _output_active():
        service.youtube_checks.set()
    else:
        service.youtube_checks.clear()


def _stop_soundfx():
    """Stop every soundboard clip. Scene changes must not play them."""
    sources = obs.obs_enum_sources()
    if not sources:
        return False
    found = False
    try:
        for source in sources:
            name = obs.obs_source_get_name(source) or ""
            if name.startswith("z_SFX"):
                found = True
                obs.obs_source_media_stop(source)
    finally:
        obs.source_list_release(sources)
    return found


def _on_frontend_event(event):
    # 8 is OBS_FRONTEND_EVENT_SCENE_CHANGED when the binding has no name.
    changed = getattr(obs, "OBS_FRONTEND_EVENT_SCENE_CHANGED", 8)
    if event == changed:
        _stop_soundfx()
    _apply_youtube_checks()
    if service is None:
        return
    service.set_stream_open(bool(obs.obs_frontend_streaming_active()))
    # Start Streaming, including a dock Go Live that starts the OBS output.
    # 1 is OBS_FRONTEND_EVENT_STREAMING_STARTED when the binding has no name.
    started = getattr(obs, "OBS_FRONTEND_EVENT_STREAMING_STARTED", 1)
    if event == started:
        when = service.mark_stream_started()
        if when:
            obs.script_log(obs.LOG_INFO, "Stream start recorded at %s" % when)


def _watch_output():
    global watching_output
    if watching_output:
        return
    obs.obs_frontend_add_event_callback(_on_frontend_event)
    watching_output = True


def _unwatch_output():
    global watching_output
    if not watching_output:
        return
    obs.obs_frontend_remove_event_callback(_on_frontend_event)
    watching_output = False


def script_tick(seconds):
    global _pending_alert, _mic_pinned, _mic_wait, _sfx_stopped
    if not _sfx_stopped and _stop_soundfx():
        _sfx_stopped = True
    msg = None
    with _alert_lock:
        if _pending_alert is not None:
            msg = _pending_alert
            _pending_alert = None
    if msg:
        _show_alert(msg)
    if _mic_pinned:
        return
    _mic_wait += seconds
    if _pin_mic_device():
        _mic_pinned = True
        return
    if _mic_wait >= 8 and not getattr(script_tick, "warned", False):
        source = obs.obs_get_source_by_name("Mic/Aux")
        if source is None:
            obs.script_log(obs.LOG_WARNING, "Mic/Aux was not found, so its device was left alone.")
        else:
            obs.obs_source_release(source)
            obs.script_log(obs.LOG_WARNING, "Microphone fifine SC3 is not connected, so Mic/Aux was left alone.")
        script_tick.warned = True


def _pin_mic_device():
    """Point Mic/Aux at the fifine SC3 when Windows has selected a different device."""
    source = obs.obs_get_source_by_name("Mic/Aux")
    if source is None:
        return False
    wanted = mic_level.fifine_capture_id()
    if not wanted:
        obs.obs_source_release(source)
        return False
    settings = obs.obs_source_get_settings(source)
    try:
        current = obs.obs_data_get_string(settings, "device_id") or ""
        if current.casefold() == wanted.casefold():
            obs.script_log(obs.LOG_INFO, "Mic/Aux is already Microphone (fifine SC3).")
            return True
        obs.obs_data_set_string(settings, "device_id", wanted)
        obs.obs_source_update(source, settings)
        obs.script_log(obs.LOG_WARNING, "Mic/Aux was on a different device. Set it to Microphone (fifine SC3).")
        return True
    finally:
        obs.obs_data_release(settings)
        obs.obs_source_release(source)


def _check_mics():
    try:
        importlib.reload(mic_level)
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Microphone check failed: %s" % exc)
        return
    global _mic_pinned
    try:
        if _pin_mic_device():
            _mic_pinned = True
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Mic/Aux device check failed: %s" % exc)
    try:
        for severity, message in mic_level.ensure():
            obs.script_log(obs.LOG_WARNING if severity == "warning" else obs.LOG_INFO, message)
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Microphone check failed: %s" % exc)


def script_load(settings):
    global service, _sfx_stopped
    _sfx_stopped = False
    importlib.reload(chat_server)
    _check_mics()
    chat_server.set_log_hook(_obs_log)
    chat_server.set_alert_hook(_queue_alert)
    service = chat_server.Service()
    _watch_output()
    try:
        service.start(youtube_checks=_output_active(), collect=False)
        service.set_stream_open(bool(obs.obs_frontend_streaming_active()))
    except (SystemExit, OSError, Exception) as exc:
        obs.script_log(obs.LOG_ERROR, "Chat combiner did not start: %s" % _message(exc))
        chat_server.set_log_hook(None)
        chat_server.set_alert_hook(None)
        _unwatch_output()
        service = None
        return
    obs.script_log(obs.LOG_INFO, "Chat combiner on http://127.0.0.1:8765/chat.html")


def script_unload():
    global service, _pending_alert, _mic_pinned, _mic_wait, _sfx_stopped
    chat_server.set_log_hook(None)
    chat_server.set_alert_hook(None)
    with _alert_lock:
        _pending_alert = None
    _mic_pinned = False
    _mic_wait = 0.0
    _sfx_stopped = False
    script_tick.warned = False
    _unwatch_output()
    if service is not None:
        service.stop()
        service = None


def _restart(props, prop):
    script_unload()
    script_load(None)
    return True


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_button(props, "restart", "Restart combiner", _restart)
    return props
