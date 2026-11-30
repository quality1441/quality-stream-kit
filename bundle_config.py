"""Shared setup for the Quality Stream Kit bundle.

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
SHAPE_NAMES = ("circle", "square", "triangle", "diamond", "pentagon", "hexagon", "star")
DEFAULT_SHAPES = ("circle", "square", "triangle")
SHAPE_SHOWS = ("individually", "together", "both")
SHAPE_WHERE = ("center", "float", "both")
NOW_PLAYING = ("letters", "line", "solid", "pulse")
NOW_PLAYING_ALIASES = {"glow": "pulse"}
PERK_KEYS = ("bits", "donations", "gifts", "chat")
DEFAULT_PERK_TITLES = {
    "bits": "VIP for the day",
    "donations": "Voice changer",
    "gifts": "Background effect",
    "chat": "Soundboard",
}
DEFAULT_PERK_LINES = {
    "bits": "VIP for the day.",
    "donations": "Voice changer: !chipmunk !trailer !radio !barbarian !villager !chords !captain !meow !cave.",
    "gifts": "Background effect: !running !zombie !loading !fire !explosion !troll !rain !cheers !lightning !snow !down.",
    "chat": "Soundboard: !rimshot !60 !uhoh !whoop !laugh !bear !sad !nice !ready !applause !wow !thankyou.",
}
CREDIT_CARD_KEYS = (
    "totals",
    "bits",
    "donations",
    "gifts",
    "chat",
    "sound",
    "voice",
    "moments",
    "joined",
    "emoji",
)
DEFAULT_CREDIT_CARDS = {
    "totals": "Stream Summary",
    "bits": "Most Bits Today",
    "donations": "Biggest donation of the day",
    "gifts": "Most Gifted Today",
    "chat": "Most Comments Today",
    "sound": "Most played sound FX",
    "voice": "Most played voice change",
    "moments": "Moments",
    "joined": "Shoutouts and Thank yous",
    "emoji": "Top emojis of the day",
}
DEFAULT_CREDITS_THANKS = "THANK YOU FOR WATCHING!"
DEFAULT_CREDITS_SOON = "SEE YOU SOON (I hope!)"
DEFAULT_CREDITS_EMPTY = (
    "Nobody was here for the stream. That's okay. There is always the next one."
)
ALERT_TITLE_KEYS = (
    "follow",
    "followYoutube",
    "sub",
    "resub",
    "member",
    "raid",
    "gift",
    "cheer",
    "superchat",
    "donation",
)
DEFAULT_ALERT_TITLES = {
    "follow": "NEW FOLLOWER",
    "followYoutube": "NEW SUBSCRIBER",
    "sub": "NEW SUB",
    "resub": "RESUB",
    "member": "NEW MEMBER",
    "raid": "RAID",
    "gift": "GIFTED",
    "cheer": "BITS",
    "superchat": "SUPER CHAT",
    "donation": "DONATION",
}
DEFAULT_ALERT_FIREWORKS_ON = ("raid", "resub", "gift")
ALERT_MOTION_STYLES = (
    "fade",
    "pop",
    "bounce",
    "slideUp",
    "slideDown",
    "slideLeft",
    "slideRight",
    "drop",
    "fall",
)
ALERT_ENTER_STYLES = ALERT_MOTION_STYLES
ALERT_EXIT_STYLES = ALERT_MOTION_STYLES
MOTION_ALIASES = {
    "scale": "pop",
    "slide": "slideUp",
    "slide-up": "slideUp",
    "slide-down": "slideDown",
    "slide-left": "slideLeft",
    "slide-right": "slideRight",
}
REWARD_ALERT_KEYS = ("bits", "donations", "gifts", "chat")
DEFAULT_REWARD_ALERT_TITLES = {
    "bits": "Most Bits Today",
    "donations": "Biggest donation of the day",
    "gifts": "Most Gifted Today",
    "chat": "Most Comments Today",
}
LAYOUT_CHAT_KEYS = ("justChatting", "brb", "startingSoon", "streamEnding")
DEFAULT_LAYOUT_CHAT = {
    "justChatting": True,
    "brb": True,
    "startingSoon": True,
    "streamEnding": True,
}
LAYOUT_MUSIC_KEYS = ("justChatting", "brb", "startingSoon", "streamEnding")
DEFAULT_LAYOUT_MUSIC = {
    "justChatting": True,
    "brb": True,
    "startingSoon": True,
    "streamEnding": True,
}
LAYOUT_GAME_KEYS = ("justChatting",)
DEFAULT_LAYOUT_GAME = {
    "justChatting": True,
}
SCENE_KEYS = (
    "justChatting",
    "brb",
    "startingSoon",
    "streamEnding",
    "alertsScene",
)
DEFAULT_SCENES = {
    "justChatting": True,
    "brb": True,
    "startingSoon": True,
    "streamEnding": True,
    "alertsScene": True,
}
SCENE_NAME_BY_KEY = {
    "justChatting": "Just Chatting",
    "brb": "Be Right Back",
    "startingSoon": "Starting Soon",
    "streamEnding": "Stream Ending",
    "alertsScene": "Alerts Scene",
}
SCENE_KEY_BY_NAME = {name: key for key, name in SCENE_NAME_BY_KEY.items()}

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


def _choice(raw, key, allowed, fallback, aliases=None):
    text = str(raw.get(key) if raw.get(key) is not None else fallback or "").strip()
    if aliases:
        text = aliases.get(text, aliases.get(text.lower(), text))
    if text in allowed:
        return text
    lowered = text.lower()
    for item in allowed:
        if item.lower() == lowered:
            return item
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
        shapes = list(DEFAULT_SHAPES)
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
    playing = NOW_PLAYING_ALIASES.get(playing, playing)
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
    try:
        background_opacity = float(
            raw.get("backgroundOpacity") if raw.get("backgroundOpacity") is not None else 100
        )
    except (TypeError, ValueError):
        background_opacity = 100.0
    background_opacity = max(0.0, min(background_opacity, 100.0))
    if background_opacity == int(background_opacity):
        background_opacity = int(background_opacity)
    name_color = _hex(raw.get("nameColor")) or "#ffffff"
    mark_color = _hex(raw.get("markColor")) or "#ffffff"
    scene_name_color = (
        _hex(raw.get("sceneNameColor"))
        or _hex(raw.get("lineColor"))
        or "#ffffff"
    )
    tagline_color = _hex(raw.get("taglineColor")) or "#ffffff"
    return {
        "colors": colors,
        "colorWheel": _flag(raw.get("colorWheel"), True),
        "useThemeColors": _flag(raw.get("useThemeColors"), False),
        "background": background,
        "backgroundOpacity": background_opacity,
        "nameColor": name_color,
        "markColor": mark_color,
        "sceneNameColor": scene_name_color,
        "taglineColor": tagline_color,
        "shapes": shapes,
        "shapeShow": show,
        "shapeCycle": _flag(raw.get("shapeCycle"), True),
        "shapeSpin": _flag(raw.get("shapeSpin"), True),
        "shapeWhere": where,
        "shapeCycleSeconds": seconds,
        "shapeExtrude": _flag(raw.get("shapeExtrude"), False),
        "shapeTilt": _flag(raw.get("shapeTilt"), False),
        "shapeBevel": _flag(raw.get("shapeBevel"), False),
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


def perks_from(data):
    raw = data.get("perks") if isinstance(data.get("perks"), dict) else {}
    titles_raw = raw.get("titles") if isinstance(raw.get("titles"), dict) else {}
    lines_raw = raw.get("lines") if isinstance(raw.get("lines"), dict) else {}
    # Flat keys like perks.bits are accepted as titles.
    titles = {}
    lines = {}
    for key in PERK_KEYS:
        default_title = DEFAULT_PERK_TITLES[key]
        if key in titles_raw:
            titles[key] = str(titles_raw.get(key) or "").strip()
        elif key in raw and not isinstance(raw.get(key), dict):
            titles[key] = str(raw.get(key) or "").strip()
        else:
            titles[key] = default_title
        if key in lines_raw:
            lines[key] = str(lines_raw.get(key) or "").strip()
        else:
            lines[key] = DEFAULT_PERK_LINES[key]
        if not lines[key] and titles[key]:
            lines[key] = titles[key] + "."
    return {
        "enabled": _flag(raw.get("enabled"), True),
        "titles": titles,
        "lines": lines,
    }


def credits_from(data):
    raw = data.get("credits") if isinstance(data.get("credits"), dict) else {}
    cards_raw = raw.get("cards") if isinstance(raw.get("cards"), dict) else {}
    cards = {}
    for key in CREDIT_CARD_KEYS:
        default_title = DEFAULT_CREDIT_CARDS[key]
        entry = cards_raw.get(key)
        if isinstance(entry, dict):
            title = str(entry.get("title") if entry.get("title") is not None else default_title).strip()
            if not title:
                title = default_title
            cards[key] = {
                "enabled": _flag(entry.get("enabled"), True),
                "title": title,
            }
        elif isinstance(entry, bool):
            cards[key] = {"enabled": entry, "title": default_title}
        elif entry is None:
            cards[key] = {"enabled": True, "title": default_title}
        else:
            title = str(entry or "").strip() or default_title
            cards[key] = {"enabled": True, "title": title}
    thanks = str(raw.get("thanks") if raw.get("thanks") is not None else DEFAULT_CREDITS_THANKS).strip()
    soon = str(raw.get("soon") if raw.get("soon") is not None else DEFAULT_CREDITS_SOON).strip()
    empty = str(raw.get("empty") if raw.get("empty") is not None else DEFAULT_CREDITS_EMPTY).strip()
    return {
        "enabled": _flag(raw.get("enabled"), True),
        "cards": cards,
        "thanks": thanks or DEFAULT_CREDITS_THANKS,
        "soon": soon or DEFAULT_CREDITS_SOON,
        "empty": empty or DEFAULT_CREDITS_EMPTY,
    }


def _number(raw, key, fallback, low, high, as_int=False):
    try:
        value = float(raw.get(key) if raw.get(key) is not None else fallback)
    except (TypeError, ValueError):
        value = float(fallback)
    value = max(low, min(value, high))
    if as_int or value == int(value):
        return int(value)
    return value


def alerts_from(data):
    raw = data.get("alerts") if isinstance(data.get("alerts"), dict) else {}
    titles_raw = raw.get("titles") if isinstance(raw.get("titles"), dict) else {}
    titles = {}
    for key in ALERT_TITLE_KEYS:
        default = DEFAULT_ALERT_TITLES[key]
        if key in titles_raw:
            text = str(titles_raw.get(key) or "").strip()
            titles[key] = text or default
        else:
            titles[key] = default

    fireworks_kinds = (
        "follow",
        "sub",
        "resub",
        "member",
        "raid",
        "gift",
        "cheer",
        "superchat",
        "donation",
    )
    fireworks_on = []
    incoming = raw.get("fireworksOn")
    if incoming is None:
        fireworks_on = list(DEFAULT_ALERT_FIREWORKS_ON)
    elif isinstance(incoming, list):
        for item in incoming:
            name = str(item or "").strip().lower()
            if name in fireworks_kinds and name not in fireworks_on:
                fireworks_on.append(name)

    return {
        "x": _number(raw, "x", 1010, 0, 2560, True),
        "y": _number(raw, "y", 180, 0, 1440, True),
        "width": _number(raw, "width", 540, 120, 2560, True),
        "height": _number(raw, "height", 120, 40, 1440, True),
        "holdMs": _number(raw, "holdMs", 3600, 500, 30000, True),
        "enter": _choice(raw, "enter", ALERT_ENTER_STYLES, "pop", MOTION_ALIASES),
        "exit": _choice(raw, "exit", ALERT_EXIT_STYLES, "fade", MOTION_ALIASES),
        "enterMs": _number(raw, "enterMs", 420, 100, 5000, True),
        "exitMs": _number(raw, "exitMs", 380, 100, 5000, True),
        "fireworks": _flag(raw.get("fireworks"), True),
        "fireworksOn": fireworks_on,
        "titles": titles,
    }


def streamer_bot_from(data):
    raw = data.get("streamerBot") if isinstance(data.get("streamerBot"), dict) else {}
    scene = str(raw.get("alertScene") if raw.get("alertScene") is not None else "Alerts Scene").strip()
    source = str(raw.get("alertSource") if raw.get("alertSource") is not None else "Alerts").strip()
    return {
        "confirmed": _flag(raw.get("confirmed"), False),
        "alertScene": scene or "Alerts Scene",
        "alertSource": source or "Alerts",
    }


def reward_alerts_from(data):
    raw = data.get("rewardAlerts") if isinstance(data.get("rewardAlerts"), dict) else {}
    titles_raw = raw.get("titles") if isinstance(raw.get("titles"), dict) else {}
    titles = {}
    for key in REWARD_ALERT_KEYS:
        default = DEFAULT_REWARD_ALERT_TITLES[key]
        if key in titles_raw:
            text = str(titles_raw.get(key) or "").strip()
            titles[key] = text or default
        else:
            titles[key] = default
    prefix = str(raw.get("awardPrefix") if raw.get("awardPrefix") is not None else "Awarded ").rstrip()
    if prefix and not prefix.endswith(" "):
        prefix += " "
    if not prefix:
        prefix = "Awarded "
    suffix = str(raw.get("awardPerkSuffix") if raw.get("awardPerkSuffix") is not None else " perk")
    enter_ms = raw.get("enterMs")
    if enter_ms is None:
        enter_ms = raw.get("dropMs")
    exit_ms = raw.get("exitMs")
    if exit_ms is None:
        exit_ms = raw.get("fallMs")
    fireworks_on = []
    incoming = raw.get("fireworksOn")
    if incoming is None:
        fireworks_on = list(REWARD_ALERT_KEYS)
    elif isinstance(incoming, list):
        for item in incoming:
            name = str(item or "").strip().lower()
            if name in REWARD_ALERT_KEYS and name not in fireworks_on:
                fireworks_on.append(name)

    return {
        "x": _number(raw, "x", 940, 0, 2560, True),
        "y": _number(raw, "y", 420, 0, 1440, True),
        "width": _number(raw, "width", 680, 200, 2560, True),
        "height": _number(raw, "height", 220, 80, 1440, True),
        "enter": _choice(raw, "enter", ALERT_ENTER_STYLES, "drop", MOTION_ALIASES),
        "exit": _choice(raw, "exit", ALERT_EXIT_STYLES, "fall", MOTION_ALIASES),
        "enterMs": _number({"enterMs": enter_ms}, "enterMs", 1100, 200, 10000, True),
        "exitMs": _number({"exitMs": exit_ms}, "exitMs", 900, 200, 10000, True),
        "dropMs": _number({"dropMs": enter_ms}, "dropMs", 1100, 200, 10000, True),
        "holdMs": _number(raw, "holdMs", 4000, 500, 30000, True),
        "fallMs": _number({"fallMs": exit_ms}, "fallMs", 900, 200, 10000, True),
        "fireworks": _flag(raw.get("fireworks"), True),
        "fireworksOn": fireworks_on,
        "titles": titles,
        "awardPrefix": prefix,
        "awardPerkSuffix": suffix,
    }


def layout_chat_from(data):
    raw = data.get("layoutChat") if isinstance(data.get("layoutChat"), dict) else {}
    out = {}
    for key in LAYOUT_CHAT_KEYS:
        if key in raw:
            out[key] = _flag(raw.get(key), True)
        else:
            out[key] = DEFAULT_LAYOUT_CHAT[key]
    return out


def layout_music_from(data):
    raw = data.get("layoutMusic") if isinstance(data.get("layoutMusic"), dict) else {}
    out = {}
    for key in LAYOUT_MUSIC_KEYS:
        if key in raw:
            out[key] = _flag(raw.get(key), True)
        else:
            out[key] = DEFAULT_LAYOUT_MUSIC[key]
    return out


def layout_game_from(data):
    raw = data.get("layoutGame") if isinstance(data.get("layoutGame"), dict) else {}
    out = {}
    for key in LAYOUT_GAME_KEYS:
        if key in raw:
            out[key] = _flag(raw.get(key), True)
        else:
            out[key] = DEFAULT_LAYOUT_GAME[key]
    return out


def scenes_from(data):
    raw = data.get("scenes") if isinstance(data.get("scenes"), dict) else {}
    out = {}
    for key in SCENE_KEYS:
        if key in raw:
            out[key] = _flag(raw.get(key), True)
        else:
            out[key] = DEFAULT_SCENES[key]
    return out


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

    try:
        message_life = float(
            data.get("messageLife") if data.get("messageLife") is not None else 30
        )
    except (TypeError, ValueError):
        message_life = 30.0
    message_life = max(1.0, min(message_life, 600.0))
    if message_life == int(message_life):
        message_life = int(message_life)

    try:
        message_fade = float(
            data.get("messageFade") if data.get("messageFade") is not None else 0.8
        )
    except (TypeError, ValueError):
        message_fade = 0.8
    message_fade = max(0.05, min(message_fade, 10.0))
    if message_fade == int(message_fade):
        message_fade = int(message_fade)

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
        "messageLife": message_life,
        "messageFade": message_fade,
        "hideCommands": bool(data.get("hideCommands", True)),
        "hideNames": hide,
        "chatEnabled": _flag(data.get("chatEnabled"), True),
        "musicEnabled": _flag(data.get("musicEnabled"), True),
        "alertsEnabled": _flag(data.get("alertsEnabled"), True),
        "momentsEnabled": _flag(data.get("momentsEnabled"), True),
        "scenes": scenes_from(data),
        "layoutChat": layout_chat_from(data),
        "layoutMusic": layout_music_from(data),
        "layoutGame": layout_game_from(data),
        "theme": theme_from(data),
        "perks": perks_from(data),
        "credits": credits_from(data),
        "alerts": alerts_from(data),
        "rewardAlerts": reward_alerts_from(data),
        "streamerBot": streamer_bot_from(data),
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
        "layoutChat": cfg["layoutChat"],
        "layoutGame": cfg["layoutGame"],
        "alertsEnabled": cfg["alertsEnabled"],
        "momentsEnabled": cfg["momentsEnabled"],
        "perks": cfg["perks"],
        "credits": cfg["credits"],
        "alerts": cfg["alerts"],
        "rewardAlerts": cfg["rewardAlerts"],
        "messageLife": cfg["messageLife"],
        "messageFade": cfg["messageFade"],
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
