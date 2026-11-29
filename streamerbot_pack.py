"""Build Streamer.bot import strings (SBAE + gzip + base64) for Quality Stream Kit alerts."""

from __future__ import annotations

import base64
import gzip
import json
import uuid
from typing import Any

# Deterministic IDs so re-import updates the same actions/queue.
_NS = uuid.UUID("7c4a1f0e-9b2d-4e8a-a6c3-1d5f8e0b2a94")

# Sub-action types from a live Follow export (Streamer.bot 1.0.7).
SUB_SET_BROWSER_URL = 38
SUB_DELAY = 1002

# Trigger EventType values from Streamer.bot.Common.dll (and Follow export = 101).
TRIGGER_TWITCH_FOLLOW = 101
TRIGGER_TWITCH_CHEER = 102
TRIGGER_TWITCH_SUB = 103
TRIGGER_TWITCH_RESUB = 104
TRIGGER_TWITCH_GIFTSUB = 105
TRIGGER_TWITCH_GIFTBOMB = 106
TRIGGER_TWITCH_RAID = 107
TRIGGER_STREAMLABS_DONATION = 201
TRIGGER_YOUTUBE_SUPERCHAT = 4006
TRIGGER_YOUTUBE_NEW_SPONSOR = 4008
TRIGGER_YOUTUBE_MEMBERSHIP_GIFT = 4014
TRIGGER_YOUTUBE_NEW_SUBSCRIBER = 4018
TRIGGER_KOFI_DONATION = 7001

GROUP_NAME = "Quality Stream Kit"
QUEUE_NAME = "Quality Stream Kit Alerts"
IDLE_PATH = "/alert.html"

# Action name, trigger type, URL path builder keyed off alerts port.
ALERT_ACTIONS = (
    {
        "name": "Twitch Follow",
        "trigger": TRIGGER_TWITCH_FOLLOW,
        "path": "/alert.html?type=follow&name=$urlEncode(%user%)$&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Cheer",
        "trigger": TRIGGER_TWITCH_CHEER,
        "path": "/alert.html?type=cheer&name=$urlEncode(%user%)$&amount=%bits%&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Sub",
        "trigger": TRIGGER_TWITCH_SUB,
        "path": "/alert.html?type=sub&name=$urlEncode(%user%)$&tier=%tier%&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Resub",
        "trigger": TRIGGER_TWITCH_RESUB,
        "path": "/alert.html?type=resub&name=$urlEncode(%user%)$&tier=%tier%&months=%cumulative%&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Gift Sub",
        "trigger": TRIGGER_TWITCH_GIFTSUB,
        "path": "/alert.html?type=gift&name=$urlEncode(%user%)$&count=1&recipient=$urlEncode(%recipientUser%)$&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Gift Bomb",
        "trigger": TRIGGER_TWITCH_GIFTBOMB,
        "path": "/alert.html?type=gift&name=$urlEncode(%user%)$&count=%gifts%&id=$random(1,999999)$",
    },
    {
        "name": "Twitch Raid",
        "trigger": TRIGGER_TWITCH_RAID,
        "path": "/alert.html?type=raid&name=$urlEncode(%user%)$&count=%viewers%&image=$urlEncode(%targetUserProfileImageUrl%)$&id=$random(1,999999)$",
    },
    {
        "name": "YouTube Subscriber",
        "trigger": TRIGGER_YOUTUBE_NEW_SUBSCRIBER,
        "path": "/alert.html?type=follow&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$",
    },
    {
        "name": "YouTube Member",
        "trigger": TRIGGER_YOUTUBE_NEW_SPONSOR,
        "path": "/alert.html?type=member&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$",
    },
    {
        "name": "YouTube Super Chat",
        "trigger": TRIGGER_YOUTUBE_SUPERCHAT,
        "path": "/alert.html?type=superchat&name=$urlEncode(%user%)$&amount=$urlEncode(%amount%)$&id=$random(1,999999)$",
    },
    {
        "name": "YouTube Gift Membership",
        "trigger": TRIGGER_YOUTUBE_MEMBERSHIP_GIFT,
        "path": "/alert.html?type=gift&platform=youtube&name=$urlEncode(%user%)$&count=%count%&id=$random(1,999999)$",
    },
    {
        "name": "Ko-fi Donation",
        "trigger": TRIGGER_KOFI_DONATION,
        "path": "/alert.html?type=donation&name=$urlEncode(%from%)$&amount=$urlEncode(%amount% %currency%)$&id=$random(1,999999)$",
    },
    {
        "name": "Streamlabs Donation",
        "trigger": TRIGGER_STREAMLABS_DONATION,
        "path": "/alert.html?type=donation&name=$urlEncode(%donationFrom%)$&amount=$urlEncode(%donationFormattedAmount%)$&id=$random(1,999999)$",
    },
)


def _uid(kind: str, name: str) -> str:
    return str(uuid.uuid5(_NS, "%s:%s" % (kind, name)))


def decode_export(text: str) -> dict[str, Any]:
    raw = base64.b64decode("".join(str(text).split()))
    if raw[:4] != b"SBAE":
        raise ValueError("Not a Streamer.bot export (missing SBAE header)")
    return json.loads(gzip.decompress(raw[4:]).decode("utf-8"))


def encode_export(payload: dict[str, Any]) -> str:
    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    return base64.b64encode(b"SBAE" + gzip.compress(body, compresslevel=9)).decode("ascii")


def delay_ms_from_config(cfg: dict[str, Any]) -> int:
    alerts = cfg.get("alerts") if isinstance(cfg.get("alerts"), dict) else {}
    enter_ms = int(alerts.get("enterMs") or 420)
    hold_ms = int(alerts.get("holdMs") or 3600)
    exit_ms = int(alerts.get("exitMs") or 380)
    total = enter_ms + hold_ms + exit_ms
    return max(500, min(total, 120000))


def _alert_base(cfg: dict[str, Any]) -> tuple[str, str, int, str]:
    bot = cfg.get("streamerBot") if isinstance(cfg.get("streamerBot"), dict) else {}
    ports = cfg.get("ports") if isinstance(cfg.get("ports"), dict) else {}
    scene = str(bot.get("alertScene") or "Just Chatting").strip() or "Just Chatting"
    source = str(bot.get("alertSource") or "Alerts").strip() or "Alerts"
    try:
        port = int(ports.get("alerts") or 8766)
    except (TypeError, ValueError):
        port = 8766
    if port < 1 or port > 65535:
        port = 8766
    base = "http://127.0.0.1:%s" % port
    return scene, source, port, base


def _set_url_sub(
    *,
    action_name: str,
    index: int,
    scene: str,
    source: str,
    url: str,
) -> dict[str, Any]:
    return {
        "sceneName": scene,
        "sourceName": source,
        "url": url,
        "connectionId": "00000000-0000-0000-0000-000000000000",
        "id": _uid("sub-url-%s" % index, action_name),
        "weight": 0.0,
        "type": SUB_SET_BROWSER_URL,
        "parentId": None,
        "enabled": True,
        "index": index,
    }


def _delay_sub(action_name: str, delay_ms: int) -> dict[str, Any]:
    value = str(int(delay_ms))
    return {
        "value": value,
        "maxValue": value,
        "random": False,
        "id": _uid("sub-delay", action_name),
        "weight": 0.0,
        "type": SUB_DELAY,
        "parentId": None,
        "enabled": True,
        "index": 1,
    }


def build_export_payload(cfg: dict[str, Any]) -> dict[str, Any]:
    scene, source, _port, base = _alert_base(cfg)
    delay_ms = delay_ms_from_config(cfg)
    idle_url = base + IDLE_PATH
    queue_id = _uid("queue", QUEUE_NAME)
    actions = []
    for spec in ALERT_ACTIONS:
        name = spec["name"]
        fire_url = base + spec["path"]
        actions.append(
            {
                "id": _uid("action", name),
                "queue": queue_id,
                "enabled": True,
                "excludeFromHistory": False,
                "excludeFromPending": False,
                "name": name,
                "group": GROUP_NAME,
                "alwaysRun": False,
                "randomAction": False,
                "concurrent": False,
                "triggers": [
                    {
                        "id": _uid("trigger", name),
                        "type": int(spec["trigger"]),
                        "enabled": True,
                        "exclusions": [],
                    }
                ],
                "subActions": [
                    _set_url_sub(
                        action_name=name,
                        index=0,
                        scene=scene,
                        source=source,
                        url=fire_url,
                    ),
                    _delay_sub(name, delay_ms),
                    _set_url_sub(
                        action_name=name,
                        index=2,
                        scene=scene,
                        source=source,
                        url=idle_url,
                    ),
                ],
                "collapsedGroups": [],
            }
        )
    return {
        "meta": {
            "name": "Quality Stream Kit Alerts",
            "author": "Quality Stream Kit",
            "version": "1.0.0",
            "description": "Set OBS Alerts browser source URL on follow/sub/raid/cheer and related events.",
            "autoRunAction": None,
            "minimumVersion": None,
        },
        "data": {
            "actions": actions,
            "queues": [
                {
                    "id": queue_id,
                    "blocking": True,
                    "name": QUEUE_NAME,
                }
            ],
            "commands": [],
            "websocketServers": [],
            "websocketClients": [],
            "timers": [],
        },
        "version": 24,
        "exportedFrom": "1.0.7",
        "minimumVersion": "1.0.0-alpha.1",
    }


def build_import_string(cfg: dict[str, Any]) -> str:
    return encode_export(build_export_payload(cfg))


def build_pack(cfg: dict[str, Any]) -> dict[str, Any]:
    payload = build_export_payload(cfg)
    scene, source, port, _base = _alert_base(cfg)
    return {
        "importString": encode_export(payload),
        "filename": "quality-stream-kit-alerts.sb",
        "group": GROUP_NAME,
        "queue": QUEUE_NAME,
        "actionCount": len(payload["data"]["actions"]),
        "delayMs": delay_ms_from_config(cfg),
        "alertScene": scene,
        "alertSource": source,
        "alertsPort": port,
        "actions": [spec["name"] for spec in ALERT_ACTIONS],
    }
