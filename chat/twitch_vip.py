"""Move the one Twitch VIP for the day when the bits leader changes.

Twitch only lets the broadcaster add or remove a VIP. That takes a user
token with the channel:manage:vips scope. With no token, the credits still
track the leader and no VIP call is sent.
"""

import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

HELIX = "https://api.twitch.tv/helix/"
LOGIN_OK = re.compile(r"^[a-z0-9_]{1,25}$")


def clean_login(value):
    login = str(value or "").strip().lower()
    if LOGIN_OK.match(login):
        return login
    return ""


class VipDesk:
    def __init__(self, channel, client_id, token, fetch=None, log=None):
        self.channel = clean_login(channel)
        self.client_id = str(client_id or "").strip()
        self.token = str(token or "").strip()
        self.fetch = fetch or helix_fetch
        self.log = log or (lambda message: None)
        self.lock = threading.Lock()
        self.wanted = ""
        self.applied = None
        self.running = False
        self.thread = None
        self.failed = ""
        self.warned = False
        self.ids = {}
        self.broadcaster_id = ""

    def hold(self, login):
        self._want(clean_login(login))

    def replace(self, remove, login):
        """Drop a leftover VIP, then give it to the current leader."""
        remove = clean_login(remove)
        login = clean_login(login)
        with self.lock:
            self.wanted = login
            self.failed = ""
            if remove and remove != login and not self.applied:
                self.applied = remove
            self._start()

    def clear(self, login):
        login = clean_login(login)
        with self.lock:
            self.wanted = ""
            if login and not self.applied:
                self.applied = login
            self._start()

    def join(self, timeout):
        with self.lock:
            thread = self.thread
        if thread is not None:
            thread.join(timeout)

    def _want(self, login):
        with self.lock:
            if login == self.wanted and (self.running or login == self.failed):
                return
            self.wanted = login
            if login != self.failed:
                self.failed = ""
            self._start()

    def _start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._loop, name="twitch-vip", daemon=True)
        self.thread.start()

    def _loop(self):
        while True:
            with self.lock:
                wanted = self.wanted
                applied = self.applied
                if applied == wanted:
                    self.running = False
                    return
            if not wanted and not applied:
                with self.lock:
                    if self.wanted:
                        continue
                    self.applied = ""
                    self.running = False
                    return
            if not self._configured():
                self._warn_once()
                with self.lock:
                    self.applied = wanted
                    if self.wanted != wanted:
                        continue
                    self.running = False
                    return
            if applied and applied != wanted:
                self._vip(applied, False)
            if wanted and wanted != applied:
                if not self._vip(wanted, True):
                    with self.lock:
                        if self.wanted == wanted:
                            self.failed = wanted
                            self.running = False
                            return
                    continue
            with self.lock:
                if self.wanted == wanted:
                    self.applied = wanted

    def _configured(self):
        return bool(self.channel and self.client_id and self.token)

    def _warn_once(self):
        if self.warned:
            return
        self.warned = True
        self.log(
            "VIP for the day needs twitchClientId and twitchAccessToken "
            "in chat-config.json. The token is the broadcaster's, with channel:manage:vips."
        )

    def _user_id(self, login):
        login = clean_login(login)
        if not login:
            return ""
        if login in self.ids:
            return self.ids[login]
        names = [login]
        if self.channel and self.channel not in names:
            names.append(self.channel)
        query = urllib.parse.urlencode([("login", name) for name in names])
        status, body = self._request("GET", HELIX + "users?" + query)
        if status != 200:
            self.log("Twitch did not look up %s (%s)." % (login, status))
            return ""
        try:
            data = json.loads(body or "{}")
        except json.JSONDecodeError:
            return ""
        for row in data.get("data") or []:
            found = clean_login(row.get("login"))
            user_id = str(row.get("id") or "")
            if found and user_id:
                self.ids[found] = user_id
        if self.channel and not self.broadcaster_id:
            self.broadcaster_id = self.ids.get(self.channel) or ""
        return self.ids.get(login) or ""

    def _vip(self, login, add):
        user_id = self._user_id(login)
        broadcaster_id = self.broadcaster_id or self._user_id(self.channel)
        if not user_id or not broadcaster_id:
            return False
        if user_id == broadcaster_id:
            return True
        query = urllib.parse.urlencode({
            "broadcaster_id": broadcaster_id,
            "user_id": user_id,
        })
        status, _body = self._request(
            "POST" if add else "DELETE",
            HELIX + "channels/vips?" + query,
        )
        if status in (200, 204, 404, 409):
            return True
        if status == 422:
            self.log("Twitch VIP list is full, so %s was not added." % login)
        else:
            verb = "add" if add else "remove"
            self.log("Twitch did not %s VIP for %s (%s)." % (verb, login, status))
        return False

    def _request(self, method, url):
        headers = {
            "Authorization": "Bearer " + self.token,
            "Client-Id": self.client_id,
        }
        try:
            return self.fetch(method, url, headers)
        except OSError as exc:
            self.log("Twitch VIP call failed: %s" % exc)
            return 0, ""


def helix_fetch(method, url, headers):
    request = urllib.request.Request(url, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        return exc.code, body
