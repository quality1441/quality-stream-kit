import unittest

import chat_server


def _message(runs, amount=""):
    renderer = {
        "id": "m1",
        "authorName": {"simpleText": "Rio"},
        "message": {"runs": runs},
    }
    if amount:
        renderer["purchaseAmountText"] = {"simpleText": amount}
    return {
        "addChatItemAction": {
            "item": {"liveChatTextMessageRenderer": renderer},
        },
    }


class YoutubeEmojiTests(unittest.TestCase):
    def test_shortcut_becomes_the_emoji_character(self):
        found = chat_server.web_chat_messages([_message([
            {"text": "that was "},
            {"emoji": {
                "emojiId": "UCxxxx/rolling",
                "shortcuts": [":rolling_on_the_floor_laughing:", ":rofl:"],
            }},
        ])])
        self.assertEqual(found[0]["text"], "that was \U0001f923")
        self.assertEqual(found[0]["emotes"], [])

    def test_emoji_id_wins_over_the_shortcut(self):
        found = chat_server.web_chat_messages([_message([
            {"emoji": {
                "emojiId": "\U0001f602",
                "shortcuts": [":face_with_tears_of_joy:"],
            }},
        ])])
        self.assertEqual(found[0]["text"], "\U0001f602")

    def test_custom_emote_keeps_its_image(self):
        url = "https://yt3.ggpht.com/qaul-wave=s64"
        found = chat_server.web_chat_messages([_message([
            {"text": "hi "},
            {"emoji": {
                "emojiId": "UCxxxx/qaul",
                "shortcuts": [":qaul_wave:"],
                "isCustomEmoji": True,
                "image": {"thumbnails": [{"url": url, "width": 64, "height": 64}]},
            }},
        ])])
        self.assertEqual(found[0]["text"], "hi :qaul_wave:")
        self.assertEqual(found[0]["emotes"], [{
            "url": url,
            "start": 3,
            "end": 13,
        }])

    def test_image_after_an_emoji_uses_utf16_positions(self):
        url = "https://fonts.gstatic.com/s/e/notoemoji/latest/1f44d/emoji.svg"
        found = chat_server.web_chat_messages([_message([
            {"text": "\U0001f923 "},
            {"emoji": {
                "shortcuts": [":channel_only:"],
                "image": {"thumbnails": [
                    {"url": "//fonts.gstatic.com/s/e/notoemoji/latest/1f44d/emoji.svg", "width": 24},
                ]},
            }},
        ])])
        self.assertEqual(found[0]["emotes"][0]["url"], url)
        self.assertEqual(found[0]["emotes"][0]["start"], 3)
        self.assertEqual(found[0]["emotes"][0]["end"], 16)

    def test_super_chat_amount_shifts_the_image(self):
        url = "https://yt3.googleusercontent.com/custom=s32"
        found = chat_server.web_chat_messages([{
            "addChatItemAction": {
                "item": {
                    "liveChatPaidMessageRenderer": {
                        "id": "paid",
                        "authorName": {"simpleText": "Ada"},
                        "purchaseAmountText": {"simpleText": "$5"},
                        "message": {"runs": [{
                            "emoji": {
                                "shortcuts": [":member_emote:"],
                                "isCustomEmoji": True,
                                "image": {"thumbnails": [{"url": url, "width": 32}]},
                            },
                        }]},
                    },
                },
            },
        }])
        self.assertEqual(found[0]["text"], "$5 :member_emote:")
        self.assertEqual(found[0]["emotes"][0]["start"], 3)
        self.assertEqual(found[0]["superChat"], "$5")

    def test_api_text_replaces_known_shortcuts_only(self):
        text = chat_server.replace_emoji_shortcuts(
            "nice :rolling_on_the_floor_laughing: and :not_a_real_emoji:"
        )
        self.assertEqual(text, "nice \U0001f923 and :not_a_real_emoji:")

    def test_thumbs_up_sign_and_heart_alias(self):
        self.assertEqual(chat_server._glyph_for_shortcut(":thumbs_up:"), "\U0001f44d")
        self.assertEqual(chat_server._glyph_for_shortcut(":heart:"), "\u2764\ufe0f")


if __name__ == "__main__":
    unittest.main()
