import json
import unittest

import chat_server

MOD = "https://static-cdn.jtvnw.net/badges/v1/mod/2"
SUB = "https://static-cdn.jtvnw.net/badges/v1/sub12/2"
GLOBAL_SUB = "https://static-cdn.jtvnw.net/badges/v1/global-sub/2"
BITS = "https://static-cdn.jtvnw.net/badges/v1/bits/2"
GLOBAL_SUB = "https://static-cdn.jtvnw.net/badges/v1/global-sub/2"


def _catalog(*rows):
    data = []
    for set_id, version, url, title in rows:
        data.append({
            "set_id": set_id,
            "versions": [{
                "id": version,
                "image_url_2x": url,
                "title": title,
            }],
        })
    return {"data": data}


class TwitchBadgeTests(unittest.TestCase):
    def test_privmsg_keeps_badge_order(self):
        line = (
            "@badge-info=subscriber/12;badges=moderator/1,subscriber/12,premium/1;"
            "display-name=Juniper;id=abc;room-id=42 "
            ":juniper!juniper@juniper.tmi.twitch.tv PRIVMSG #qaulity :hello Kappa"
        )
        parsed = chat_server.parse_privmsg(line)
        self.assertEqual(parsed["badges"], [
            ("moderator", "1"),
            ("subscriber", "12"),
            ("premium", "1"),
        ])
        self.assertEqual(parsed["room_id"], "42")

    def test_channel_art_wins_and_unknown_badges_are_skipped(self):
        book = chat_server.TwitchBadgeBook("client", "token", fetch=lambda *args: (200, "{}"))
        book.global_map = chat_server._badge_rows(_catalog(
            ("moderator", "1", MOD, "Moderator"),
            ("subscriber", "12", GLOBAL_SUB, "Subscriber"),
            ("bits", "100", BITS, "Bits"),
        ))
        book.channel_map = chat_server._badge_rows(_catalog(
            ("subscriber", "12", SUB, "12-Month Subscriber"),
        ))
        self.assertEqual(
            book.resolve([("moderator", "1"), ("subscriber", "12"), ("premium", "1")]),
            [
                {"url": MOD, "title": "Moderator"},
                {"url": SUB, "title": "12-Month Subscriber"},
            ],
        )

    def test_catalog_refuses_a_non_twitch_image(self):
        rows = chat_server._badge_rows(_catalog(
            ("moderator", "1", "https://example.com/mod.png", "Moderator"),
        ))
        self.assertEqual(rows, {})

    def test_missing_token_does_not_fetch(self):
        called = []
        book = chat_server.TwitchBadgeBook("", "", fetch=lambda *args: called.append(args))
        book.load_global()
        book.load_global()
        self.assertEqual(called, [])
        self.assertTrue(book.global_loaded)

    def test_room_loads_channel_badges_once(self):
        seen = []

        def fetch(url, client_id, token):
            seen.append(url)
            body = json.dumps(_catalog(("subscriber", "6", SUB, "6-Month Subscriber")))
            return 200, body

        book = chat_server.TwitchBadgeBook("client", "oauth:token", fetch=fetch)
        book.note_room("99")
        book.note_room("99")
        self.assertEqual(len(seen), 1)
        self.assertIn("broadcaster_id=99", seen[0])
        self.assertEqual(book.token, "token")
        self.assertEqual(book.resolve([("subscriber", "6")])[0]["title"], "6-Month Subscriber")


if __name__ == "__main__":
    unittest.main()
