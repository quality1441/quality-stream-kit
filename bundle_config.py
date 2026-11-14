"""Shared setup for the QAULITY OBS bundle.

config.json is the streamer's file and stays out of git.
config.example.json is the copy they start from.
"""

import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(ROOT, "config.json")
EXAMPLE_PATH = os.path.join(ROOT, "config.example.json")
BRAND_JS = os.path.join(ROOT, "config.js")

DEFAULT_COLORS = ["#e06aa8", "#e2ac2b", "#49b7ef"]
SHAPE_NAMES = ("circle", "square", "triangle")
SHAPE_SHOWS = ("individually", "together", "both")
SHAPE_WHERE = ("center", "float", "both")
NOW_PLAYING = ("letters", "line", "solid", "glow")

DEFAULT_HIDE_NAMES = [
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
]


def _read_json(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit("Config must be a JSON object: %s" % path)
    return data


def _hex(value):
    text = str(value or "").strip()
    if len(text) == 4 and text[0] == "#":
        text = "#" + "".join(ch * 2 for ch in text[1:])
    if len(text) != 7 or text[0] != "#":
        return ""
    try:
        int(text[1:], 16)
    except ValueError:
        return ""
    return text.lower()


def _flag(value, fallback):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        word = value.strip().lower()
        if word in ("true", "on", "yes", "1"):
            return True
        if word in ("false", "off", "no", "0"):
            return False
    return fallback


def _count(raw, key, fallback, limit):
    try:
        number = int(raw.get(key) if raw.get(key) is not None else fallback)
    except (TypeError, ValueError):
        number = fallback
    return max(0, min(number, limit))


def theme_from(data):
    raw = data.get("theme") if isinstance(data.get("theme"), dict) else {}
    colors = []
    incoming = raw.get("colors")
    if isinstance(incoming, list):
        for item in incoming:
            color = _hex(item)
            if color:
                colors.append(color)
            if len(colors) >= 8:
                break
    if not colors:
        colors = list(DEFAULT_COLORS)

    shapes = []
    incoming_shapes = raw.get("shapes")
    if incoming_shapes is None:
        shapes = list(SHAPE_NAMES)
    elif isinstance(incoming_shapes, list):
        for item in incoming_shapes:
            name = str(item or "").strip().lower()
            if name in SHAPE_NAMES and name not in shapes:
                shapes.append(name)

    show = str(raw.get("shapeShow") or "both").strip().lower()
    if show not in SHAPE_SHOWS:
        show = "both"
    where = str(raw.get("shapeWhere") or "both").strip().lower()
    if where not in SHAPE_WHERE:
        where = "both"
    playing = str(raw.get("nowPlaying") or "letters").strip().lower()
    if playing not in NOW_PLAYING:
        playing = "letters"
    try:
        seconds = float(raw.get("shapeCycleSeconds") if raw.get("shapeCycleSeconds") is not None else 10)
    except (TypeError, ValueError):
        seconds = 10.0
    seconds = max(2.0, min(seconds, 120.0))
    if seconds == int(seconds):
        seconds = int(seconds)
    background = _hex(raw.get("background")) or "#07080a"
    return {
        "colors": colors,
        "colorWheel": _flag(raw.get("colorWheel"), True),
        "background": background,
        "shapes": shapes,
        "shapeShow": show,
        "shapeCycle": _flag(raw.get("shapeCycle"), True),
        "shapeSpin": _flag(raw.get("shapeSpin"), True),
        "shapeWhere": where,
        "shapeCycleSeconds": seconds,
        "collision": _flag(raw.get("collision"), True),
        "collisionClear": _flag(raw.get("collisionClear"), True),
        "orbs": _flag(raw.get("orbs"), True),
        "orbCount": _count(raw, "orbCount", 9, 24),
        "orbRandom": _flag(raw.get("orbRandom"), False),
        "motes": _flag(raw.get("motes"), True),
        "moteCount": _count(raw, "moteCount", 22, 80),
        "glow": _flag(raw.get("glow"), True),
        "nowPlaying": playing,
    }


def load():
    if os.path.isfile(CONFIG_PATH):
        data = _read_json(CONFIG_PATH)
    elif os.path.isfile(EXAMPLE_PATH):
        data = _read_json(EXAMPLE_PATH)
    else:
        data = {}
    return normalize(data)


def normalize(data):
    ports = data.get("ports") if isinstance(data.get("ports"), dict) else {}

    def port(value, fallback):
        try:
            number = int(value)
        except (TypeError, ValueError):
            number = fallback
        if number < 1 or number > 65535:
            return fallback
        return number

    names = data.get("musicSources")
    if not isinstance(names, list) or not names:
        names = ["LoFi", "High Intensity"]
    music = []
    for name in names:
        text = str(name or "").strip()
        if text and text not in music:
            music.append(text)

    tagline = data.get("tagline")
    if not isinstance(tagline, list):
        tagline = ["MODS", "STREAMS", "VIDEOS"]
    tagline = [str(item).strip() for item in tagline if str(item).strip()]

    hide = data.get("hideNames")
    if hide is None:
        hide = list(DEFAULT_HIDE_NAMES)
    elif not isinstance(hide, list):
        hide = list(DEFAULT_HIDE_NAMES)

    host = str(data.get("host") or "127.0.0.1").strip()
    if host == "localhost":
        host = "127.0.0.1"
    if host not in ("127.0.0.1", "::1"):
        host = "127.0.0.1"

    try:
        max_lines = int(data.get("maxLines") or 50)
    except (TypeError, ValueError):
        max_lines = 50

    return {
        "channelName": str(data.get("channelName") or "QAULITY").strip() or "QAULITY",
        "channelMark": str(data.get("channelMark") or "tv").strip(),
        "tagline": tagline or ["MODS", "STREAMS", "VIDEOS"],
        "host": host,
        "twitchChannel": str(data.get("twitchChannel") or "").strip().lstrip("#").lower(),
        "youtubeChannelId": str(data.get("youtubeChannelId") or "").strip(),
        "youtubeApiKey": str(data.get("youtubeApiKey") or "").strip(),
        "ports": {
            "chat": port(ports.get("chat", data.get("port")), 8765),
            "alerts": port(ports.get("alerts"), 8766),
            "music": port(ports.get("music"), 8767),
        },
        "musicSources": music,
        "maxLines": max(1, min(max_lines, 200)),
        "hideCommands": bool(data.get("hideCommands", True)),
        "hideNames": hide,
        "theme": theme_from(data),
    }


def write_brand_js():
    """Refresh config.js from config.json when the streamer has one."""
    if not os.path.isfile(CONFIG_PATH):
        return False
    cfg = load()
    payload = {
        "channelName": cfg["channelName"],
        "channelMark": cfg["channelMark"],
        "tagline": cfg["tagline"],
        "theme": cfg["theme"],
    }
    text = "window.QAULITY_CONFIG = %s;\n" % json.dumps(payload, ensure_ascii=False)
    current = ""
    if os.path.isfile(BRAND_JS):
        with open(BRAND_JS, encoding="utf-8") as handle:
            current = handle.read()
    if current == text:
        return False
    tmp = BRAND_JS + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, BRAND_JS)
    return True
