import unittest

import bundle_config
import streamerbot_pack


FOLLOW_EXPORT = (
    "U0JBRR+LCAAAAAAABADNVltr2zAUfh/sP5iQlhaq1PJNdqGMbLTbHla2pfSl9EGWjhMz3ybbTULpf5/"
    "kS2rHSdcNCvWDQfo+Hemc7+gcPbx/p2mjGAo6OtMe1EAOExqDHI6+rbWLVZaKYnTSILQsFqlQ2I9pGYXF"
    "+vpmg92DyMM0USCe6BN9A3DImQizogG7xtKfZTJlDZKUUdRicZiEcRnfbGwqUGGPFWPEae/EtLKRy5nbe"
    "kZroQoOudrY9Ajzdc9GOrcdZOlgI88ADxmcBoSanDqYt4erlv0uoawCwTC1wOU6cnyDICswKfIA28jlhk"
    "+ohZkT6L2VkFA/ArVrIUroISsWlRwuRRp/CfMiFWtJCmiU72N9h4SHyXwXq9XpMo2idKlNIxCFpqHrZVi"
    "wRe88c5GWmaJWnLyH0WhJ17kUYtcWgiY8jTcSDXCWJqwUApJiF1qIcD6XEnZ12dKmo49jM0I5UEQD6iML"
    "KJFR9jzkcYth7FiG51rdk9dbrDMVA6zjbWSvBk8Rztukueuij0+Du643eelPh3m2y5+cQQJXjTq3V7M7b"
    "Rj3mpiWgm2YNQl9FOkyBzGrsMGSUkSKuyiK7Oz0FBtE3bUJPnOJ45xSZWGyKOLogwrMeVBlxqFKlPOxX"
    "HmRsJTD0UEp7R8cjw9Dfj6uJT7CJ171HY8HW0qRE6g8/1oJpTcf2vFrv4GRWmPMKXNAygumaSPLDRhyiW"
    "/Ii2US6hHDZdwYLF1COF+oBJOe7tHfdLeBjKqsrA7cKSwvzI4w4bBSG/by4uQ5ze9pVBcLy97hfUxXN8"
    "8SahV2XKJO8AzD83TiBKqAYWRxU94N3bSQ6RpcJ8xkFsH/Ezys68arhA+/PHxv4Mq8Zt6b2NeJ5xCZ94"
    "Qji+kB8gkA4rYRuLaHfTn/hvLeeEk9ZLK40CwH/ll1l34dbda0/LqV/qU//3OX9aOU/ap743abbVvjjAm"
    "ApM2lfadjaRzL+1e70E4uwc+lfShmIO6bJjYEP0WhDHcfLMK45XeeLE/vI8OqZ6B6XAFXbb59NjVZMHw"
    "A1Y8qRKNsQSdYuvL4Bzn7u2C8CQAA"
)


class StreamerbotPackTest(unittest.TestCase):
    def test_decode_follow_export(self):
        payload = streamerbot_pack.decode_export(FOLLOW_EXPORT)
        action = payload["data"]["actions"][0]
        self.assertEqual(action["triggers"][0]["type"], 101)
        self.assertEqual(action["subActions"][0]["type"], 38)
        self.assertEqual(action["subActions"][1]["type"], 1002)
        self.assertEqual(action["subActions"][2]["type"], 38)
        self.assertEqual(payload["data"]["queues"][0]["name"], "Screen Alerts")

    def test_roundtrip_encode(self):
        original = streamerbot_pack.decode_export(FOLLOW_EXPORT)
        again = streamerbot_pack.decode_export(streamerbot_pack.encode_export(original))
        self.assertEqual(again["data"]["actions"][0]["name"], original["data"]["actions"][0]["name"])
        self.assertEqual(again["data"]["actions"][0]["triggers"][0]["type"], 101)

    def test_build_pack_uses_config(self):
        cfg = bundle_config.normalize({
            "streamerBot": {
                "alertScene": "Just Chatting",
                "alertSource": "Alerts",
            },
            "ports": {"alerts": 8766},
            "alerts": {"enterMs": 420, "holdMs": 3600, "exitMs": 380},
        })
        pack = streamerbot_pack.build_pack(cfg)
        self.assertEqual(pack["group"], "Quality Stream Kit")
        self.assertEqual(pack["delayMs"], 4400)
        self.assertEqual(pack["actionCount"], len(streamerbot_pack.ALERT_ACTIONS))
        self.assertTrue(pack["importString"].startswith("U0JBR"))
        payload = streamerbot_pack.decode_export(pack["importString"])
        actions = payload["data"]["actions"]
        self.assertEqual(len(actions), pack["actionCount"])
        follow = next(item for item in actions if item["name"] == "Twitch Follow")
        self.assertEqual(follow["group"], "Quality Stream Kit")
        self.assertEqual(follow["triggers"][0]["type"], 101)
        self.assertEqual(follow["subActions"][0]["sceneName"], "Just Chatting")
        self.assertEqual(follow["subActions"][0]["sourceName"], "Alerts")
        self.assertIn("type=follow", follow["subActions"][0]["url"])
        self.assertEqual(follow["subActions"][1]["value"], "4400")
        self.assertEqual(
            follow["subActions"][2]["url"],
            "http://127.0.0.1:8766/alert.html",
        )
        by_name = {item["name"]: item["triggers"][0]["type"] for item in actions}
        self.assertEqual(by_name["Twitch Raid"], 107)
        self.assertEqual(by_name["Streamlabs Donation"], 201)
        self.assertEqual(by_name["YouTube Super Chat"], 4006)
        self.assertEqual(by_name["YouTube Member"], 4008)
        self.assertEqual(by_name["YouTube Gift Membership"], 4014)
        self.assertEqual(by_name["YouTube Subscriber"], 4018)
        self.assertEqual(by_name["Ko-fi Donation"], 7001)
        # Stable IDs across rebuilds.
        again = streamerbot_pack.build_export_payload(cfg)
        self.assertEqual(follow["id"], again["data"]["actions"][0]["id"])


if __name__ == "__main__":
    unittest.main()
