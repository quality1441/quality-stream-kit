"""One JSON file per stream day.

The ending credits page reads today's snapshot. A later 365-day screen
can fold these files. Person totals only go up, and reachedAt is the time
that total was hit, so a tie keeps whoever got there first.
"""

import json
import os
import re
import threading
import urllib.request
from datetime import datetime, timedelta, timezone

STATS_DIR_NAME = "stats"
MOMENT_LIMIT = 100
MOMENT_COOLDOWN = 30
MOMENT_VOTE_WINDOW = 60
MOMENT_ECHO_SECONDS = 20
COMMAND_USE_LIMIT = 500
EMOJI_LIMIT = 100
TITLE_LIMIT = 80
USER_AGENT = "Mozilla/5.0"
TWITCH_QUERY = (
    "query($login:String!){user(login:$login){"
    "followers{totalCount}"
    "stream{id viewersCount createdAt}"
    "videos(first:1,types:ARCHIVE,sort:TIME){edges{node{id publishedAt}}}"
    "}}"
)


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_time(value):
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def local_day():
    return datetime.now().astimezone().date().isoformat()


def moment_line(name, title):
    """Chat line for a moment that was just saved."""
    who = " ".join(str(name or "").split()) or "Someone"
    if not who.startswith("@"):
        who = "@" + who
    title = " ".join(str(title or "").split())
    return (
        "%s just added a favorite moment from the stream: %s. "
        "Send !moment or !vote in the next minute to upvote it."
    ) % (who, title)


def result_line(name, title, votes, url):
    """Chat line after the one-minute vote window closes."""
    who = " ".join(str(name or "").split()) or "Someone"
    if not who.startswith("@"):
        who = "@" + who
    title = " ".join(str(title or "").split()) or "moment"
    count = int(votes or 0)
    word = "upvote" if count == 1 else "upvotes"
    line = '%s\'s moment "%s" has %d %s.' % (who, title, count, word)
    link = str(url or "").strip()
    if link:
        line += " " + link
    else:
        line += " Type !vote to get a list of moments from today's stream."
    return line[:200]


def person_id(platform, login, name):
    if platform == "twitch" and login:
        return "twitch:" + str(login).strip().lower()
    folded = re.sub(r"[^a-z0-9]+", "", str(name or "").lower())
    return "%s:%s" % (platform, folded or "unknown")


def parse_amount(text):
    """Split '$5.00' into a currency prefix, a minor-unit total, and a scale."""
    raw_text = str(text or "").strip()
    match = re.search(r"(\d[\d.,]*)", raw_text)
    if not match:
        return "", 0, 1
    prefix = raw_text[:match.start()].strip() or raw_text[match.end():].strip() or "?"
    number = match.group(1)
    if "," in number and "." in number:
        if number.rfind(",") > number.rfind("."):
            number = number.replace(".", "").replace(",", ".")
        else:
            number = number.replace(",", "")
    elif "," in number:
        parts = number.split(",")
        if len(parts[-1]) == 3:
            number = number.replace(",", "")
        else:
            number = number.replace(",", ".")
    try:
        value = float(number)
    except ValueError:
        return prefix, 0, 1
    if "." in number:
        return prefix, int(round(value * 100)), 100
    return prefix, int(round(value)), 1


_CURRENCY = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "CAD": "CA$",
    "AUD": "A$",
    "NZD": "NZ$",
    "JPY": "¥",
    "KRW": "₩",
    "BRL": "R$",
    "MXN": "MX$",
}


def donation_text(minor, currency, exponent):
    """Format a Twitch charity donation from its minor units."""
    try:
        amount = int(minor or 0)
    except (TypeError, ValueError):
        return ""
    if amount <= 0:
        return ""
    try:
        places = int(exponent if exponent is not None else 2)
    except (TypeError, ValueError):
        places = 2
    if places < 0:
        places = 0
    code = str(currency or "USD").strip().upper() or "USD"
    symbol = _CURRENCY.get(code, code + " ")
    if places == 0:
        return "%s%d" % (symbol, amount)
    scale = 10 ** places
    whole, frac = divmod(amount, scale)
    return "%s%d.%0*d" % (symbol, whole, places, frac)


def format_amount(prefix, minor, scale):
    if scale == 100:
        return "%s%.2f" % (prefix, minor / 100.0)
    return "%s%d" % (prefix, minor)


def twitch_offset(seconds):
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return "%dh%dm%ds" % (hours, minutes, secs)


def _utf16_index(text, units):
    """Twitch emote positions count UTF-16 code units, not Python characters."""
    if units <= 0:
        return 0
    seen = 0
    for index, char in enumerate(text):
        if seen >= units:
            return index
        seen += 2 if ord(char) > 0xFFFF else 1
    return len(text)


def _without_emotes(text, emotes):
    spans = []
    for emote in emotes or []:
        if not isinstance(emote, dict):
            continue
        try:
            start = int(emote.get("start"))
            end = int(emote.get("end"))
        except (TypeError, ValueError):
            continue
        if end < start:
            continue
        spans.append((_utf16_index(text, start), _utf16_index(text, end + 1)))
    if not spans:
        return text
    spans.sort()
    parts = []
    cursor = 0
    for start, end in spans:
        if start < cursor:
            continue
        parts.append(text[cursor:start])
        cursor = max(cursor, end)
    parts.append(text[cursor:])
    return "".join(parts)


def _emoji_kind(cp):
    if 0x1F1E6 <= cp <= 0x1F1FF:
        return "flag"
    if 0x1F3FB <= cp <= 0x1F3FF:
        return "tone"
    if cp in (0xFE0F, 0xFE0E):
        return "vs"
    if cp == 0x200D:
        return "zwj"
    if 0x1F300 <= cp <= 0x1F5FF or 0x1F600 <= cp <= 0x1F64F or 0x1F680 <= cp <= 0x1F6FF:
        return "emoji"
    if 0x1F7E0 <= cp <= 0x1F7EB or 0x1F900 <= cp <= 0x1F9FF or 0x1FA70 <= cp <= 0x1FAFF:
        return "emoji"
    if cp in (0x1F004, 0x1F0CF, 0x1F18E) or 0x1F191 <= cp <= 0x1F19A:
        return "emoji"
    if 0x1F201 <= cp <= 0x1F202 or cp in (0x1F21A, 0x1F22F) or 0x1F232 <= cp <= 0x1F23A:
        return "emoji"
    if 0x1F250 <= cp <= 0x1F251:
        return "emoji"
    if _bmp_emoji(cp):
        return "emoji"
    return ""


def _bmp_emoji(cp):
    if cp in (
        0x2600, 0x2601, 0x2602, 0x2603, 0x2604, 0x2618, 0x261D, 0x2620, 0x2622,
        0x2623, 0x2626, 0x262A, 0x262E, 0x262F, 0x2638, 0x2639, 0x263A, 0x2640,
        0x2642, 0x265F, 0x2660, 0x2663, 0x2665, 0x2666, 0x2668, 0x267B, 0x267E,
        0x267F, 0x2693, 0x26CE, 0x26CF, 0x26D1, 0x270F, 0x2712, 0x2714, 0x2716,
        0x271D, 0x2721, 0x2728, 0x2733, 0x2734, 0x2744, 0x2747, 0x274C, 0x274E,
        0x2757, 0x2763, 0x2764, 0x27A1, 0x27B0, 0x27BF, 0x2934, 0x2935, 0x2B50,
        0x2B55, 0x303D, 0x3297, 0x3299, 0x2328, 0x23CF, 0x24C2, 0x25AA, 0x25AB,
        0x25B6, 0x25C0, 0x25FB, 0x25FC,
    ):
        return True
    if 0x231A <= cp <= 0x231B or 0x23E9 <= cp <= 0x23F3 or 0x23F8 <= cp <= 0x23FA:
        return True
    if 0x25FD <= cp <= 0x25FE or 0x2614 <= cp <= 0x2615 or 0x2648 <= cp <= 0x2653:
        return True
    if 0x2692 <= cp <= 0x269C or 0x26A0 <= cp <= 0x26A1 or 0x26AA <= cp <= 0x26AB:
        return True
    if 0x26BD <= cp <= 0x26BE or 0x26C4 <= cp <= 0x26C5 or 0x26D3 <= cp <= 0x26D4:
        return True
    if 0x26E9 <= cp <= 0x26EA or 0x26F0 <= cp <= 0x26F5 or 0x26F7 <= cp <= 0x26FA or cp == 0x26FD:
        return True
    if 0x2702 <= cp <= 0x270D or 0x2753 <= cp <= 0x2755 or 0x2795 <= cp <= 0x2797:
        return True
    if 0x2B05 <= cp <= 0x2B07 or 0x2B1B <= cp <= 0x2B1C:
        return True
    return False


def emoji_counts(text, emotes=None):
    """Count Unicode emoji in a chat line. Twitch emote names are left out."""
    text = _without_emotes(str(text or ""), emotes)
    counts = {}
    index = 0
    size = len(text)
    while index < size:
        if text[index] in "#*0123456789":
            end = index + 1
            if end < size and text[end] == "\uFE0F":
                end += 1
            if end < size and text[end] == "\u20E3":
                glyph = text[index:end + 1]
                counts[glyph] = counts.get(glyph, 0) + 1
                index = end + 1
                continue
        kind = _emoji_kind(ord(text[index]))
        if kind == "flag":
            if index + 1 < size and _emoji_kind(ord(text[index + 1])) == "flag":
                glyph = text[index:index + 2]
                counts[glyph] = counts.get(glyph, 0) + 1
                index += 2
                continue
            index += 1
            continue
        if kind != "emoji":
            index += 1
            continue
        end = index + 1
        while end < size:
            nxt = _emoji_kind(ord(text[end]))
            if nxt in ("vs", "tone"):
                end += 1
                continue
            if nxt == "zwj" and end + 1 < size and _emoji_kind(ord(text[end + 1])) == "emoji":
                end += 2
                continue
            break
        glyph = text[index:end]
        counts[glyph] = counts.get(glyph, 0) + 1
        index = end
    return counts


def _clean_emojis(raw):
    counts = {}
    if isinstance(raw, dict):
        pairs = raw.items()
    elif isinstance(raw, list):
        pairs = (
            (row.get("emoji"), row.get("total"))
            for row in raw
            if isinstance(row, dict)
        )
    else:
        return counts
    for glyph, total in pairs:
        glyph = str(glyph or "")
        if not glyph or len(glyph) > 32 or emoji_counts(glyph) != {glyph: 1}:
            continue
        try:
            count = int(total or 0)
        except (TypeError, ValueError):
            continue
        if count > 0:
            counts[glyph] = counts.get(glyph, 0) + count
    return counts


def keep_popular_emojis(counts, limit):
    if len(counts) <= limit:
        return dict(counts)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return dict(ranked[:limit])


def emoji_board(raw):
    ranked = sorted(_clean_emojis(raw).items(), key=lambda item: (-item[1], item[0]))
    return [{"emoji": glyph, "total": total} for glyph, total in ranked]


def empty_day(day):
    return {
        "day": day,
        "emojis": {},
        "followers": {"start": None, "end": None},
        "peakViewers": {"twitch": None, "youtube": None},
        "broadcasts": {
            "twitch": {"videoId": "", "startedAt": ""},
            "youtube": {"videoId": "", "startedAt": ""},
        },
        "obsStartedAt": "",
        "subs": 0,
        "bits": [],
        "superChats": [],
        "donations": [],
        "giftSubs": [],
        "giftMemberships": [],
        "members": [],
        "newFollows": [],
        "newSubscribers": [],
        "selfSubs": [],
        "commenters": [],
        "moments": [],
        "giftOrigins": [],
        "raids": [],
    }


def rank_rows(rows):
    return sorted(rows, key=lambda row: (-int(row.get("total") or 0), row.get("reachedAt") or ""))


# Defaults. Live titles/lines come from config.json via apply_perks_config.
# Keep these in step with endscreen.html until config.js loads.
REWARD_TITLES = {
    "bits": "VIP for the day",
    "donations": "Voice changer",
    "gifts": "Background effect",
    "chat": "Soundboard",
}

# Same category names as the credits kickers. The alert uses the category on its own.
REWARD_CATEGORIES = {
    "bits": "Most bits awarded of the day",
    "donations": "Biggest donation of the day",
    "gifts": "Most gifted of the day",
    "chat": "Most comments of the day",
}

# One chat command lists every seat the viewer holds. Bits has no commands.
REWARD_LIST = {
    "bits": "",
    "donations": "!perks",
    "gifts": "!perks",
    "chat": "!perks",
}

# The lines !perks sends for a seat this viewer holds.
PERK_LINES = {
    "bits": "VIP for the day.",
    "donations": "Voice changer: !chipmunk !trailer !radio !barbarian !villager !chords !captain !meow !cave.",
    "gifts": "Background effect: !running !zombie !loading !fire !explosion !troll !rain !cheers !lightning !snow !down.",
    "chat": "Soundboard: !rimshot !60 !uhoh !whoop !laugh !bear !sad !nice !ready !applause !wow !thankyou.",
}

PERK_ORDER = ("bits", "donations", "gifts", "chat")

_ACTIVE_PERKS = None
_ACTIVE_CREDITS = None


def apply_perks_config(perks):
    """Install streamer perk titles/lines from normalized config, or reset to defaults."""
    global _ACTIVE_PERKS
    if not isinstance(perks, dict):
        _ACTIVE_PERKS = None
        return
    _ACTIVE_PERKS = {
        "enabled": bool(perks.get("enabled", True)),
        "titles": dict(perks.get("titles") or {}),
        "lines": dict(perks.get("lines") or {}),
    }


def apply_credits_config(credits):
    """Install credits card titles/enabled flags used by reward alerts."""
    global _ACTIVE_CREDITS
    if not isinstance(credits, dict):
        _ACTIVE_CREDITS = None
        return
    cards = credits.get("cards") if isinstance(credits.get("cards"), dict) else {}
    cleaned = {}
    for key, entry in cards.items():
        if isinstance(entry, dict):
            cleaned[str(key)] = {
                "enabled": bool(entry.get("enabled", True)),
                "title": str(entry.get("title") or "").strip(),
            }
        elif isinstance(entry, bool):
            cleaned[str(key)] = {"enabled": entry, "title": ""}
        else:
            cleaned[str(key)] = {"enabled": True, "title": str(entry or "").strip()}
    _ACTIVE_CREDITS = {"cards": cleaned}


def perks_enabled():
    if _ACTIVE_PERKS is None:
        return True
    return bool(_ACTIVE_PERKS.get("enabled", True))


def reward_title(key):
    key = str(key or "")
    if _ACTIVE_PERKS is not None:
        titles = _ACTIVE_PERKS.get("titles") or {}
        if key in titles:
            return str(titles.get(key) or "").strip()
    return str(REWARD_TITLES.get(key) or "")


def reward_category(key):
    key = str(key or "")
    if _ACTIVE_CREDITS is not None:
        card = (_ACTIVE_CREDITS.get("cards") or {}).get(key) or {}
        title = str(card.get("title") or "").strip()
        if title:
            return title
    return str(REWARD_CATEGORIES.get(key) or "")


def credit_card_enabled(key):
    key = str(key or "")
    if _ACTIVE_CREDITS is None:
        return True
    card = (_ACTIVE_CREDITS.get("cards") or {}).get(key)
    if not card:
        return True
    return bool(card.get("enabled", True))


def perk_line(key):
    key = str(key or "")
    if _ACTIVE_PERKS is not None:
        lines = _ACTIVE_PERKS.get("lines") or {}
        if key in lines:
            text = str(lines.get(key) or "").strip()
            if text:
                return text
            title = reward_title(key)
            return (title + ".") if title else ""
    return str(PERK_LINES.get(key) or "")


def perk_active(key):
    return perks_enabled() and bool(reward_title(key)) and credit_card_enabled(key)

# voice is the donations leader. sound is the comments leader.
# effect is the gifts leader.
REWARD_GATES = {
    "voice": ("donations",),
    "sound": ("chat",),
    "effect": ("gifts",),
}

# Which command wait ends when that seat changes hands.
REWARD_COOLDOWNS = {
    "donations": "voice",
    "chat": "sound",
    "gifts": "effect",
}

# Completes "currently owns this command because ...".
REWARD_OWNER_REASONS = {
    "donations": "they are the top donor",
    "chat": "they are the top commenter",
    "gifts": "they are the top gifter",
}


def _join_owner_reasons(reasons):
    if len(reasons) == 1:
        return reasons[0]
    tail = []
    for reason in reasons[1:]:
        if reason.startswith("they "):
            tail.append(reason[len("they "):])
        else:
            tail.append(reason)
    return reasons[0] + " and " + " and ".join(tail)


def clean_item(value):
    item = str(value or "").strip().lower()
    if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", item):
        return item
    return ""


def caller_ids(platform, user, display):
    """Ids this viewer might be stored under.

    Twitch cheers, gifts, comments, and moments keep the login.
    Donations and YouTube names keep the display name with punctuation removed.
    """
    platform = str(platform or "").strip().lower()
    if platform not in ("twitch", "youtube"):
        return set()
    found = set()
    user = " ".join(str(user or "").split())
    display = " ".join(str(display or "").split())
    if platform == "twitch" and user:
        found.add(person_id("twitch", user, display or user))
    label = display or user
    if label:
        found.add(person_id(platform, "", label))
    return found


class Daybook:
    def __init__(self, root):
        self.root = root
        self.stats_dir = os.path.join(root, STATS_DIR_NAME)
        self.lock = threading.Lock()
        self.data = None
        self.always = False
        self.live = False
        self._cooldowns = {}
        self._fetch = _urlopen
        self._notices = []

    def set_fetch(self, fn):
        self._fetch = fn

    def arm(self, always):
        with self.lock:
            self.always = bool(always)
            if self.accepting():
                self._ensure_day()

    def set_live(self, live):
        with self.lock:
            opening = bool(live) and not self.live
            self.live = bool(live)
            if not self.accepting():
                return
            if opening:
                self._retire_previous_day()
            self._ensure_day()

    def _retire_previous_day(self):
        """A new stream on a later local day starts a fresh book.

        The previous file stays on disk. A stream that is already live keeps
        its book, including one that runs past midnight.
        """
        if self.data is None:
            return
        if str(self.data.get("day") or "") == local_day():
            return
        self._cooldowns.clear()
        self._notices.clear()
        self.data = None

    def accepting(self):
        return self.always or self.live

    def open_vip(self):
        """On a new stream, return (leader, leftover) so a crashed VIP can be removed."""
        with self.lock:
            if self.accepting():
                self._ensure_day()
            current = str((self.data or {}).get("vip") or "") if self.data else ""
            stored = self._read_vip_file()
            if stored and stored != current:
                self._write_vip_file(current)
                return current, stored
            return current, ""

    def vip_login(self):
        with self.lock:
            if self.data and self.data.get("vip"):
                return str(self.data.get("vip") or "")
            return self._read_vip_file()

    def release_vip(self):
        """Drop the stored VIP and return the login Twitch should remove."""
        with self.lock:
            login = ""
            if self.data:
                login = str(self.data.get("vip") or "")
                if login:
                    self.data["vip"] = ""
                    self._save()
            if not login:
                login = self._read_vip_file()
            self._write_vip_file("")
            return login

    def snapshot(self, day=None):
        with self.lock:
            if day is not None:
                chosen = str(day).strip()
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", chosen):
                    return None
                loaded = self._read_day(chosen)
                if loaded is None:
                    return None
                return public_snapshot(loaded)
            if self.data is None:
                self._load_pointer()
            return public_snapshot(self.data)

    def add_comment(self, platform, login, name, text="", emotes=None):
        with self.lock:
            if not self._ready():
                return
            self._bump(self.data["commenters"], person_id(platform, login, name), name, 1)
            self._offer_reward("chat")
            self._add_emojis(emoji_counts(text, emotes))
            self._save()

    def add_bits(self, login, name, bits):
        with self.lock:
            if not self._ready():
                return
            amount = int(bits or 0)
            if amount <= 0:
                return
            self._bump(self.data["bits"], person_id("twitch", login, name), name, amount)
            login = self._remember_vip()
            self._offer_reward("bits")
            self._save()
            return login

    def add_sub(self):
        with self.lock:
            if not self._ready():
                return
            self.data["subs"] = int(self.data.get("subs") or 0) + 1
            self._save()

    def add_raid(self, login, name, viewers):
        with self.lock:
            if not self._ready():
                return False
            raw = str(viewers if viewers is not None else "").strip()
            count = int(raw) if raw.isdigit() else 0
            clean = " ".join(str(name or login or "Anonymous").split()) or "Anonymous"
            self.data["raids"].append({
                "name": clean,
                "login": " ".join(str(login or "").split()),
                "viewers": count,
                "at": utc_now(),
            })
            self._save()
            return True

    def add_follow(self, name):
        with self.lock:
            if not self._ready():
                return False
            if self._add_name("newFollows", name):
                self._save()
                return True
            return False

    def add_youtube_subscriber(self, name):
        with self.lock:
            if not self._ready():
                return False
            if self._add_name("newSubscribers", name):
                self._save()
                return True
            return False

    def add_self_sub(self, login, name):
        with self.lock:
            if not self._ready():
                return False
            who = " ".join(str(name or login or "").split())[:50]
            if not who or who.casefold() == "anonymous":
                self.data["subs"] = int(self.data.get("subs") or 0) + 1
                self._save()
                return True
            if not self._add_name("selfSubs", who, "twitch"):
                return False
            self.data["subs"] = int(self.data.get("subs") or 0) + 1
            self._save()
            return True

    def add_gift_subs(self, login, name, count, origin, mystery):
        with self.lock:
            if not self._ready():
                return False
            count = int(count or 0)
            if count <= 0:
                return False
            origin = str(origin or "")
            origins = self.data.setdefault("giftOrigins", [])
            if origin and origin in origins and not mystery:
                return False
            if mystery and origin:
                if origin in origins:
                    return False
                origins.append(origin)
            elif origin and mystery is False:
                origins.append(origin)
            who = name or "Anonymous"
            login = login or ""
            if not login and not name:
                who = "Anonymous"
            self._bump(self.data["giftSubs"], person_id("twitch", login, who), who, count)
            self._offer_reward("gifts")
            self._save()
            return True

    def add_super_chat(self, name, amount_text):
        with self.lock:
            if not self._ready():
                return
            if self._add_money("superChats", "youtube", name, amount_text):
                self._offer_reward("donations")
                self._save()

    def add_donation(self, name, amount_text, platform="twitch"):
        with self.lock:
            if not self._ready():
                return
            platform = "youtube" if str(platform or "").strip().lower() == "youtube" else "twitch"
            if self._add_money("donations", platform, name, amount_text):
                self._offer_reward("donations")
                self._save()

    def add_memberships(self, name, count):
        with self.lock:
            if not self._ready():
                return False
            count = int(count or 0)
            if count <= 0:
                return False
            self._bump(self.data["giftMemberships"], person_id("youtube", "", name), name, count)
            self._offer_reward("gifts")
            self._save()
            return True

    def add_member(self, name):
        with self.lock:
            if not self._ready():
                return False
            if self._add_name("members", name, "youtube"):
                self._save()
                return True
            return False

    def consume_moment(self, platform, login, name, text, now=None):
        """True when the line is a moment command and must stay out of chat.

        A new moment also returns its one chat notice for YouTube. Twitch
        notices are claimed by moment_gate so the bot can post them.
        """
        match = re.match(r"^\s*!moments?\b\s*(.*)$", text or "", re.IGNORECASE)
        if not match:
            return False
        title = " ".join(match.group(1).split())[:TITLE_LIMIT]
        with self.lock:
            self._moment_gate(
                platform, login, name, title, now, claim_clip=False
            )
        return True

    def moment_notice(self, platform, login, name, title, now=None):
        """Save a moment if needed and return the chat line exactly once."""
        title = " ".join(str(title or "").split())[:TITLE_LIMIT]
        with self.lock:
            return self._moment_gate(
                platform, login, name, title, now, claim_clip=False
            ).get("message") or ""

    def moment_gate(self, platform, login, name, title, now=None):
        """Open a clip, or upvote the current moment while clipping is paused."""
        title = " ".join(str(title or "").split())[:TITLE_LIMIT]
        with self.lock:
            return self._moment_gate(
                platform, login, name, title, now, claim_clip=True
            )

    def _moment_gate(self, platform, login, name, title, now, claim_clip):
        if not self._ready():
            return {"clip": "no", "message": ""}
        moment_at = now or utc_now()
        pid = person_id(platform, login, name)
        voting = self._voting_moment(moment_at)
        if voting is not None:
            if title and self._moment_echo(voting, pid, title, moment_at):
                voting["echoSeen"] = True
                clip = "no"
                if claim_clip and not voting.get("clipClaimed"):
                    voting["clipClaimed"] = True
                    clip = "yes"
                message = ""
                if not voting.get("announced"):
                    voting["announced"] = True
                    message = moment_line(voting.get("name") or name, voting.get("title") or title)
                self._save()
                return {"clip": clip, "message": message}
            cast_vote(
                self.data["moments"], voting, pid, moment_at
            )
            self._save()
            return {"clip": "no", "message": ""}
        if not title:
            return {"clip": "no", "message": ""}
        recent = self._recent_moment(pid, title, moment_at)
        if recent is not None:
            return {"clip": "no", "message": ""}
        if len(self.data["moments"]) >= MOMENT_LIMIT:
            return {"clip": "no", "message": ""}
        stamp = parse_time(moment_at)
        previous = self._cooldowns.get(pid)
        if previous is not None and stamp is not None:
            if (stamp - previous).total_seconds() < MOMENT_COOLDOWN:
                return {"clip": "no", "message": ""}
        if stamp is not None:
            self._cooldowns[pid] = stamp
        twitch_url, youtube_url = self._links(moment_at)
        vote_until = ""
        if stamp is not None:
            vote_until = (stamp + timedelta(seconds=MOMENT_VOTE_WINDOW)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        row = {
            "id": pid,
            "name": (name or platform).strip()[:50] or platform,
            "platform": platform,
            "title": title,
            "at": moment_at,
            "twitchUrl": twitch_url,
            "youtubeUrl": youtube_url,
            "voteUntil": vote_until,
            "clipClaimed": bool(claim_clip),
            "echoSeen": False,
        }
        message = ""
        if claim_clip:
            row["announced"] = True
            message = moment_line(row["name"], title)
        self.data["moments"].append(row)
        self._save()
        return {"clip": "yes" if claim_clip else "no", "message": message}

    def _voting_moment(self, moment_at):
        moments = self.data.get("moments") or []
        if not moments:
            return None
        row = moments[-1]
        opened = parse_time(row.get("at"))
        until = parse_time(row.get("voteUntil"))
        stamp = parse_time(moment_at)
        if opened is None or until is None or stamp is None:
            return None
        if not (opened <= stamp < until):
            return None
        return row

    def _moment_echo(self, row, pid, title, moment_at):
        if row.get("echoSeen") or row.get("id") != pid:
            return False
        folded = " ".join(str(title or "").split()).casefold()
        row_title = " ".join(str(row.get("title") or "").split()).casefold()
        if folded != row_title:
            return False
        stamp = parse_time(moment_at)
        opened = parse_time(row.get("at"))
        if stamp is None or opened is None:
            return False
        return (stamp - opened).total_seconds() <= MOMENT_ECHO_SECONDS

    def _recent_moment(self, pid, title, moment_at):
        folded = " ".join(str(title or "").split()).casefold()
        stamp = parse_time(moment_at)
        for row in reversed(self.data.get("moments") or []):
            if row.get("id") != pid:
                continue
            row_title = " ".join(str(row.get("title") or "").split()).casefold()
            if row_title != folded:
                continue
            previous = parse_time(row.get("at"))
            if stamp is None or previous is None:
                return row
            if (stamp - previous).total_seconds() <= MOMENT_COOLDOWN:
                return row
            return None
        return None

    def note_moment_clip(self, name, title, url=""):
        """Mark the matching Twitch moment when a clip was actually created."""
        title_key = " ".join(str(title or "").split()).casefold()
        name_key = str(name or "").strip().casefold()
        if not title_key:
            return False
        with self.lock:
            if not self._ready():
                return False
            match = self._match_moment(name_key, title_key)
            if match is None:
                return False
            link = str(url or "").strip()[:300]
            match["clipped"] = True
            if link:
                match["clipUrl"] = link
            self._save()
        return True

    def moment_result(self, name, title, now=None):
        """Return the closing chat line once, after voting has finished."""
        title_key = " ".join(str(title or "").split()).casefold()
        name_key = str(name or "").strip().casefold()
        if not title_key:
            return ""
        with self.lock:
            if not self._ready():
                return ""
            match = self._match_moment(name_key, title_key)
            if match is None or match.get("resultSent"):
                return ""
            moment_at = now or utc_now()
            stamp = parse_time(moment_at)
            until = parse_time(match.get("voteUntil"))
            if stamp is not None and until is not None and stamp < until:
                return ""
            match["resultSent"] = True
            self._save()
            return result_line(
                match.get("name") or name,
                match.get("title") or title,
                moment_votes(match),
                match.get("clipUrl") or "",
            )

    def _match_moment(self, name_key, title_key):
        named = None
        titled = None
        for row in reversed(self.data.get("moments") or []):
            row_title = " ".join(str(row.get("title") or "").split()).casefold()
            if row_title != title_key:
                continue
            if titled is None:
                titled = row
            row_name = str(row.get("name") or "").strip().casefold()
            if name_key and row_name == name_key:
                named = row
                break
        return named or titled

    def consume_vote(self, platform, login, name, text, now=None):
        """True when the line is a vote and must stay out of chat."""
        match = re.match(r"^\s*!votes?\b\s*(.*)$", text or "", re.IGNORECASE)
        if not match:
            return False
        query = " ".join(match.group(1).split())
        with self.lock:
            if not self._ready():
                return True
            moment_at = now or utc_now()
            if not query:
                voting = self._voting_moment(moment_at)
                if voting is not None:
                    cast_vote(
                        self.data["moments"],
                        voting,
                        person_id(platform, login, name),
                        moment_at,
                    )
                    self._save()
                return True
            moments = self.data["moments"]
            target = find_moment(moments, query)
            if target is None:
                return True
            cast_vote(moments, target, person_id(platform, login, name), now or utc_now())
            self._save()
        return True

    def vote_help(self):
        """Short lines for a bare !vote: the commands, then today's moments."""
        with self.lock:
            moments = list((self.data or {}).get("moments") or [])
        lines = ["!vote 1", "!vote title"]
        if not moments:
            lines.append("No moments yet")
            return lines
        for index, row in enumerate(moments, 1):
            title = " ".join(str(row.get("title") or "").split()) or "moment"
            lines.append("%d. %s" % (index, title))
        return lines

    def note_broadcast(self, platform, video_id, started_at):
        with self.lock:
            if not self._ready():
                return
            row = self.data["broadcasts"][platform]
            changed = False
            if started_at and not row.get("startedAt"):
                row["startedAt"] = started_at
                changed = True
            if video_id and not row.get("videoId"):
                row["videoId"] = str(video_id)
                changed = True
            if changed:
                self._fill_links()
                self._save()

    def note_followers(self, total):
        with self.lock:
            if not self._ready() or total is None:
                return
            block = self.data["followers"]
            if block.get("start") is None:
                block["start"] = int(total)
            block["end"] = int(total)
            self._save()

    def note_viewers(self, platform, count):
        with self.lock:
            if not self._ready() or count is None:
                return
            count = int(count)
            current = self.data["peakViewers"].get(platform)
            if current is None or count > current:
                self.data["peakViewers"][platform] = count
                self._save()

    def poll(self, config):
        if not self.accepting():
            return
        self._poll_twitch(config)
        self._poll_youtube(config)

    def _ready(self):
        if not self.accepting():
            return False
        self._ensure_day()
        return self.data is not None

    def _ensure_day(self):
        if self.data is not None:
            return
        today = local_day()
        pointer = self._pointer()
        if pointer == today:
            loaded = self._read_day(today)
            self.data = loaded or empty_day(today)
            return
        self.data = empty_day(today)
        self._write_pointer(today)
        self._save()

    def _load_pointer(self):
        pointer = self._pointer()
        if not pointer:
            return
        loaded = self._read_day(pointer)
        if loaded is not None:
            self.data = loaded

    def _pointer(self):
        path = os.path.join(self.stats_dir, "current.json")
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return ""
        if isinstance(data, dict):
            return str(data.get("day") or "")
        return ""

    def _write_pointer(self, day):
        os.makedirs(self.stats_dir, exist_ok=True)
        self._atomic(os.path.join(self.stats_dir, "current.json"), {"day": day})

    def _read_day(self, day):
        path = os.path.join(self.stats_dir, day + ".json")
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(data, dict):
            return None
        base = empty_day(day)
        base.update(data)
        base["day"] = day
        for key in ("followers", "peakViewers", "broadcasts"):
            if not isinstance(base.get(key), dict):
                base[key] = empty_day(day)[key]
        for key in ("bits", "superChats", "donations", "giftSubs", "giftMemberships", "members", "newFollows", "newSubscribers", "selfSubs", "commenters", "moments", "giftOrigins", "raids"):
            if not isinstance(base.get(key), list):
                base[key] = []
        if not isinstance(base.get("rewards"), dict):
            base["rewards"] = {}
        used = base.get("rewardUsed")
        if not isinstance(used, dict):
            base["rewardUsed"] = {}
        else:
            base["rewardUsed"] = {
                str(key): str(value)
                for key, value in used.items()
                if str(key) in REWARD_GATES and str(value or "")
            }
        base["commandUses"] = _clean_command_uses(base.get("commandUses"))
        base["emojis"] = _clean_emojis(base.get("emojis"))
        return base

    def pop_rewards(self):
        with self.lock:
            notices = self._notices
            self._notices = []
            return notices

    def _offer_reward(self, key):
        if not perk_active(key):
            return
        leader = self._reward_leader(key)
        rewards = self.data.setdefault("rewards", {})
        if not isinstance(rewards, dict):
            rewards = {}
            self.data["rewards"] = rewards
        if not leader:
            return
        pid, name, platform = leader
        if str(rewards.get(key) or "") == pid:
            return
        rewards[key] = pid
        title = reward_title(key)
        self._notices.append({
            "name": name,
            "platform": platform,
            "reward": title,
            "category": reward_category(key),
            "command": title,
            "list": REWARD_LIST[key],
            "key": key,
        })
        self._clear_reward_wait(key)

    def _clear_reward_wait(self, key):
        category = REWARD_COOLDOWNS.get(key)
        if not category:
            return
        used = self.data.get("rewardUsed")
        if isinstance(used, dict):
            used.pop(category, None)

    def _reward_leader(self, key):
        data = self.data
        if key == "bits":
            row = _first_row(rank_rows(data.get("bits") or []))
        elif key == "chat":
            row = _first_row(rank_rows(data.get("commenters") or []))
        elif key == "gifts":
            row = _first_row(_gift_rows(data))
        elif key == "donations":
            row = _first_row(_donation_rows(data))
        else:
            return None
        if not row:
            return None
        pid = str(row.get("id") or "")
        name = " ".join(str(row.get("name") or "").split())
        platform = platform_of(row) or str(row.get("platform") or "")
        if platform not in ("twitch", "youtube"):
            return None
        if not pid or not name:
            return None
        return pid, name, platform

    def reward_owner_message(self, category, platform, user, display):
        """Who holds this reward, for a caller who does not.

        Empty when the caller is one of the holders. The chat line then stays
        the generic refusal, because this attempt failed for another reason.
        """
        category = str(category or "").strip().lower()
        if category not in REWARD_GATES:
            return ""
        with self.lock:
            ids = caller_ids(platform, user, display)
            holders = []
            by_pid = {}
            for key in REWARD_GATES[category]:
                leader = self._reward_leader(key)
                if not leader:
                    continue
                pid, name, _platform = leader
                if pid in ids:
                    return ""
                reason = REWARD_OWNER_REASONS[key]
                if pid in by_pid:
                    by_pid[pid]["reasons"].append(reason)
                    continue
                holder = {"name": name, "reasons": [reason]}
                by_pid[pid] = holder
                holders.append(holder)
            if not holders:
                return "Nobody owns this command yet."
            lines = []
            for holder in holders:
                mention = "@" + holder["name"]
                because = _join_owner_reasons(holder["reasons"])
                lines.append("%s currently owns this command because %s." % (mention, because))
            return " ".join(lines)

    def perk_message(self, platform, user, display):
        """What !perks should say to this viewer."""
        with self.lock:
            if not perks_enabled():
                return "Perks are turned off on this channel."
            if not self._ready():
                return "Perks are tracked once the stream is live."
            ids = caller_ids(platform, user, display)
            held = []
            taken = []
            open_names = []
            for key in PERK_ORDER:
                if not perk_active(key):
                    continue
                standing = self._perk_standing(key)
                if standing and standing["pid"] in ids:
                    held.append(perk_line(key))
                elif standing:
                    taken.append(_catch_line(key, standing))
                else:
                    open_names.append(reward_title(key) or PERK_OPEN_NAMES[key])
            if held:
                return " ".join(held)
            if not taken and not open_names:
                return "No perk seats are offered on this channel."
            if not taken:
                return "No seats are taken yet. Lead bits, donations, gifts, or comments and !perks will list what you unlocked."
            message = " ".join(taken)
            if open_names:
                message += " " + _join_names(open_names) + " " + ("is" if len(open_names) == 1 else "are") + " still open."
            return message

    def _perk_standing(self, key):
        data = self.data
        if key == "bits":
            row = _first_row(rank_rows(data.get("bits") or []))
            score = _count_phrase(int((row or {}).get("total") or 0), "bit")
        elif key == "chat":
            row = _first_row(rank_rows(data.get("commenters") or []))
            score = _count_phrase(int((row or {}).get("total") or 0), "comment")
        elif key == "gifts":
            row = _first_row(_gift_rows(data))
            score = _count_phrase(int((row or {}).get("total") or 0), "gift")
        elif key == "donations":
            row = _first_row(_donation_rows(data))
            score = str((row or {}).get("display") or "")
        else:
            return None
        if not row:
            return None
        pid = str(row.get("id") or "")
        name = " ".join(str(row.get("name") or "").split())
        platform = platform_of(row) or str(row.get("platform") or "")
        if platform not in ("twitch", "youtube") or not pid or not name or not score:
            return None
        return {"pid": pid, "name": name, "score": score}

    def grant_reward(self, category, item, platform, user, display, allowed, minutes, now=None):
        """yes, no, or wait. yes starts that category's shared cooldown."""
        category = str(category or "").strip().lower()
        if category not in REWARD_GATES:
            return "no"
        item = clean_item(item)
        allowed_names = {clean_item(name) for name in (allowed or [])}
        allowed_names.discard("")
        if not item or item not in allowed_names:
            return "no"
        try:
            gap = int(minutes)
        except (TypeError, ValueError):
            return "no"
        if gap < 1:
            return "no"
        stamp = now or utc_now()
        when = parse_time(stamp)
        if when is None:
            return "no"
        with self.lock:
            if not self._ready():
                return "no"
            ids = caller_ids(platform, user, display)
            matched = None
            for key in REWARD_GATES[category]:
                leader = self._reward_leader(key)
                if leader and leader[0] in ids:
                    matched = leader
                    break
            if matched is None:
                return "no"
            used = self.data.setdefault("rewardUsed", {})
            if not isinstance(used, dict):
                used = {}
                self.data["rewardUsed"] = used
            previous = parse_time(used.get(category) or "")
            if previous is not None and (when - previous).total_seconds() < gap * 60:
                return "wait"
            used[category] = when.strftime("%Y-%m-%dT%H:%M:%SZ")
            uses = self.data.setdefault("commandUses", [])
            if not isinstance(uses, list):
                uses = []
                self.data["commandUses"] = uses
            if len(uses) < COMMAND_USE_LIMIT:
                _pid, name, who = matched
                uses.append({
                    "at": used[category],
                    "category": category,
                    "item": item,
                    "name": name,
                    "platform": who,
                })
            self._save()
            return "yes"

    def _bits_login(self):
        rows = rank_rows(self.data.get("bits") or [])
        if not rows:
            return ""
        pid = str(rows[0].get("id") or "")
        if not pid.startswith("twitch:"):
            return ""
        login = pid.split(":", 1)[1].strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{1,25}", login):
            return ""
        return login

    def _remember_vip(self):
        login = self._bits_login()
        self.data["vip"] = login
        self._write_vip_file(login)
        return login

    def _vip_path(self):
        return os.path.join(self.stats_dir, "vip.json")

    def _read_vip_file(self):
        try:
            with open(self._vip_path(), encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError):
            return ""
        if not isinstance(data, dict):
            return ""
        login = str(data.get("login") or "").strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{1,25}", login):
            return ""
        return login

    def _write_vip_file(self, login):
        os.makedirs(self.stats_dir, exist_ok=True)
        path = self._vip_path()
        if not login:
            try:
                os.remove(path)
            except OSError:
                pass
            return
        self._atomic(path, {"login": login})

    def _add_name(self, key, name, platform=""):
        name = " ".join(str(name or "").split())[:50]
        if not name or name.casefold() == "anonymous":
            return False
        rows = self.data.setdefault(key, [])
        folded = name.casefold()
        for row in rows:
            if str(row.get("name") or "").casefold() == folded:
                return False
        row = {"name": name, "at": utc_now(), "total": 1}
        if platform:
            row["platform"] = platform
            row["id"] = person_id(platform, "", name)
        rows.append(row)
        return True

    def _add_emojis(self, found):
        if not found:
            return
        counts = _clean_emojis(self.data.get("emojis"))
        for glyph, count in found.items():
            counts[glyph] = counts.get(glyph, 0) + int(count)
        self.data["emojis"] = keep_popular_emojis(counts, EMOJI_LIMIT)

    def _bump(self, rows, pid, name, amount):
        row = _find(rows, pid)
        if row is None:
            row = {"id": pid, "name": name, "total": 0, "reachedAt": ""}
            rows.append(row)
        row["name"] = name or row["name"]
        row["total"] = int(row.get("total") or 0) + int(amount)
        row["reachedAt"] = utc_now()

    def _add_money(self, key, platform, name, amount_text):
        prefix, minor, scale = parse_amount(amount_text)
        if minor <= 0:
            return False
        rows = self.data.setdefault(key, [])
        self._bump_money(rows, person_id(platform, "", name), name, prefix, minor, scale)
        return True

    def _bump_money(self, rows, pid, name, prefix, minor, scale):
        row = None
        for item in rows:
            if item.get("id") == pid and item.get("currency") == prefix and int(item.get("scale") or 1) == scale:
                row = item
                break
        if row is None:
            row = {
                "id": pid,
                "name": name,
                "currency": prefix,
                "scale": scale,
                "total": 0,
                "display": "",
                "reachedAt": "",
            }
            rows.append(row)
        row["name"] = name or row["name"]
        row["total"] = int(row.get("total") or 0) + int(minor)
        row["display"] = format_amount(prefix, row["total"], scale)
        row["reachedAt"] = utc_now()

    def _links(self, at_value):
        return (
            self._one_link("twitch", at_value),
            self._one_link("youtube", at_value),
        )

    def note_obs_start(self, when=None):
        """Remember the OBS Start Streaming time and use it for moment links."""
        with self.lock:
            if not self._ready():
                return ""
            stamp = when or utc_now()
            self.data["obsStartedAt"] = stamp
            self._fill_links()
            self._save()
            return stamp

    def _one_link(self, platform, at_value):
        row = self.data["broadcasts"][platform]
        video_id = row.get("videoId") or ""
        started = parse_time(self.data.get("obsStartedAt")) or parse_time(row.get("startedAt"))
        moment = parse_time(at_value)
        if not video_id or started is None or moment is None:
            return ""
        seconds = int((moment - started).total_seconds())
        if platform == "twitch":
            return "https://www.twitch.tv/videos/%s?t=%s" % (video_id, twitch_offset(seconds))
        return "https://www.youtube.com/watch?v=%s&t=%ds" % (video_id, max(0, seconds))

    def _fill_links(self):
        for moment in self.data["moments"]:
            twitch_url, youtube_url = self._links(moment.get("at"))
            if twitch_url and not moment.get("twitchUrl"):
                moment["twitchUrl"] = twitch_url
            if youtube_url and not moment.get("youtubeUrl"):
                moment["youtubeUrl"] = youtube_url

    def _save(self):
        if self.data is None:
            return
        day = self.data["day"]
        os.makedirs(self.stats_dir, exist_ok=True)
        self._atomic(os.path.join(self.stats_dir, day + ".json"), self.data)
        self._write_pointer(day)

    def _atomic(self, path, payload):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp, path)

    def _poll_twitch(self, config):
        channel = str((config or {}).get("twitchChannel") or "").strip().lstrip("#")
        if not channel:
            return
        try:
            html = self._fetch("https://www.twitch.tv/" + urllib_quote(channel))
        except OSError:
            return
        match = re.search(r'clientId="([a-z0-9]+)"', html or "")
        if not match:
            return
        payload = json.dumps({
            "query": TWITCH_QUERY,
            "variables": {"login": channel.lower()},
        }).encode("utf-8")
        try:
            body = self._fetch(
                "https://gql.twitch.tv/gql",
                data=payload,
                headers={
                    "Client-ID": match.group(1),
                    "Content-Type": "application/json",
                },
            )
            parsed = json.loads(body)
        except (OSError, json.JSONDecodeError, TypeError):
            return
        user = ((parsed or {}).get("data") or {}).get("user") or {}
        followers = ((user.get("followers") or {}).get("totalCount"))
        stream = user.get("stream") or {}
        video_id = ""
        started = stream.get("createdAt") or ""
        edges = ((user.get("videos") or {}).get("edges") or [])
        if stream and edges:
            node = (edges[0] or {}).get("node") or {}
            published = parse_time(node.get("publishedAt"))
            created = parse_time(started)
            if published and created and abs((published - created).total_seconds()) <= 15 * 60:
                video_id = str(node.get("id") or "")
        if followers is not None:
            self.note_followers(followers)
        if stream.get("viewersCount") is not None:
            self.note_viewers("twitch", stream.get("viewersCount"))
        if started or video_id:
            self.note_broadcast("twitch", video_id, started)

    def _poll_youtube(self, config):
        with self.lock:
            if self.data is None:
                return
            video_id = (self.data["broadcasts"]["youtube"].get("videoId") or "")
        if not video_id:
            return
        try:
            html = self._fetch("https://www.youtube.com/watch?v=" + urllib_quote(video_id))
        except OSError:
            return
        viewers, started = parse_youtube_watch(html or "")
        if viewers is not None:
            self.note_viewers("youtube", viewers)
        if started:
            self.note_broadcast("youtube", video_id, started)


def urllib_quote(value):
    from urllib.parse import quote
    return quote(str(value), safe="")


def _urlopen(url, data=None, headers=None):
    head = {"User-Agent": USER_AGENT, "Accept-Language": "en-US"}
    if headers:
        head.update(headers)
    request = urllib.request.Request(url, data=data, headers=head)
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8", "replace")


def parse_youtube_watch(html):
    viewers = None
    match = re.search(r'"concurrentViewers"\s*:\s*"(\d+)"', html or "")
    if not match:
        match = re.search(r'([\d,]+)\s+watching now', html or "", re.IGNORECASE)
    if match:
        try:
            viewers = int(match.group(1).replace(",", ""))
        except ValueError:
            viewers = None
    started = ""
    for pattern in (r'"startTimestamp"\s*:\s*"([^"]+)"', r'"actualStartTime"\s*:\s*"([^"]+)"'):
        found = re.search(pattern, html or "")
        if found:
            started = found.group(1)
            break
    return viewers, started


def member_name_from_item(item):
    """Display name when the website chat item is a paid membership join."""
    if not isinstance(item, dict):
        return ""
    renderer = item.get("liveChatMembershipItemRenderer")
    if not isinstance(renderer, dict):
        return ""
    header = _collect_text({
        "headerSubtext": renderer.get("headerSubtext"),
        "headerPrimaryText": renderer.get("headerPrimaryText"),
    })
    folded = header.casefold()
    if re.search(r"\b(months?|years?|milestone)\b", folded):
        return ""
    if not re.search(r"new member|welcome|upgrad", folded):
        return ""
    author = (renderer.get("authorName") or {}).get("simpleText") or ""
    return " ".join(str(author).split())[:50]


def gift_count_from_renderer(renderer):
    if not isinstance(renderer, dict):
        return 0
    found = _find_count(renderer)
    if found:
        return found
    text = _collect_text(renderer)
    match = re.search(r"\b(\d{1,4})\b", text)
    if match and re.search(r"gift", text, re.IGNORECASE):
        return int(match.group(1))
    return 1 if re.search(r"gift", text, re.IGNORECASE) else 0


def _find_count(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in ("giftedmembershipscount", "giftmembershipscount", "count") and isinstance(item, int):
                return item
            found = _find_count(item)
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_count(item)
            if found:
                return found
    return 0


def _collect_text(value):
    parts = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("simpleText", "text") and isinstance(item, str):
                parts.append(item)
            else:
                parts.append(_collect_text(item))
    elif isinstance(value, list):
        for item in value:
            parts.append(_collect_text(item))
    return " ".join(part for part in parts if part)


def platform_of(row):
    pid = str(row.get("id") or "")
    if pid.startswith("twitch:"):
        return "twitch"
    if pid.startswith("youtube:"):
        return "youtube"
    platform = str(row.get("platform") or "").strip().lower()
    if platform in ("twitch", "youtube"):
        return platform
    return ""


def moment_votes(row):
    ballots = row.get("ballots")
    if isinstance(ballots, list):
        return sum(1 for ballot in ballots if isinstance(ballot, dict) and ballot.get("id"))
    return int(row.get("votes") or 0)


def find_moment(moments, query):
    if not moments or not query:
        return None
    if query.isdigit():
        index = int(query)
        if index < 1 or index > len(moments):
            return None
        return moments[index - 1]
    folded = query.casefold()
    exact = [row for row in moments if str(row.get("title") or "").casefold() == folded]
    if exact:
        return exact[-1]
    partial = [row for row in moments if folded in str(row.get("title") or "").casefold()]
    if len(partial) == 1:
        return partial[0]
    return None


def cast_vote(moments, target, pid, voted_at):
    for moment in moments:
        ballots = moment.get("ballots")
        if not isinstance(ballots, list):
            continue
        if any(isinstance(ballot, dict) and ballot.get("id") == pid for ballot in ballots):
            if moment is target:
                return
            moment["ballots"] = [
                ballot for ballot in ballots
                if not (isinstance(ballot, dict) and ballot.get("id") == pid)
            ]
            break
    ballots = target.get("ballots")
    if not isinstance(ballots, list):
        ballots = []
        target["ballots"] = ballots
    ballots.append({"id": pid, "at": voted_at})


def rank_moments(rows):
    voted = []
    rest = []
    for row in rows or []:
        if moment_votes(row) > 0:
            voted.append(row)
        else:
            rest.append(row)
    voted.sort(key=lambda row: (-moment_votes(row), row.get("at") or ""))
    rest.sort(key=lambda row: row.get("at") or "", reverse=True)
    return voted + rest


PERK_OPEN_NAMES = {
    "bits": "VIP for the day",
    "donations": "Voice changer",
    "gifts": "Background effect",
    "chat": "Soundboard",
}

PERK_CATCH_HINTS = {
    "bits": "Cheer more than that to take it.",
    "donations": "Donate more than that to take it.",
    "gifts": "Gift more than that to take it.",
    "chat": "Comment more than that to take it.",
}

# Legacy templates (name, score). Prefer title-aware _catch_line below.
PERK_CATCH = {
    "bits": "@%s holds VIP for the day with %s. Cheer more than that to take it.",
    "donations": "@%s holds the voice changer with %s. Donate more than that to take it.",
    "gifts": "@%s holds the background effect with %s. Gift more than that to take it.",
    "chat": "@%s holds the soundboard with %s. Comment more than that to take it.",
}


def _count_phrase(total, word):
    count = int(total or 0)
    if count == 1:
        return "1 " + word
    return "%s %ss" % (count, word)


def _catch_line(key, standing):
    title = reward_title(key) or PERK_OPEN_NAMES.get(key) or "this perk"
    hint = PERK_CATCH_HINTS.get(key) or "Pass their total to take it."
    if _ACTIVE_PERKS is None and key in PERK_CATCH:
        return PERK_CATCH[key] % (standing["name"], standing["score"])
    return "@%s holds %s with %s. %s" % (standing["name"], title, standing["score"], hint)


def _join_names(names):
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return names[0] + " and " + names[1]
    return ", ".join(names[:-1]) + ", and " + names[-1]


def _first_row(rows):
    return rows[0] if rows else None


def _gift_rows(data):
    rows = []
    for source in ("giftSubs", "giftMemberships"):
        for row in data.get(source) or []:
            if isinstance(row, dict) and int(row.get("total") or 0) > 0:
                rows.append(row)
    rows.sort(key=lambda row: (-int(row.get("total") or 0), row.get("reachedAt") or ""))
    return rows


def _donation_rows(data):
    merged = {}
    for source, default_platform in (("superChats", "youtube"), ("donations", "twitch")):
        for row in data.get(source) or []:
            if not isinstance(row, dict):
                continue
            name = " ".join(str(row.get("name") or "").split())
            pid = str(row.get("id") or "")
            if not name or not pid:
                continue
            currency = row.get("currency") or ""
            scale = int(row.get("scale") or 1)
            platform = platform_of(row) or default_platform
            key = (pid, currency, scale, platform)
            total = int(row.get("total") or 0)
            item = merged.get(key)
            if item is None:
                merged[key] = {
                    "id": pid,
                    "name": name,
                    "total": total,
                    "platform": platform,
                    "display": format_amount(currency, total, scale),
                    "reachedAt": row.get("reachedAt") or "",
                }
                continue
            item["total"] += total
            item["display"] = format_amount(currency, item["total"], scale)
            reached = row.get("reachedAt") or ""
            if reached > item["reachedAt"]:
                item["reachedAt"] = reached
    rows = list(merged.values())
    rows.sort(key=lambda row: (-row["total"], row["reachedAt"]))
    return rows


def donation_board(data):
    """YouTube Super Chats and Twitch charity donations, biggest personal total first."""
    merged = {}
    for source, default_platform in (("superChats", "youtube"), ("donations", "twitch")):
        for row in data.get(source) or []:
            if not isinstance(row, dict):
                continue
            name = " ".join(str(row.get("name") or "").split())
            if not name:
                continue
            currency = row.get("currency") or ""
            scale = int(row.get("scale") or 1)
            platform = platform_of(row) or default_platform
            key = (str(row.get("id") or name.casefold()), currency, scale, platform)
            total = int(row.get("total") or 0)
            item = merged.get(key)
            if item is None:
                merged[key] = {
                    "name": name,
                    "total": total,
                    "currency": currency,
                    "scale": scale,
                    "platform": platform,
                    "reachedAt": row.get("reachedAt") or "",
                }
                continue
            item["total"] += total
            item["name"] = name or item["name"]
            reached = row.get("reachedAt") or ""
            if reached > item["reachedAt"]:
                item["reachedAt"] = reached
    rows = list(merged.values())
    rows.sort(key=lambda row: (-row["total"], row["reachedAt"]))
    board = []
    for row in rows:
        board.append({
            "name": row["name"],
            "total": row["total"],
            "display": format_amount(row["currency"], row["total"], row["scale"]),
            "currency": row["currency"],
            "platform": row["platform"],
        })
    return board


def gifted_board(data):
    """Twitch gifted subs and YouTube gifted memberships, highest total first."""
    rows = []
    for source, unit, platform in (
        ("giftSubs", "sub", "twitch"),
        ("giftMemberships", "membership", "youtube"),
    ):
        for row in data.get(source) or []:
            if not isinstance(row, dict):
                continue
            name = " ".join(str(row.get("name") or "").split())
            if not name:
                continue
            rows.append({
                "name": name,
                "total": int(row.get("total") or 0),
                "reachedAt": row.get("reachedAt") or "",
                "platform": platform_of(row) or platform,
                "unit": unit,
            })
    rows.sort(key=lambda row: (-row["total"], row["reachedAt"]))
    for row in rows:
        row.pop("reachedAt", None)
    return rows


def _clean_command_uses(rows):
    cleaned = []
    if not isinstance(rows, list):
        return cleaned
    for row in rows:
        if not isinstance(row, dict):
            continue
        category = str(row.get("category") or "").strip().lower()
        item = clean_item(row.get("item"))
        name = " ".join(str(row.get("name") or "").split())[:50]
        platform = str(row.get("platform") or "").strip().lower()
        if category not in REWARD_GATES or not item or not name or platform not in ("twitch", "youtube"):
            continue
        cleaned.append({
            "at": str(row.get("at") or ""),
            "category": category,
            "item": item,
            "name": name,
            "platform": platform,
        })
        if len(cleaned) >= COMMAND_USE_LIMIT:
            break
    return cleaned


def command_report(rows):
    uses = _clean_command_uses(rows)
    totals = {}
    people = {}
    for row in uses:
        item_key = (row["category"], row["item"])
        totals[item_key] = totals.get(item_key, 0) + 1
        person_key = (row["name"], row["platform"], row["category"], row["item"])
        people[person_key] = people.get(person_key, 0) + 1
    popular = [
        {"category": category, "item": item, "total": total}
        for (category, item), total in totals.items()
    ]
    popular.sort(key=lambda row: (-row["total"], row["category"], row["item"]))
    by_person = [
        {"name": name, "platform": platform, "category": category, "item": item, "total": total}
        for (name, platform, category, item), total in people.items()
    ]
    by_person.sort(key=lambda row: (-row["total"], row["name"].lower(), row["category"], row["item"]))
    return uses, popular, by_person


def _name_list(rows):
    names = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        name = " ".join(str(row.get("name") or "").split())
        if name:
            names.append(name)
    return names


def _paid_names(data):
    paid = []
    for row in data.get("selfSubs") or []:
        if not isinstance(row, dict):
            continue
        name = " ".join(str(row.get("name") or "").split())
        if name:
            paid.append({"name": name, "platform": "twitch", "at": row.get("at") or ""})
    for row in data.get("members") or []:
        if not isinstance(row, dict):
            continue
        name = " ".join(str(row.get("name") or "").split())
        if name:
            paid.append({"name": name, "platform": "youtube", "at": row.get("at") or row.get("reachedAt") or ""})
    paid.sort(key=lambda row: row["at"])
    return [{"name": row["name"], "platform": row["platform"]} for row in paid]


def _find(rows, pid):
    for row in rows:
        if row.get("id") == pid:
            return row
    return None


def stream_start(data):
    """OBS start when it exists, otherwise the earlier broadcast start."""
    data = data or {}
    obs_start = parse_time(data.get("obsStartedAt"))
    if obs_start is not None:
        return obs_start
    starts = []
    broadcasts = data.get("broadcasts") or {}
    for platform in ("twitch", "youtube"):
        row = broadcasts.get(platform) or {}
        started = parse_time(row.get("startedAt"))
        if started is not None:
            starts.append(started)
    if not starts:
        return None
    return min(starts)


def stream_seconds(data, now=None):
    """Seconds from the stream start until now. None when the stream has no start."""
    started = stream_start(data)
    if started is None:
        return None
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return max(0, int((moment - started).total_seconds()))


def moment_offset(data, at_value):
    """Seconds from the stream start to a moment. None when either time is missing."""
    started = stream_start(data)
    moment = parse_time(at_value)
    if started is None or moment is None:
        return None
    return max(0, int((moment - started).total_seconds()))


def _raid_rows(rows):
    cleaned = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        name = " ".join(str(row.get("name") or "").split())
        if not name:
            continue
        raw = str(row.get("viewers") if row.get("viewers") is not None else "").strip()
        viewers = int(raw) if raw.isdigit() else 0
        cleaned.append({"name": name, "viewers": viewers})
    return cleaned


def public_snapshot(data):
    if not data:
        data = empty_day("")
    followers = data.get("followers") or {}
    start = followers.get("start")
    end = followers.get("end")
    gained = None if start is None or end is None else int(end) - int(start)
    peaks = data.get("peakViewers") or {}

    def people(rows):
        ranked = rank_rows(rows or [])
        return [{
            "name": row.get("name") or "",
            "total": int(row.get("total") or 0),
            "platform": platform_of(row),
        } for row in ranked]

    supers = rank_rows(data.get("superChats") or [])
    super_rows = [{
        "name": row.get("name") or "",
        "total": int(row.get("total") or 0),
        "display": row.get("display") or "",
        "currency": row.get("currency") or "",
        "platform": platform_of(row),
    } for row in supers]
    super_total = ""
    currencies = {row.get("currency") or "" for row in supers}
    scales = {int(row.get("scale") or 1) for row in supers}
    if len(currencies) == 1 and len(scales) == 1 and supers:
        minor = sum(int(row.get("total") or 0) for row in supers)
        super_total = format_amount(next(iter(currencies)), minor, next(iter(scales)))
    moments = rank_moments(data.get("moments"))
    bits = people(data.get("bits"))
    command_uses, command_totals, command_people = command_report(data.get("commandUses"))
    return {
        "day": data.get("day") or "",
        "peakTwitch": peaks.get("twitch"),
        "peakYoutube": peaks.get("youtube"),
        "followers": gained,
        "subs": int(data.get("subs") or 0),
        "bitsTotal": sum(row["total"] for row in bits),
        "bits": bits,
        "superTotal": super_total,
        "superChats": super_rows,
        "donations": donation_board(data),
        "giftSubs": people(data.get("giftSubs")),
        "giftMemberships": people(data.get("giftMemberships")),
        "gifted": gifted_board(data),
        "members": people(data.get("members")),
        "newFollows": _name_list(data.get("newFollows")),
        "newSubscribers": _name_list(data.get("newSubscribers")),
        "selfPaid": _paid_names(data),
        "comments": sum(int(row.get("total") or 0) for row in (data.get("commenters") or [])),
        "chatters": len(data.get("commenters") or []),
        "commenters": people(data.get("commenters")),
        "moments": [{
            "name": row.get("name") or "",
            "title": row.get("title") or "",
            "at": row.get("at") or "",
            "offset": moment_offset(data, row.get("at")),
            "votes": moment_votes(row),
            "platform": platform_of(row),
            "clipped": bool(row.get("clipped")),
        } for row in moments],
        "commandUses": command_uses,
        "commandTotals": command_totals,
        "commandPeople": command_people,
        "emojis": emoji_board(data.get("emojis")),
        "raids": len(_raid_rows(data.get("raids"))),
        "raiders": [{
            "name": row["name"],
            "viewers": row["viewers"],
            "platform": "twitch",
        } for row in _raid_rows(data.get("raids"))],
        "raidViewers": sum(row["viewers"] for row in _raid_rows(data.get("raids"))),
        "streamSeconds": stream_seconds(data),
    }
