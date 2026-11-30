#!/usr/bin/env python3
"""Local Twitch + YouTube chat combiner for the OBS browser source.

Binds to 127.0.0.1 only. Copy chat-config.example.json to chat-config.json.
OBS can load chat_obs.py instead of running this file. Chat listens on http://127.0.0.1:8765/events.
"""

import base64
import json
import os
import queue
import random
import re
import socket
import ssl
import struct
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(ROOT)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

import daybook
import twitch_vip

try:
    import bundle_config
except ImportError:
    bundle_config = None
DEFAULT_CONFIG = os.path.join(ROOT, "chat-config.json")
EXAMPLE_CONFIG = os.path.join(ROOT, "chat-config.example.json")


def support_notice(kind, name, count=0, detail=""):
    """A support line that names the person. kind is follow, subscriber, member, raid, sub, membership, or donation."""
    who = " ".join(str(name or "").split())
    if not who or who.casefold() == "anonymous":
        who = "Someone"
    try:
        count = int(count or 0)
    except (TypeError, ValueError):
        count = 0
    if kind == "follow":
        return who + " just followed!"
    if kind == "subscriber" or kind == "member":
        return who + " just subscribed. Thank you so much!"
    if kind == "raid":
        if count == 1:
            return who + " raided us with 1 viewer! Show them some love!"
        if count > 1:
            return who + " raided us with %d viewers! Show them some love!" % count
        return who + " raided us! Show them some love!"
    if kind == "sub":
        gift = who + " gifted a sub!" if count <= 1 else who + " gifted %d subs!" % count
        return gift + " Be sure to thank them!"
    if kind == "membership":
        gift = who + " gifted a membership!" if count <= 1 else who + " gifted %d memberships!" % count
        return gift + " Be sure to thank them!"
    if kind == "donation":
        amount = " ".join(str(detail or "").split())
        return who + (" donated." if not amount else " donated %s." % amount)
    return ""
ALBUM_DIR = r"E:\Channels\Assets\Music\EndScreenSongs"
ALBUM_TYPES = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
}
TWITCH_HOST = "irc-ws.chat.twitch.tv"
YOUTUBE_OFFLINE_WAIT = 120
YOUTUBE_QUOTA_WAIT = 15 * 60
DEFAULT_HIDE_NAMES = (
    "StreamElements",
    "Streamlabs",
    "Nightbot",
    "Fossabot",
    "Moobot",
    "WizeBot",
    "SoundAlerts",
    "KofiStreamBot",
    "PhantomBot",
    "Sery_Bot",
    "Stay_Hydrated_Bot",
    "Botrix",
    "MixItUpBot",
    "Deepbot",
    "CommanderRoot",
    "StreamStickers",
    "PokemonCommunityGame",
    "AnotherTTVViewer",
    "Streamholics",
    "Own3d",
    "CoeBot",
    "Konduit",
    "ScorpBot",
    "StreamJar",
    "PretzelRocks",
    "Songlistbot",
    "Rainmaker",
)


class ApiError(Exception):
    def __init__(self, code, body):
        super().__init__(body[:240])
        self.code = code
        self.body = body
        self.quota = "quotaExceeded" in body
        self.ended = "liveChatEnded" in body or "liveChatDisabled" in body

    def short(self):
        flat = " ".join(self.body.split())
        return "HTTP %s %s" % (self.code, flat[:240])


def name_key(value):
    return "".join(ch for ch in str(value).lower() if ch.isalnum())


def hide_name_keys(raw):
    if raw is None:
        raw = DEFAULT_HIDE_NAMES
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, (list, tuple)):
        raw = DEFAULT_HIDE_NAMES
    return {name_key(item) for item in raw if name_key(item)}


_log_hook = None
_alert_hook = None


def set_log_hook(fn):
    global _log_hook
    _log_hook = fn


def set_alert_hook(fn):
    global _alert_hook
    _alert_hook = fn


def log(msg, warning=False):
    hook = _log_hook
    if hook is not None:
        try:
            hook(msg, warning)
            return
        except Exception:
            pass
    line = ("WARNING: " + msg) if warning else msg
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(ascii(line), flush=True)


def alert(msg):
    log(msg, warning=True)
    hook = _alert_hook
    if hook is None:
        return
    try:
        hook(msg)
    except Exception:
        pass


def note_youtube_fallback(status, mode, message, hub):
    hub.set_feed_alert("error" if mode == "down" else "warn", message)
    if status["mode"] == mode:
        log(message, warning=True)
        return
    status["mode"] = mode
    alert(message)


def unescape_tag(value):
    out = []
    i = 0
    while i < len(value):
        if value[i] == "\\" and i + 1 < len(value):
            code = value[i + 1]
            out.append({"\\": "\\", "s": " ", ":": ";", "r": "\r", "n": "\n"}.get(code, code))
            i += 2
        else:
            out.append(value[i])
            i += 1
    return "".join(out)


def parse_irc_line(line):
    tags = {}
    rest = line.strip()
    if rest.startswith("@"):
        tagpart, rest = rest[1:].split(" ", 1)
        for item in tagpart.split(";"):
            if not item:
                continue
            if "=" in item:
                key, value = item.split("=", 1)
                tags[key] = unescape_tag(value)
            else:
                tags[item] = ""
    prefix = ""
    if rest.startswith(":"):
        prefix, rest = rest[1:].split(" ", 1)
    if " :" in rest:
        head, trailing = rest.split(" :", 1)
        parts = head.split(" ") if head else []
        params = parts[1:]
        params.append(trailing)
        cmd = parts[0] if parts else ""
    else:
        parts = rest.split(" ")
        cmd = parts[0] if parts else ""
        params = parts[1:]
    return tags, prefix, cmd, params


def parse_emotes(tag):
    if not tag:
        return []
    found = []
    for piece in tag.split("/"):
        if ":" not in piece:
            continue
        emote_id, ranges = piece.split(":", 1)
        if not emote_id.isdigit():
            continue
        for rng in ranges.split(","):
            if "-" not in rng:
                continue
            start_s, end_s = rng.split("-", 1)
            if start_s.isdigit() and end_s.isdigit():
                found.append({"id": emote_id, "start": int(start_s), "end": int(end_s)})
    return found


def strip_action(text):
    if text.startswith("\x01ACTION ") and text.endswith("\x01"):
        return text[8:-1]
    return text


def parse_privmsg(line):
    tags, prefix, cmd, params = parse_irc_line(line)
    if cmd.upper() != "PRIVMSG" or len(params) < 2:
        return None
    login = prefix.split("!")[0] if prefix else ""
    name = tags.get("display-name") or login
    return {
        "id": tags.get("id") or "",
        "name": name,
        "login": login,
        "color": tags.get("color") or "",
        "text": strip_action(params[1]),
        "emotes": parse_emotes(tags.get("emotes") or ""),
        "badges": parse_badges(tags.get("badges") or ""),
        "room_id": tags.get("room-id") or "",
        "bits": int(tags["bits"]) if str(tags.get("bits") or "").isdigit() else 0,
    }


def parse_badges(tag):
    found = []
    for piece in str(tag or "").split(","):
        if "/" not in piece:
            continue
        name, version = piece.split("/", 1)
        name = name.strip()
        version = version.strip()
        if name and version and all(char not in name + version for char in " <>\"'"):
            found.append((name, version))
    return found


def _badge_image_url(url):
    text = str(url or "").strip()
    if not text.startswith("https://static-cdn.jtvnw.net/badges/"):
        return ""
    if any(char in text for char in " \t\r\n\"'<>"):
        return ""
    return text


def _public_badges(badges):
    found = []
    for badge in badges or []:
        if not isinstance(badge, dict):
            continue
        url = _badge_image_url(badge.get("url"))
        title = str(badge.get("title") or "").strip()[:80]
        if url:
            found.append({"url": url, "title": title or "Badge"})
    return found


def _bearer_token(token):
    text = str(token or "").strip()
    if text.lower().startswith("oauth:"):
        text = text.split(":", 1)[1].strip()
    return text


class TwitchBadgeBook:
    """Twitch global and channel badge art, keyed by the IRC badge name and version."""

    def __init__(self, client_id, token, log=None, fetch=None):
        self.client_id = str(client_id or "").strip()
        self.token = _bearer_token(token)
        self.log = log or (lambda message: None)
        self.fetch = fetch or self._helix
        self.lock = threading.Lock()
        self.global_map = {}
        self.channel_map = {}
        self.global_loaded = False
        self.channel_room = ""
        self.channel_loaded = False
        self.warned = False

    def load_global(self):
        with self.lock:
            if self.global_loaded:
                return
        rows, ok = self._load("https://api.twitch.tv/helix/chat/badges/global")
        with self.lock:
            if rows:
                self.global_map = rows
            if ok:
                self.global_loaded = True
        if rows:
            self.log("Twitch badges loaded (%s)." % len(rows))

    def note_room(self, room_id):
        room_id = str(room_id or "").strip()
        if not room_id.isdigit():
            return
        with self.lock:
            if self.channel_loaded and self.channel_room == room_id:
                return
        rows, ok = self._load(
            "https://api.twitch.tv/helix/chat/badges?broadcaster_id=" + urllib.parse.quote(room_id)
        )
        with self.lock:
            if self.channel_loaded and self.channel_room == room_id:
                return
            if rows:
                self.channel_map = rows
            if ok:
                self.channel_room = room_id
                self.channel_loaded = True
        if rows:
            self.log("Twitch channel badges loaded (%s)." % len(rows))

    def resolve(self, pairs):
        with self.lock:
            channel = self.channel_map
            global_map = self.global_map
            found = []
            for name, version in pairs or []:
                row = channel.get((name, version)) or global_map.get((name, version))
                if row:
                    found.append({"url": row["url"], "title": row["title"]})
            return found

    def _load(self, url):
        if not self.client_id or not self.token:
            self._warn_once()
            return {}, True
        try:
            status, body = self.fetch(url, self.client_id, self.token)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            self.log("Twitch badge catalog could not be reached.")
            return {}, False
        if status != 200:
            self.log("Twitch badge catalog was refused (%s)." % status)
            return {}, True
        try:
            data = json.loads(body or "{}")
        except json.JSONDecodeError:
            self.log("Twitch badge catalog was unreadable.")
            return {}, True
        return _badge_rows(data), True

    def _warn_once(self):
        with self.lock:
            if self.warned:
                return
            self.warned = True
        self.log("Twitch badges are off until twitchClientId and twitchAccessToken are set.")

    @staticmethod
    def _helix(url, client_id, token):
        request = urllib.request.Request(url, headers={
            "Accept": "application/json",
            "Authorization": "Bearer " + token,
            "Client-Id": client_id,
        })
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            return exc.code, body


def _badge_rows(data):
    rows = {}
    for item in (data or {}).get("data") or []:
        set_id = str(item.get("set_id") or "").strip()
        for version in item.get("versions") or []:
            version_id = str(version.get("id") or "").strip()
            url = _badge_image_url(version.get("image_url_2x") or version.get("image_url_1x") or "")
            title = str(version.get("title") or set_id).strip()[:80]
            if set_id and version_id and url:
                rows[(set_id, version_id)] = {"url": url, "title": title or set_id}
    return rows


DEFAULT_REWARD_MINUTES = {"voice": 20, "sound": 30, "effect": 20}


def _read_reward_file():
    if not os.path.isfile(DEFAULT_CONFIG):
        return {}, {}
    try:
        with open(DEFAULT_CONFIG, encoding="utf-8") as handle:
            loaded = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}, {}
    if not isinstance(loaded, dict):
        return {}, {}
    items = loaded.get("rewardItems")
    minutes = loaded.get("rewardMinutes")
    return (
        items if isinstance(items, dict) else {},
        minutes if isinstance(minutes, dict) else {},
    )


def _reward_minutes(raw, default):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    if value < 1:
        return default
    if value > 1440:
        return 1440
    return value


def reward_settings(data, fallback=None):
    """Item names and cooldowns for /voice, /sound, and /effect."""
    data = data if isinstance(data, dict) else {}
    file_items, file_minutes = fallback if isinstance(fallback, tuple) else ({}, {})
    items = data.get("rewardItems")
    if not isinstance(items, dict):
        items = file_items if isinstance(file_items, dict) else {}
    minutes = data.get("rewardMinutes")
    if not isinstance(minutes, dict):
        minutes = file_minutes if isinstance(file_minutes, dict) else {}
    cleaned = {}
    for key in DEFAULT_REWARD_MINUTES:
        names = []
        raw = items.get(key) if isinstance(items, dict) else None
        if isinstance(raw, list):
            for entry in raw:
                item = daybook.clean_item(entry)
                if item and item not in names:
                    names.append(item)
        cleaned[key] = names
    gaps = {}
    for key, default in DEFAULT_REWARD_MINUTES.items():
        gaps[key] = _reward_minutes((minutes or {}).get(key, default), default)
    return {"items": cleaned, "minutes": gaps}


def reward_route(path):
    parts = str(path or "").split("/")
    if len(parts) != 3 or parts[1] not in DEFAULT_REWARD_MINUTES or not parts[2]:
        return None
    return parts[1], urllib.parse.unquote(parts[2])


def reward_payload(answer, item, owner_message):
    payload = {
        "answer": answer,
        "item": daybook.clean_item(item) if answer != "no" else "",
    }
    if answer == "no":
        payload["message"] = owner_message or "You do not have that reward."
    return payload


def _twitch_auth(data):
    client = str((data or {}).get("twitchClientId") or "").strip()
    token = str((data or {}).get("twitchAccessToken") or "").strip()
    if client and token:
        return client, token
    extra = {}
    if os.path.isfile(DEFAULT_CONFIG):
        try:
            with open(DEFAULT_CONFIG, encoding="utf-8") as handle:
                loaded = json.load(handle)
            if isinstance(loaded, dict):
                extra = loaded
        except (OSError, json.JSONDecodeError):
            extra = {}
    client = client or str(extra.get("twitchClientId") or "").strip()
    token = token or str(extra.get("twitchAccessToken") or "").strip()
    return client, token


def load_config(path=None):
    if path is None and bundle_config is not None and (
        os.path.isfile(bundle_config.CONFIG_PATH) or os.path.isfile(bundle_config.EXAMPLE_PATH)
    ):
        data = bundle_config.load()
        daybook.apply_perks_config(data.get("perks"))
        daybook.apply_credits_config(data.get("credits"))
        youtube_key = data["youtubeApiKey"]
        if youtube_key and not data["youtubeChannelId"]:
            log("YouTube API key is set without youtubeChannelId. That side is off.")
            youtube_key = ""
        elif data["youtubeChannelId"] and not youtube_key:
            log("YouTube API key is blank. Chat uses the website feed only.")
        return {
            "host": data["host"],
            "port": data["ports"]["chat"],
            "twitchChannel": data["twitchChannel"],
            "youtubeChannelId": data["youtubeChannelId"],
            "youtubeApiKey": youtube_key,
            "maxLines": data["maxLines"],
            "hideCommands": data["hideCommands"],
            "hideNames": hide_name_keys(data["hideNames"]),
            "momentsEnabled": data.get("momentsEnabled") is not False,
            "twitchClientId": _twitch_auth(data)[0],
            "twitchAccessToken": _twitch_auth(data)[1],
            "rewards": reward_settings(data, _read_reward_file()),
            "perks": data.get("perks"),
        }
    path = path or DEFAULT_CONFIG
    if not os.path.isfile(path):
        raise SystemExit(
            "Missing %s\nCopy %s to that path and fill it in."
            % (path, EXAMPLE_CONFIG)
        )
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit("Chat config must be a JSON object.")

    host = str(data.get("host") or "127.0.0.1").strip()
    if host not in ("127.0.0.1", "localhost", "::1"):
        log("Host %s is not loopback. Binding 127.0.0.1 instead." % host)
        host = "127.0.0.1"
    if host == "localhost":
        host = "127.0.0.1"

    try:
        port = int(data.get("port") or 8765)
    except (TypeError, ValueError):
        port = 8765
    if port < 1 or port > 65535:
        port = 8765

    try:
        max_lines = int(data.get("maxLines") or 50)
    except (TypeError, ValueError):
        max_lines = 50
    max_lines = max(1, min(max_lines, 200))

    twitch = str(data.get("twitchChannel") or "").strip().lstrip("#").lower()
    youtube_id = str(data.get("youtubeChannelId") or "").strip()
    youtube_key = str(data.get("youtubeApiKey") or "").strip()
    if youtube_key and not youtube_id:
        log("YouTube API key is set without youtubeChannelId. That side is off.")
        youtube_key = ""
    elif youtube_id and not youtube_key:
        log("YouTube API key is blank. Chat uses the website feed only.")

    daybook.apply_perks_config(None)
    daybook.apply_credits_config(None)
    return {
        "host": host,
        "port": port,
        "twitchChannel": twitch,
        "youtubeChannelId": youtube_id,
        "youtubeApiKey": youtube_key,
        "maxLines": max_lines,
        "hideCommands": bool(data.get("hideCommands", True)),
        "hideNames": hide_name_keys(data["hideNames"]) if "hideNames" in data else hide_name_keys(None),
        "momentsEnabled": data.get("momentsEnabled") is not False,
        "twitchClientId": _twitch_auth(data)[0],
        "twitchAccessToken": _twitch_auth(data)[1],
        "rewards": reward_settings(data),
    }


class Hub:
    def __init__(self, config, youtube_checks):
        self.config = config
        self.youtube_checks = youtube_checks
        self.subscribers = []
        self.sub_lock = threading.Lock()
        self.seen = set()
        self.seen_order = deque()
        self.feed_level = ""
        self.feed_text = ""
        self.state_lock = threading.Lock()
        self.daybook = daybook.Daybook(ROOT)
        self.vips = twitch_vip.VipDesk(
            config.get("twitchChannel") or "",
            config.get("twitchClientId") or "",
            config.get("twitchAccessToken") or "",
            log=log,
        )
        self.badges = TwitchBadgeBook(
            config.get("twitchClientId") or "",
            config.get("twitchAccessToken") or "",
            log=log,
        )

    def hello(self):
        with self.state_lock:
            level = self.feed_level
            text = self.feed_text
        return json.dumps(
            {"type": "hello", "maxLines": self.config["maxLines"], "level": level, "text": text},
            separators=(",", ":"),
        )

    def set_feed_alert(self, level, text):
        if level not in ("warn", "error"):
            level = ""
            text = ""
        text = " ".join(str(text or "").split())[:240]
        with self.state_lock:
            if self.feed_level == level and self.feed_text == text:
                return
            self.feed_level = level
            self.feed_text = text
        self.publish({"type": "status", "level": level, "text": text})

    def announce_support(self, platform, text, money=False):
        if platform not in ("twitch", "youtube"):
            return
        text = " ".join(str(text or "").split())
        if not text:
            return
        payload = {
            "type": "message",
            "platform": platform,
            "id": "",
            "name": "",
            "color": "",
            "text": text,
            "emotes": [],
            "kind": "notice",
        }
        if money:
            payload["money"] = True
        self.publish(payload)

    def announce_rewards(self):
        hidden = self.config.get("hideNames") or set()
        for notice in self.daybook.pop_rewards():
            name = notice.get("name") or ""
            if not name or name_key(name) in hidden or name.casefold() == "anonymous":
                continue
            platform = notice.get("platform") or ""
            if platform not in ("twitch", "youtube"):
                continue
            self.publish({
                "type": "leader",
                "platform": platform,
                "name": name,
                "category": notice.get("category") or "",
                "command": notice.get("command") or "",
                "list": notice.get("list") or "",
                "key": notice.get("key") or "",
            })
            self.publish({
                "type": "message",
                "platform": platform,
                "id": "",
                "name": "",
                "color": "",
                "text": "%s earned %s" % (name, notice.get("reward") or ""),
                "emotes": [],
                "kind": "reward",
            })

    def publish(self, payload):
        raw = json.dumps(payload, separators=(",", ":"))
        with self.sub_lock:
            targets = list(self.subscribers)
        for sub in targets:
            try:
                sub.put_nowait(raw)
            except queue.Full:
                pass

    def remember(self, message_id):
        if not message_id:
            return False
        with self.state_lock:
            if message_id in self.seen:
                return True
            self.seen.add(message_id)
            self.seen_order.append(message_id)
            while len(self.seen_order) > 4000:
                self.seen.discard(self.seen_order.popleft())
        return False

    def emit_chat(self, platform, message_id, name, color, text, emotes, login="", bits=0, badges=None, money=False):
        try:
            self._emit_chat(platform, message_id, name, color, text, emotes, login, bits, badges, money)
        finally:
            self.announce_rewards()

    def _emit_chat(self, platform, message_id, name, color, text, emotes, login="", bits=0, badges=None, money=False):
        text = text.replace("\r", " ").replace("\n", " ").strip()
        if not text and not bits:
            return
        text = text[:500]
        hidden = self.config["hideNames"]
        if name_key(name) in hidden or name_key(login) in hidden:
            return
        moments_on = self.config.get("momentsEnabled") is not False
        if text and moments_on:
            notice = self.daybook.consume_moment(platform, login, name, text)
            if isinstance(notice, str):
                self.publish({
                    "type": "message",
                    "platform": platform,
                    "id": "",
                    "name": "",
                    "color": "",
                    "text": notice,
                    "emotes": [],
                    "kind": "moment",
                })
                return
            if notice:
                return
        if text and moments_on and self.daybook.consume_vote(platform, login, name, text):
            if re.match(r"^\s*!votes?\s*$", text, re.IGNORECASE):
                self.publish({
                    "type": "message",
                    "platform": platform,
                    "id": "",
                    "name": "",
                    "color": "",
                    "text": "\n".join(self.daybook.vote_help()),
                    "emotes": [],
                    "kind": "vote-help",
                })
            return
        if bits:
            leader = self.daybook.add_bits(login, name, bits)
            if leader:
                self.vips.hold(leader)
        if not text:
            return
        if self.config["hideCommands"] and text.lstrip().startswith("!"):
            return
        if self.remember(message_id):
            return
        safe_name = (name or platform).strip()[:50] or platform
        self.daybook.add_comment(platform, login, safe_name, text, emotes)
        payload = {
            "type": "message",
            "platform": platform,
            "id": message_id,
            "name": safe_name,
            "color": color or "",
            "text": text,
            "emotes": emotes or [],
            "badges": _public_badges(badges),
        }
        if money or bits:
            payload["money"] = True
        self.publish(payload)


def api_get(url):
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        raise ApiError(exc.code, body) from exc


class WebOffline(Exception):
    """The channel is not live, or this broadcast has no live chat."""


class WebBroken(Exception):
    """The website feed changed or refused the request. The API can take over."""


class WebRetry(Exception):
    """The website feed could not be reached. Try it again before spending quota."""


YOUTUBE_WEB_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "SOCS=CAI; CONSENT=YES+cb.20210328-17-p0.en+FX+667",
}
WEB_MISSES_BEFORE_API = 3


def web_get(url, data=None, extra_headers=None):
    headers = dict(YOUTUBE_WEB_HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
            return response.geturl(), raw.decode(charset, "replace")
    except urllib.error.HTTPError as exc:
        if exc.code >= 500:
            raise WebRetry("HTTP %s" % exc.code) from exc
        raise WebBroken("HTTP %s" % exc.code) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise WebRetry(str(exc)) from exc


def extract_json_after(html, marker):
    idx = html.find(marker)
    if idx < 0:
        return None
    brace = html.find("{", idx)
    if brace < 0:
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(html[brace:])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def extract_ytcfg(html):
    merged = {}
    needle = "ytcfg.set("
    start = 0
    while True:
        idx = html.find(needle, start)
        if idx < 0:
            break
        brace = html.find("{", idx)
        if brace < 0:
            break
        try:
            data, end = json.JSONDecoder().raw_decode(html[brace:])
        except json.JSONDecodeError:
            start = idx + len(needle)
            continue
        if isinstance(data, dict):
            merged.update(data)
        start = brace + max(end, 1)
    return merged


def _consent_wall(url, html):
    lowered = (url or "").lower()
    if "consent.youtube" in lowered or "consent.google" in lowered:
        return True
    sample = html[:5000].lower()
    return "before you continue" in sample and "ytinitialdata" not in sample


def _video_id_from_url(url):
    match = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", url or "")
    if match:
        return match.group(1)
    return None


def _video_id_from_html(html):
    match = re.search(
        r'rel="canonical" href="https://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})"',
        html or "",
    )
    if match:
        return match.group(1)
    player = extract_json_after(html or "", "ytInitialPlayerResponse") or {}
    details = player.get("videoDetails") or {}
    micro = (player.get("microformat") or {}).get("playerMicroformatRenderer") or {}
    live_now = details.get("isLive") or (micro.get("liveBroadcastDetails") or {}).get("isLiveNow")
    video_id = details.get("videoId") or ""
    if live_now and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        return video_id
    return None


def web_video_id(channel_id):
    final, html = web_get(
        "https://www.youtube.com/channel/%s/live" % urllib.parse.quote(channel_id, safe="")
    )
    if _consent_wall(final, html):
        raise WebBroken("consent page")
    video_id = _video_id_from_url(final) or _video_id_from_html(html)
    if video_id:
        return video_id
    if "ytInitialData" not in html and "ytInitialPlayerResponse" not in html:
        raise WebBroken("unexpected page")
    raise WebOffline()


def _live_chat_renderer(initial):
    contents = initial.get("contents") or {}
    renderer = contents.get("liveChatRenderer")
    if renderer:
        return renderer
    conversation = (contents.get("twoColumnWatchNextResults") or {}).get("conversationBar") or {}
    return conversation.get("liveChatRenderer") or {}


def _continuation_from(container):
    for cont in container.get("continuations") or []:
        for key in ("invalidationContinuationData", "timedContinuationData"):
            data = cont.get(key) or {}
            token = data.get("continuation")
            if token:
                timeout = int(data.get("timeoutMs") or 5000)
                return token, min(max(timeout, 1000), 15000)
    items = (
        ((container.get("header") or {}).get("liveChatHeaderRenderer") or {})
        .get("viewSelector", {})
        .get("sortFilterSubMenuRenderer", {})
        .get("subMenuItems")
        or []
    )
    fallback = None
    for item in items:
        token = ((item.get("continuation") or {}).get("reloadContinuationData") or {}).get("continuation")
        if not token:
            continue
        title = str(item.get("title") or "").lower()
        if "top" in title:
            fallback = fallback or token
            continue
        return token, 1000
    if fallback:
        return fallback, 1000
    return None, None


_EMOJI_IMAGE_HOSTS = (
    "https://yt3.ggpht.com/",
    "https://yt3.googleusercontent.com/",
    "https://fonts.gstatic.com/",
    "https://www.youtube.com/s/",
)
# Short names YouTube puts first when they are not the Unicode character name.
_EMOJI_ALIASES = {
    "+1": "\U0001f44d",
    "-1": "\U0001f44e",
    "100": "\U0001f4af",
    "heart": "\u2764\ufe0f",
    "joy": "\U0001f602",
    "red_heart": "\u2764\ufe0f",
    "rofl": "\U0001f923",
    "smile": "\U0001f604",
    "sob": "\U0001f62d",
    "tada": "\U0001f389",
    "thumbsdown": "\U0001f44e",
    "thumbsup": "\U0001f44d",
}
_SHORTCODE_GLYPHS = {}


def _utf16_len(text):
    return sum(2 if ord(char) > 0xFFFF else 1 for char in text)


def _emoji_presentation(char):
    if not char or ord(char) > 0xFFFF:
        return char
    shown = char + "\ufe0f"
    if daybook.emoji_counts(shown) == {shown: 1}:
        return shown
    return char


def _glyph_for_shortcut(shortcut):
    name = str(shortcut or "").strip().lower()
    if name.startswith(":") and name.endswith(":") and len(name) > 2:
        name = name[1:-1]
    name = name.strip().replace("-", "_")
    if not name or not re.fullmatch(r"[a-z0-9_+]+", name):
        return ""
    if name in _SHORTCODE_GLYPHS:
        return _SHORTCODE_GLYPHS[name]
    words = name.replace("_", " ").upper()
    for candidate in (words, words + " SIGN"):
        try:
            char = unicodedata.lookup(candidate)
        except KeyError:
            continue
        shown = _emoji_presentation(char)
        if daybook.emoji_counts(shown) == {shown: 1}:
            _SHORTCODE_GLYPHS[name] = shown
            return shown
    glyph = _EMOJI_ALIASES.get(name, "")
    _SHORTCODE_GLYPHS[name] = glyph
    return glyph


def replace_emoji_shortcuts(text):
    """Turn :rolling_on_the_floor_laughing: into the emoji character."""
    def swap(match):
        glyph = _glyph_for_shortcut(match.group(1))
        return glyph or match.group(0)
    return re.sub(r":([a-z0-9_+-]+):", swap, str(text or ""), flags=re.IGNORECASE)


def _emoji_image_url(url):
    text = str(url or "").strip()
    if text.startswith("//"):
        text = "https:" + text
    if not text.startswith(_EMOJI_IMAGE_HOSTS):
        return ""
    if any(char in text for char in " \t\r\n\"'<>"):
        return ""
    return text


def _youtube_emoji_image(emoji):
    best = ""
    best_width = -1
    for thumb in ((emoji.get("image") or {}).get("thumbnails") or []):
        url = _emoji_image_url((thumb or {}).get("url"))
        if not url:
            continue
        try:
            width = int((thumb or {}).get("width") or 0)
        except (TypeError, ValueError):
            width = 0
        if width >= best_width:
            best = url
            best_width = width
    return best


def _youtube_emoji_label(emoji):
    shortcuts = emoji.get("shortcuts") or []
    if shortcuts:
        return str(shortcuts[0])
    return str(emoji.get("emojiId") or "")


def _youtube_emoji_glyph(emoji):
    emoji_id = str(emoji.get("emojiId") or "")
    if emoji_id and daybook.emoji_counts(emoji_id) == {emoji_id: 1}:
        return emoji_id
    for shortcut in emoji.get("shortcuts") or []:
        glyph = _glyph_for_shortcut(shortcut)
        if glyph:
            return glyph
    return ""


def _youtube_emoji_piece(emoji):
    image = _youtube_emoji_image(emoji)
    if emoji.get("isCustomEmoji") and image:
        return _youtube_emoji_label(emoji), image
    glyph = _youtube_emoji_glyph(emoji)
    if glyph:
        return glyph, ""
    if image:
        return _youtube_emoji_label(emoji), image
    return _youtube_emoji_label(emoji), ""


def _align_message(text, emotes):
    raw = str(text or "").replace("\r", " ").replace("\n", " ")
    stripped = raw.strip()
    if not stripped:
        return "", []
    lead = len(raw) - len(raw.lstrip())
    shift = _utf16_len(raw[:lead])
    published = stripped[:500]
    limit = _utf16_len(published)
    fitted = []
    for emote in emotes or []:
        try:
            start = int(emote.get("start")) - shift
            end = int(emote.get("end")) - shift
        except (TypeError, ValueError):
            continue
        url = _emoji_image_url(emote.get("url"))
        if start < 0 or end < start or end >= limit or not url:
            continue
        fitted.append({"url": url, "start": start, "end": end})
    return published, fitted


def _renderer_message(renderer):
    parts = []
    emotes = []
    units = 0
    for run in (renderer.get("message") or {}).get("runs") or []:
        image = ""
        if run.get("text"):
            chunk = str(run.get("text") or "")
        else:
            emoji = run.get("emoji") or {}
            if not emoji:
                continue
            chunk, image = _youtube_emoji_piece(emoji)
        if not chunk:
            continue
        if image:
            emotes.append({
                "url": image,
                "start": units,
                "end": units + _utf16_len(chunk) - 1,
            })
        parts.append(chunk)
        units += _utf16_len(chunk)
    text = "".join(parts)
    amount = str((renderer.get("purchaseAmountText") or {}).get("simpleText") or "").strip()
    if amount and text:
        prefix = amount + " "
        shift = _utf16_len(prefix)
        text = prefix + text
        for emote in emotes:
            emote["start"] += shift
            emote["end"] += shift
    elif amount:
        text = amount
    return _align_message(text, emotes)


def web_chat_messages(actions):
    found = []
    for action in actions or []:
        item = (action.get("addChatItemAction") or {}).get("item") or {}
        member = daybook.member_name_from_item(item)
        if member:
            renderer = item.get("liveChatMembershipItemRenderer") or {}
            found.append({
                "id": renderer.get("id") or "",
                "author": member,
                "text": "",
                "superChat": "",
                "giftCount": 0,
                "member": True,
            })
            continue
        gift = item.get("liveChatSponsorshipsGiftPurchaseAnnouncementRenderer")
        if gift:
            author = (gift.get("authorName") or {}).get("simpleText") or "YouTube"
            found.append({
                "id": gift.get("id") or "",
                "author": author,
                "text": "",
                "superChat": "",
                "giftCount": daybook.gift_count_from_renderer(gift),
            })
            continue
        if item.get("liveChatSponsorshipsGiftRedemptionAnnouncementRenderer"):
            continue
        paid = item.get("liveChatPaidMessageRenderer")
        renderer = item.get("liveChatTextMessageRenderer") or paid
        if not renderer:
            continue
        text, emotes = _renderer_message(renderer)
        if not text:
            continue
        author = (renderer.get("authorName") or {}).get("simpleText") or "YouTube"
        amount = ""
        if paid:
            amount = (paid.get("purchaseAmountText") or {}).get("simpleText") or ""
        found.append({
            "id": renderer.get("id") or "",
            "author": author,
            "text": text,
            "emotes": emotes,
            "superChat": amount,
            "giftCount": 0,
        })
    return found


def open_web_chat(video_id):
    final, html = web_get("https://www.youtube.com/live_chat?is_popout=1&v=" + urllib.parse.quote(video_id))
    if _consent_wall(final, html):
        raise WebBroken("consent page")
    initial = extract_json_after(html, "ytInitialData")
    ytcfg = extract_ytcfg(html)
    if not initial or not ytcfg:
        raise WebBroken("chat page had no data")
    token, timeout = _continuation_from(_live_chat_renderer(initial))
    api_key = ytcfg.get("INNERTUBE_API_KEY")
    context = ytcfg.get("INNERTUBE_CONTEXT")
    if not token or not api_key or not isinstance(context, dict):
        if "ytInitialData" in html:
            raise WebOffline()
        raise WebBroken("chat page had no continuation")
    return {
        "video_id": video_id,
        "continuation": token,
        "timeout": timeout,
        "api_key": api_key,
        "context": context,
        "client_name": str(ytcfg.get("INNERTUBE_CONTEXT_CLIENT_NAME") or "1"),
        "client_version": str(ytcfg.get("INNERTUBE_CLIENT_VERSION") or ""),
    }


def poll_web_chat(state):
    payload = json.dumps({
        "context": state["context"],
        "continuation": state["continuation"],
    }).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Origin": "https://www.youtube.com",
        "Referer": "https://www.youtube.com/live_chat?v=" + state["video_id"],
        "x-youtube-client-name": state["client_name"],
    }
    if state["client_version"]:
        headers["x-youtube-client-version"] = state["client_version"]
    _final, body = web_get(
        "https://www.youtube.com/youtubei/v1/live_chat/get_live_chat?prettyPrint=false&key="
        + urllib.parse.quote(state["api_key"], safe=""),
        data=payload,
        extra_headers=headers,
    )
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise WebBroken("chat response was not JSON") from exc
    info = ((data or {}).get("continuationContents") or {}).get("liveChatContinuation") if isinstance(data, dict) else None
    if not info:
        raise WebBroken("chat response had no continuation")
    messages = web_chat_messages(info.get("actions"))
    token, timeout = _continuation_from(info)
    if not token:
        raise WebOffline()
    state["continuation"] = token
    state["timeout"] = timeout
    return messages, timeout


def chat_id_for_video(video_id, api_key):
    videos = api_get(
        "https://www.googleapis.com/youtube/v3/videos?"
        + urllib.parse.urlencode({
            "part": "liveStreamingDetails",
            "id": video_id,
            "key": api_key,
        })
    )
    details_items = videos.get("items") or []
    if not details_items:
        return None
    details = details_items[0].get("liveStreamingDetails") or {}
    return details.get("activeLiveChatId")


def find_live_chat(channel_id, api_key):
    search = api_get(
        "https://www.googleapis.com/youtube/v3/search?"
        + urllib.parse.urlencode({
            "part": "id",
            "channelId": channel_id,
            "eventType": "live",
            "type": "video",
            "maxResults": "1",
            "key": api_key,
        })
    )
    items = search.get("items") or []
    if not items:
        return None
    video_id = (items[0].get("id") or {}).get("videoId")
    if not video_id:
        return None
    return chat_id_for_video(video_id, api_key)


def poll_live_chat(hub, chat_id, api_key, page_token):
    params = {
        "liveChatId": chat_id,
        "part": "snippet,authorDetails",
        "maxResults": "200",
        "key": api_key,
    }
    if page_token:
        params["pageToken"] = page_token
    data = api_get(
        "https://www.googleapis.com/youtube/v3/liveChat/messages?"
        + urllib.parse.urlencode(params)
    )
    for item in data.get("items") or []:
        snippet = item.get("snippet") or {}
        kind = snippet.get("type") or ""
        author = (item.get("authorDetails") or {}).get("displayName") or "YouTube"
        if kind == "membershipGiftingEvent":
            details = snippet.get("membershipGiftingDetails") or {}
            count = details.get("giftMembershipsCount") or 0
            if hub.daybook.add_memberships(author, count):
                hub.announce_support("youtube", support_notice("membership", author, count), money=True)
            hub.announce_rewards()
            continue
        if kind == "newSponsorEvent":
            if author and author != "YouTube" and hub.daybook.add_member(author):
                hub.announce_support("youtube", support_notice("member", author), money=True)
            continue
        if kind == "giftMembershipReceivedEvent":
            continue
        if kind not in ("textMessageEvent", "superChatEvent"):
            continue
        if kind == "superChatEvent":
            details = snippet.get("superChatDetails") or {}
            hub.daybook.add_super_chat(author, details.get("amountDisplayString") or "")
        hub.emit_chat(
            "youtube",
            item.get("id") or "",
            author,
            "",
            replace_emoji_shortcuts(snippet.get("displayMessage") or ""),
            [],
            money=(kind == "superChatEvent"),
        )
    wait_ms = int(data.get("pollingIntervalMillis") or 5000)
    return data.get("nextPageToken") or page_token, max(wait_ms, 1000)


def wait_for_youtube(stop, checks, seconds):
    remaining = seconds
    while remaining > 0:
        if stop.is_set():
            return "stop"
        if not checks.is_set():
            return "pause"
        step = 0.5 if remaining > 0.5 else remaining
        if stop.wait(step):
            return "stop"
        remaining -= step
    if stop.is_set():
        return "stop"
    if not checks.is_set():
        return "pause"
    return "ready"


def run_web_session(hub, stop, state):
    misses = 0
    while not stop.is_set():
        if not hub.youtube_checks.is_set():
            return "pause"
        try:
            messages, wait_ms = poll_web_chat(state)
        except WebOffline:
            return "ended"
        except WebBroken:
            return "broken"
        except WebRetry:
            misses += 1
            if misses >= WEB_MISSES_BEFORE_API:
                return "retry"
            if wait_for_youtube(stop, hub.youtube_checks, 10) == "stop":
                return "stop"
            continue
        misses = 0
        for item in messages:
            if item.get("superChat"):
                hub.daybook.add_super_chat(item["author"], item["superChat"])
            if item.get("giftCount") and hub.daybook.add_memberships(item["author"], item["giftCount"]):
                hub.announce_support("youtube", support_notice("membership", item["author"], item["giftCount"]), money=True)
            if item.get("member") and hub.daybook.add_member(item["author"]):
                hub.announce_support("youtube", support_notice("member", item["author"]), money=True)
            if item.get("text"):
                hub.emit_chat(
                    "youtube",
                    item["id"],
                    item["author"],
                    "",
                    item["text"],
                    item.get("emotes") or [],
                    money=bool(item.get("superChat")),
                )
            else:
                hub.announce_rewards()
        log("YouTube website feed waiting %d ms" % wait_ms)
        outcome = wait_for_youtube(stop, hub.youtube_checks, wait_ms / 1000)
        if outcome == "stop":
            return "stop"
        if outcome == "pause":
            return "pause"
    return "stop"


def run_api_session(hub, stop, chat_id, api_key, quota):
    token = None
    while not stop.is_set():
        if not hub.youtube_checks.is_set():
            return "pause"
        try:
            token, wait_ms = poll_live_chat(hub, chat_id, api_key, token)
        except ApiError as exc:
            log("YouTube chat failed: %s" % exc.short())
            if exc.ended:
                return "ended"
            if exc.quota:
                quota["until"] = time.monotonic() + YOUTUBE_QUOTA_WAIT
                hub.set_feed_alert(
                    "error",
                    "YouTube chat is down. The API quota was hit. The website feed will be tried again in 15 minutes.",
                )
                return "pause"
            if wait_for_youtube(stop, hub.youtube_checks, 10) == "stop":
                return "stop"
            continue
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            log("YouTube chat failed: %s" % exc)
            if wait_for_youtube(stop, hub.youtube_checks, 10) == "stop":
                return "stop"
            continue
        log("YouTube API feed waiting %d ms" % wait_ms)
        outcome = wait_for_youtube(stop, hub.youtube_checks, wait_ms / 1000)
        if outcome == "stop":
            return "stop"
        if outcome == "pause":
            return "pause"
    return "stop"


def use_api_chat(hub, stop, quota, video_id, reason, status):
    api_key = hub.config["youtubeApiKey"]
    channel = hub.config["youtubeChannelId"]
    reason = reason or "website feed"
    if not api_key:
        note_youtube_fallback(
            status,
            "down",
            "YouTube chat is down. The website feed failed (%s). No API key is set." % reason,
            hub,
        )
        if wait_for_youtube(stop, hub.youtube_checks, YOUTUBE_OFFLINE_WAIT) == "stop":
            return "stop"
        return "wait"
    note_youtube_fallback(
        status,
        "api",
        "YouTube chat switched to the API. This spends quota. The website feed failed (%s)." % reason,
        hub,
    )
    try:
        if video_id:
            chat_id = chat_id_for_video(video_id, api_key)
        else:
            chat_id = find_live_chat(channel, api_key)
    except ApiError as exc:
        log("YouTube lookup failed: %s" % exc.short())
        if exc.quota:
            quota["until"] = time.monotonic() + YOUTUBE_QUOTA_WAIT
        elif wait_for_youtube(stop, hub.youtube_checks, YOUTUBE_OFFLINE_WAIT) == "stop":
            return "stop"
        return "wait"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log("YouTube lookup failed: %s" % exc)
        if wait_for_youtube(stop, hub.youtube_checks, YOUTUBE_OFFLINE_WAIT) == "stop":
            return "stop"
        return "wait"
    if not chat_id:
        log("YouTube is not live. Checking again in 2 minutes.")
        if wait_for_youtube(stop, hub.youtube_checks, YOUTUBE_OFFLINE_WAIT) == "stop":
            return "stop"
        return "wait"
    log("YouTube live chat connected through the API.")
    outcome = run_api_session(hub, stop, chat_id, api_key, quota)
    if outcome == "ended":
        log("YouTube live chat ended. Looking for the next stream.")
        if wait_for_youtube(stop, hub.youtube_checks, 30) == "stop":
            return "stop"
        return "wait"
    return outcome


def youtube_loop(hub, stop):
    channel = hub.config["youtubeChannelId"]
    api_key = hub.config["youtubeApiKey"]
    if not channel:
        log("YouTube off.")
        return
    if api_key:
        log("YouTube watching %s" % channel)
    else:
        log("YouTube watching %s from the website. No API key, so there is no fallback." % channel)
    announced = None
    quota = {"until": 0}
    web_misses = 0
    fallback = {"mode": "web"}
    while not stop.is_set():
        if not hub.youtube_checks.is_set():
            if announced != "paused":
                log("YouTube checks paused until OBS is streaming or recording.")
                announced = "paused"
            hub.youtube_checks.wait(1)
            continue
        if announced != "on":
            log("YouTube checks on.")
            announced = "on"
        now = time.monotonic()
        if now < quota["until"]:
            if wait_for_youtube(stop, hub.youtube_checks, quota["until"] - now) == "stop":
                return
            continue
        video_id = None
        try:
            video_id = web_video_id(channel)
            state = open_web_chat(video_id)
        except WebOffline:
            web_misses = 0
            recovered = fallback["mode"] != "web"
            fallback["mode"] = "web"
            hub.set_feed_alert("", "")
            if recovered:
                log("YouTube website feed is working again.")
            log("YouTube is not live. Checking again in 2 minutes.")
            if wait_for_youtube(stop, hub.youtube_checks, YOUTUBE_OFFLINE_WAIT) == "stop":
                return
            continue
        except WebBroken as exc:
            web_misses = 0
            if use_api_chat(hub, stop, quota, video_id, str(exc), fallback) == "stop":
                return
            continue
        except WebRetry as exc:
            web_misses += 1
            if web_misses < WEB_MISSES_BEFORE_API:
                log("YouTube website feed unavailable: %s" % exc)
                if wait_for_youtube(stop, hub.youtube_checks, 10) == "stop":
                    return
                continue
            web_misses = 0
            if use_api_chat(hub, stop, quota, video_id, "repeated connection errors", fallback) == "stop":
                return
            continue
        web_misses = 0
        recovered = fallback["mode"] != "web"
        fallback["mode"] = "web"
        hub.set_feed_alert("", "")
        if video_id:
            hub.daybook.note_broadcast("youtube", video_id, "")
        log("YouTube chat is back on the website feed." if recovered else "YouTube chat from the website.")
        outcome = run_web_session(hub, stop, state)
        if outcome == "stop":
            return
        if outcome == "pause":
            continue
        if outcome == "broken":
            if use_api_chat(hub, stop, quota, video_id, "chat feed changed", fallback) == "stop":
                return
            continue
        if outcome == "retry":
            if use_api_chat(hub, stop, quota, video_id, "repeated connection errors", fallback) == "stop":
                return
            continue
        log("YouTube live chat ended. Looking for the next stream.")
        if wait_for_youtube(stop, hub.youtube_checks, 30) == "stop":
            return


def ws_handshake(host):
    raw = socket.create_connection((host, 443), timeout=20)
    context = ssl.create_default_context()
    sock = context.wrap_socket(raw, server_hostname=host)
    key = os.urandom(16)
    request = (
        "GET / HTTP/1.1\r\n"
        "Host: %s\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        "Sec-WebSocket-Key: %s\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "\r\n"
    ) % (host, base64.b64encode(key).decode("ascii"))
    sock.sendall(request.encode("ascii"))
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            sock.close()
            raise ConnectionError("Twitch closed during the websocket handshake")
        buf += chunk
        if len(buf) > 65536:
            sock.close()
            raise ConnectionError("Twitch handshake was too large")
    header, leftover = buf.split(b"\r\n\r\n", 1)
    status = header.split(b"\r\n", 1)[0]
    if b" 101 " not in status:
        sock.close()
        raise ConnectionError(status.decode("ascii", "replace"))
    sock.settimeout(360)
    return sock, leftover


def ws_pong(sock, payload):
    if len(payload) > 125:
        payload = payload[:125]
    mask = os.urandom(4)
    masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    sock.sendall(bytes([0x8A, 0x80 | len(payload)]) + mask + masked)


def ws_send(sock, text):
    payload = text.encode("utf-8")
    mask = os.urandom(4)
    header = bytearray([0x81])
    length = len(payload)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header += struct.pack("!H", length)
    else:
        header.append(0x80 | 127)
        header += struct.pack("!Q", length)
    masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    sock.sendall(bytes(header) + mask + masked)


def pop_frames(buf):
    frames = []
    index = 0
    while True:
        if len(buf) - index < 2:
            break
        first = buf[index]
        second = buf[index + 1]
        opcode = first & 0x0F
        masked = (second & 0x80) != 0
        length = second & 0x7F
        pos = index + 2
        if length == 126:
            if len(buf) - pos < 2:
                break
            length = struct.unpack("!H", buf[pos:pos + 2])[0]
            pos += 2
        elif length == 127:
            if len(buf) - pos < 8:
                break
            length = struct.unpack("!Q", buf[pos:pos + 8])[0]
            pos += 8
        mask = b""
        if masked:
            if len(buf) - pos < 4:
                break
            mask = buf[pos:pos + 4]
            pos += 4
        if len(buf) - pos < length:
            break
        payload = bytearray(buf[pos:pos + length])
        if masked:
            for offset, value in enumerate(payload):
                payload[offset] = value ^ mask[offset % 4]
        fin = (first & 0x80) != 0
        frames.append((opcode, fin, bytes(payload)))
        index = pos + length
    return frames, buf[index:]


def twitch_loop(hub, stop):
    channel = hub.config["twitchChannel"]
    if not channel:
        log("Twitch off.")
        return
    delay = 2
    while not stop.is_set():
        sock = None
        try:
            sock, pending = ws_handshake(TWITCH_HOST)
            nick = "justinfan%d" % random.randint(10000, 99999)
            # Twitch reads one IRC command per websocket message. A single
            # frame with several lines is parsed as one CAP request, so PASS,
            # NICK, and JOIN never register and the socket closes at 30s.
            for command in (
                "CAP REQ :twitch.tv/tags twitch.tv/commands",
                "PASS SCHMOOPIIE",
                "NICK %s" % nick,
                "JOIN #%s" % channel,
            ):
                ws_send(sock, command + "\r\n")
            log("Twitch joined #%s" % channel)
            hub.badges.load_global()
            delay = 2
            buf = pending
            line_buf = ""
            fragment = None
            while not stop.is_set():
                frames, buf = pop_frames(buf)
                if not frames:
                    try:
                        chunk = sock.recv(4096)
                    except socket.timeout:
                        raise ConnectionError("Twitch connection timed out")
                    if not chunk:
                        raise ConnectionError("Twitch connection closed")
                    buf += chunk
                    continue
                for opcode, fin, payload in frames:
                    if opcode == 0x9:
                        ws_pong(sock, payload)
                        continue
                    if opcode == 0x8:
                        raise ConnectionError("Twitch closed the websocket")
                    if opcode == 0x1:
                        fragment = payload
                    elif opcode == 0x0 and fragment is not None:
                        fragment += payload
                    else:
                        continue
                    if fin and fragment is not None:
                        line_buf += fragment.decode("utf-8", "replace")
                        fragment = None
                        while "\n" in line_buf:
                            line, line_buf = line_buf.split("\n", 1)
                            line = line.rstrip("\r")
                            if line:
                                handle_irc_line(hub, sock, line)
        except (OSError, ConnectionError, ssl.SSLError, ValueError) as exc:
            log("Twitch disconnected: %s" % exc)
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        if stop.wait(delay):
            return
        delay = min(delay * 2, 30)


def handle_usernotice(hub, tags):
    try:
        _handle_usernotice(hub, tags)
    finally:
        hub.announce_rewards()


def _handle_usernotice(hub, tags):
    kind = tags.get("msg-id") or ""
    login = tags.get("login") or ""
    name = tags.get("display-name") or login or "Anonymous"
    hidden = hub.config["hideNames"]
    if name_key(name) in hidden or name_key(login) in hidden:
        return
    if kind in ("sub", "resub", "giftpaidupgrade", "primepaidupgrade"):
        if hub.daybook.add_self_sub(login, name):
            hub.announce_support("twitch", support_notice("subscriber", name), money=True)
        return
    if kind == "submysterygift":
        raw = tags.get("msg-param-mass-gift-count") or "0"
        count = int(raw) if str(raw).isdigit() else 0
        if hub.daybook.add_gift_subs(login, name, count, tags.get("msg-param-origin-id") or "", True):
            hub.announce_support("twitch", support_notice("sub", name, count), money=True)
        return
    if kind == "raid":
        raw = tags.get("msg-param-viewerCount") or "0"
        viewers = int(raw) if str(raw).isdigit() else 0
        if hub.daybook.add_raid(login, name, viewers):
            hub.announce_support("twitch", support_notice("raid", name, viewers))
        return
    if kind == "charitydonation":
        text = daybook.donation_text(
            tags.get("msg-param-donation-amount"),
            tags.get("msg-param-donation-currency"),
            tags.get("msg-param-exponent"),
        )
        if text:
            hub.daybook.add_donation(name, text, "twitch")
            hub.announce_support("twitch", support_notice("donation", name, detail=text), money=True)
        return
    if kind in ("subgift", "anonsubgift"):
        giver = name if kind == "subgift" else "Anonymous"
        giver_login = login if kind == "subgift" else ""
        if hub.daybook.add_gift_subs(
            giver_login,
            giver,
            1,
            tags.get("msg-param-origin-id") or "",
            False,
        ):
            hub.announce_support("twitch", support_notice("sub", giver, 1), money=True)


def handle_irc_line(hub, sock, line):
    head = line
    if head.startswith("@"):
        parts = head.split(" ", 1)
        head = parts[1] if len(parts) > 1 else ""
    if head.startswith("PING"):
        pong_arg = head.split(" ", 1)[1] if " " in head else ":tmi.twitch.tv"
        ws_send(sock, "PONG %s\r\n" % pong_arg)
        return
    tags, prefix, cmd, params = parse_irc_line(line)
    hub.badges.note_room(tags.get("room-id"))
    command = cmd.upper()
    if command == "PRIVMSG":
        parsed = parse_privmsg(line)
        if not parsed:
            return
        hub.badges.note_room(parsed.get("room_id"))
        hub.emit_chat(
            "twitch",
            parsed["id"],
            parsed["name"],
            parsed["color"],
            parsed["text"],
            parsed["emotes"],
            parsed.get("login") or "",
            parsed.get("bits") or 0,
            hub.badges.resolve(parsed.get("badges")),
        )
        return
    if command == "USERNOTICE":
        handle_usernotice(hub, tags)
        return
    if command == "NOTICE" and params:
        log("Twitch: %s" % params[-1])
        return
    if command == "RECONNECT":
        raise ConnectionError("Twitch requested reconnect")


def album_tracks():
    folder = ALBUM_DIR
    if not os.path.isdir(folder):
        return []
    names = []
    for name in os.listdir(folder):
        if album_track_path(name):
            names.append(name)
    names.sort(key=str.lower)
    return names


def album_track_path(name):
    base = os.path.basename(str(name or ""))
    if not base or base != str(name or "") or base in (".", ".."):
        return ""
    ext = os.path.splitext(base)[1].lower()
    if ext not in ALBUM_TYPES:
        return ""
    folder = os.path.abspath(ALBUM_DIR)
    path = os.path.abspath(os.path.join(folder, base))
    try:
        if os.path.commonpath([folder, path]) != folder:
            return ""
    except ValueError:
        return ""
    if not os.path.isfile(path):
        return ""
    return path


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/chat.html":
            self.serve_static("chat.html", "text/html; charset=utf-8")
            return
        if path == "/chat.css":
            self.serve_static("chat.css", "text/css; charset=utf-8")
            return
        if path == "/endscreen.html":
            self.serve_static("endscreen.html", "text/html; charset=utf-8")
            return
        if path == "/endscreen.css":
            self.serve_static("endscreen.css", "text/css; charset=utf-8")
            return
        if path == "/rewardalert.html":
            self.serve_static("rewardalert.html", "text/html; charset=utf-8")
            return
        if path == "/rewardalert.css":
            self.serve_static("rewardalert.css", "text/css; charset=utf-8")
            return
        if path == "/anton.ttf":
            self.serve_font()
            return
        if path == "/trophy.png":
            self.serve_static("trophy.png", "image/png")
            return
        if path == "/sounds/swipe.mp3":
            self.serve_abs(os.path.join(PARENT, "alerts", "sounds", "swipe.mp3"), "audio/mpeg")
            return
        if path == "/config.js":
            self.serve_abs(os.path.join(PARENT, "config.js"), "text/javascript; charset=utf-8")
            return
        if path == "/theme.js":
            self.serve_abs(os.path.join(PARENT, "layouts", "theme.js"), "text/javascript; charset=utf-8")
            return
        if path == "/effects.js":
            self.serve_abs(os.path.join(PARENT, "layouts", "effects.js"), "text/javascript; charset=utf-8")
            return
        if path == "/album":
            self.serve_album()
            return
        if path == "/album/track":
            self.serve_album_track()
            return
        if path == "/stats":
            self.serve_stats()
            return
        if path == "/credit":
            self.serve_credit()
            return
        if path == "/moment-clip":
            self.serve_moment_clip()
            return
        if path == "/moment-result":
            self.serve_moment_result()
            return
        if path == "/moment-gate":
            self.serve_moment_gate()
            return
        if path == "/moment-note":
            self.serve_moment_note()
            return
        if path == "/perks":
            self.serve_perks()
            return
        reward = reward_route(path)
        if reward is not None:
            self.serve_reward(*reward)
            return
        if path == "/health":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/events":
            self.serve_events()
            return
        self.send_error(404)

    def serve_credit(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        kind = ((query.get("kind") or [""])[0] or "").strip().lower()
        name = ((query.get("name") or [""])[0] or "").strip()
        hidden = hub.config.get("hideNames") or set()
        if name and name_key(name) not in hidden and name.casefold() != "anonymous":
            noted = False
            platform = ""
            text = ""
            if kind == "follow":
                noted = hub.daybook.add_follow(name)
                platform, text = "twitch", support_notice("follow", name)
                money = False
            elif kind == "subscriber":
                noted = hub.daybook.add_youtube_subscriber(name)
                platform, text = "youtube", support_notice("subscriber", name)
                money = True
            elif kind == "sub":
                noted = hub.daybook.add_self_sub("", name)
                platform, text = "twitch", support_notice("subscriber", name)
                money = True
            elif kind == "member":
                noted = hub.daybook.add_member(name)
                platform, text = "youtube", support_notice("member", name)
                money = True
            else:
                money = False
            if noted:
                hub.announce_support(platform, text, money=money)
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_moment_clip(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        ok = ((query.get("ok") or [""])[0] or "").strip().casefold()
        name = ((query.get("name") or [""])[0] or "").strip()
        title = ((query.get("title") or [""])[0] or "").strip()
        url = ((query.get("url") or [""])[0] or "").strip()
        if ok in ("true", "1", "yes"):
            hub.daybook.note_moment_clip(name, title, url)
        payload = {"message": ""}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_moment_result(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        name = ((query.get("name") or [""])[0] or "").strip()
        title = ((query.get("title") or [""])[0] or "").strip()
        payload = {"message": hub.daybook.moment_result(name, title) or ""}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_moment_gate(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        platform = ((query.get("platform") or ["twitch"])[0] or "twitch").strip().lower()
        user = ((query.get("user") or [""])[0] or "").strip()
        display = ((query.get("display") or [""])[0] or "").strip()
        title = ((query.get("title") or [""])[0] or "").strip()
        result = hub.daybook.moment_gate(platform, user, display, title)
        payload = {
            "clip": result.get("clip") or "no",
            "message": result.get("message") or "",
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_moment_note(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        platform = ((query.get("platform") or ["twitch"])[0] or "twitch").strip()
        user = ((query.get("user") or [""])[0] or "").strip()
        display = ((query.get("display") or [""])[0] or "").strip()
        title = ((query.get("title") or [""])[0] or "").strip()
        payload = {"message": hub.daybook.moment_notice(platform, user, display, title)}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_perks(self):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        platform = ((query.get("platform") or [""])[0] or "").strip()
        user = ((query.get("user") or [""])[0] or "").strip()
        display = ((query.get("display") or [""])[0] or "").strip()
        payload = {"message": hub.daybook.perk_message(platform, user, display)}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_reward(self, category, item):
        hub = getattr(self.server, "hub", None)
        if hub is None:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        platform = ((query.get("platform") or [""])[0] or "").strip()
        user = ((query.get("user") or [""])[0] or "").strip()
        display = ((query.get("display") or [""])[0] or "").strip()
        settings = hub.config.get("rewards") or {}
        items = (settings.get("items") or {}).get(category) or []
        minutes = (settings.get("minutes") or {}).get(category) or 0
        answer = hub.daybook.grant_reward(
            category, item, platform, user, display, items, minutes
        )
        owner_message = ""
        if answer == "no":
            owner_message = hub.daybook.reward_owner_message(
                category, platform, user, display
            )
        payload = reward_payload(answer, item, owner_message)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_font(self):
        path = os.path.join(PARENT, "fonts", "Anton-Regular.ttf")
        try:
            with open(path, "rb") as handle:
                body = handle.read()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "font/ttf")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def serve_stats(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        day = ((query.get("day") or [""])[0] or "").strip()
        snap = self.server.hub.daybook.snapshot(day or None)
        if snap is None:
            self.send_error(404)
            return
        body = json.dumps(snap, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def serve_album(self):
        body = json.dumps({"tracks": album_tracks()}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def serve_album_track(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        name = ((query.get("name") or [""])[0] or "").strip()
        path = album_track_path(name)
        if not path:
            self.send_error(404)
            return
        ext = os.path.splitext(path)[1].lower()
        try:
            handle = open(path, "rb")
        except OSError:
            self.send_error(404)
            return
        try:
            size = os.path.getsize(path)
            self.send_response(200)
            self.send_header("Content-Type", ALBUM_TYPES.get(ext, "application/octet-stream"))
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            while True:
                chunk = handle.read(64 * 1024)
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except OSError:
                    break
        finally:
            handle.close()

    def serve_static(self, name, content_type):
        self.serve_abs(os.path.join(ROOT, name), content_type)

    def serve_abs(self, path, content_type):
        try:
            with open(path, "rb") as handle:
                body = handle.read()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def write_chunk(self, payload):
        self.wfile.write(b"%X\r\n" % len(payload))
        self.wfile.write(payload)
        self.wfile.write(b"\r\n")
        self.wfile.flush()

    def serve_events(self):
        hub = self.server.hub
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.close_connection = True
        sub = queue.Queue(maxsize=200)
        with hub.sub_lock:
            hub.subscribers.append(sub)
        try:
            self.write_chunk(("data: %s\n\n" % hub.hello()).encode("utf-8"))
            while not self.server.stop.is_set():
                try:
                    raw = sub.get(timeout=15)
                except queue.Empty:
                    self.write_chunk(b":\n\n")
                    continue
                self.write_chunk(("data: %s\n\n" % raw).encode("utf-8"))
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
            pass
        finally:
            with hub.sub_lock:
                if sub in hub.subscribers:
                    hub.subscribers.remove(sub)


class QuietHTTPServer(ThreadingHTTPServer):
    """A browser source closes its socket when the scene hides it. That is not a crash."""

    def handle_error(self, request, client_address):
        error = sys.exc_info()[1]
        if isinstance(error, (ConnectionError, BrokenPipeError, TimeoutError)):
            return
        super().handle_error(request, client_address)


class Service:
    def __init__(self):
        self.stop_event = threading.Event()
        self.ready = threading.Event()
        self.youtube_checks = threading.Event()
        self.youtube_checks.set()
        self.server = None
        self.thread = None
        self.error = None
        self._pending_live = None
        self._pending_stream_start = None

    def set_stream_open(self, live):
        server = self.server
        hub = getattr(server, "hub", None) if server is not None else None
        if hub is None:
            self._pending_live = bool(live)
            return
        hub.daybook.set_live(bool(live))
        if live:
            hold_login, remove_login = hub.daybook.open_vip()
            hub.vips.replace(remove_login, hold_login)
        else:
            hub.vips.clear(hub.daybook.release_vip())

    def mark_stream_started(self):
        """OBS reported Start Streaming. That clock is the one moment links use."""
        when = daybook.utc_now()
        server = self.server
        hub = getattr(server, "hub", None) if server is not None else None
        if hub is None:
            self._pending_stream_start = when
            return when
        saved = hub.daybook.note_obs_start(when)
        self._pending_stream_start = None
        return saved or when

    def start(self, config=None, youtube_checks=True, collect=None):
        config = config or load_config()
        if youtube_checks:
            self.youtube_checks.set()
        else:
            self.youtube_checks.clear()
        ThreadingHTTPServer.allow_reuse_address = True

        def run():
            try:
                self.server = QuietHTTPServer((config["host"], config["port"]), Handler)
            except OSError as exc:
                self.error = exc
                self.ready.set()
                return
            hub = Hub(config, self.youtube_checks)
            if collect is None:
                hub.daybook.arm(True)
            else:
                hub.daybook.arm(False)
                if collect or self._pending_live:
                    hub.daybook.set_live(True)
            if self._pending_stream_start:
                hub.daybook.set_live(True)
                hub.daybook.note_obs_start(self._pending_stream_start)
                self._pending_stream_start = None
            self.server.hub = hub
            self.server.stop = self.stop_event
            self.server.daemon_threads = True
            for target, name in (
                (twitch_loop, "twitch"),
                (youtube_loop, "youtube"),
                (stats_loop, "stats"),
            ):
                threading.Thread(target=target, args=(hub, self.stop_event), name=name, daemon=True).start()
            log("Chat combiner on http://%s:%s/events" % (config["host"], config["port"]))
            self.ready.set()
            try:
                self.server.serve_forever()
            finally:
                self.stop_event.set()
                try:
                    self.server.server_close()
                except OSError:
                    pass

        self.thread = threading.Thread(target=run, name="chat-combiner", daemon=True)
        self.thread.start()
        self.ready.wait(5)
        if self.error:
            raise self.error
        return self

    def stop(self):
        self.stop_event.set()
        server = self.server
        hub = getattr(server, "hub", None) if server is not None else None
        if hub is not None:
            hub.vips.clear(hub.daybook.release_vip())
            hub.vips.join(3)
        if server is not None:
            server.shutdown()
        thread = self.thread
        if thread is not None:
            thread.join(timeout=3)


def stats_loop(hub, stop):
    while not stop.is_set():
        try:
            hub.daybook.poll(hub.config)
        except Exception as exc:
            log("Stats poll failed: %s" % exc)
        if stop.wait(60):
            return


def main():
    service = Service()
    try:
        service.start()
        log("Point chat.html at that address. Ctrl+C stops the combiner.")
        while service.thread is not None and service.thread.is_alive():
            service.thread.join(0.5)
    except KeyboardInterrupt:
        log("Stopping.")
    finally:
        service.stop()


if __name__ == "__main__":
    main()
