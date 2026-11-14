"""OBS script. Serves the alert page while OBS is open.

Tools, Scripts, +, then this file.
Do not also run alerts_server.py. Both want port 8766.
"""

import importlib
import os
import sys

import obspython as obs

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import alerts_server

service = None


def script_description():
    return (
        "Serves the QAULITY tv alert page while OBS is open. "
        "Point the alert browser source at http://127.0.0.1:8766/alert.html. "
        "Chat stays on port 8765. This does not touch that source."
    )


def script_load(settings):
    global service
    importlib.reload(alerts_server)
    service = alerts_server.Service()
    try:
        service.start()
    except OSError as exc:
        obs.script_log(obs.LOG_ERROR, "Alerts did not start: %s" % exc)
        service = None
        return
    obs.script_log(obs.LOG_INFO, "Alerts on http://127.0.0.1:8766/alert.html")


def script_unload():
    global service
    if service is not None:
        service.stop()
        service = None


def _restart(props, prop):
    script_unload()
    script_load(None)
    return True


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_button(props, "restart", "Restart alerts", _restart)
    return props
