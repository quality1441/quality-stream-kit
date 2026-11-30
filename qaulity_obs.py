"""One OBS script for chat, alerts, now playing, and the ending credits.

Tools, Scripts, +, then this file. It starts with OBS and stops when OBS closes.
Do not also run chat_server.py or alerts_server.py. They use the same ports.
"""

import os
import sys

import obspython as obs

ROOT = os.path.dirname(os.path.abspath(__file__))
for folder in (ROOT, os.path.join(ROOT, "chat"), os.path.join(ROOT, "alerts"), os.path.join(ROOT, "music")):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import alerts_obs
import bundle_config
import chat_obs
import music_obs
import scenes


def script_description():
    return (
        "Quality Stream Kit: layouts, chat, alerts, now playing, and ending credits. "
        "Chat is http://127.0.0.1:8765/chat.html. "
        "Alerts are http://127.0.0.1:8766/alert.html. "
        "Credits are http://127.0.0.1:8765/endscreen.html. "
        "Ports follow config.json when you have one. "
        "Create starter scenes adds the layout scenes and Alerts Scene only when those names are missing. It also adds Alerts on those layouts, and RewardAlerts when perks are enabled."
    )


def script_load(settings):
    try:
        bundle_config.write_brand_js()
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Channel name was not written: %s" % exc)
    chat_obs.script_load(settings)
    alerts_obs.script_load(settings)
    music_obs.script_load(settings)


def script_unload():
    music_obs.script_unload()
    alerts_obs.script_unload()
    chat_obs.script_unload()


def script_tick(seconds):
    chat_obs.script_tick(seconds)


def script_save(settings):
    music_obs.script_save(settings)


def _restart(props, prop):
    try:
        bundle_config.write_brand_js()
    except Exception as exc:
        obs.script_log(obs.LOG_WARNING, "Channel name was not written: %s" % exc)
    chat_obs.script_unload()
    alerts_obs.script_unload()
    chat_obs.script_load(None)
    alerts_obs.script_load(None)
    return True


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_button(props, "scenes", "Create starter scenes", scenes.create)
    obs.obs_properties_add_button(props, "restart", "Restart services", _restart)
    return props
