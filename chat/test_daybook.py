import json
import os
import tempfile
import unittest

import daybook
import twitch_vip


class DaybookTests(unittest.TestCase):
    def setUp(self):
        daybook.apply_perks_config(None)
        daybook.apply_credits_config(None)
        self.tmp = tempfile.TemporaryDirectory()
        self.book = daybook.Daybook(self.tmp.name)
        self.book.arm(True)
        self.times = [
            "2026-10-27T20:00:01Z",
            "2026-10-27T20:00:02Z",
            "2026-10-27T20:00:03Z",
            "2026-10-27T20:00:04Z",
        ]
        daybook.utc_now = self._next_time

    def tearDown(self):
        daybook.apply_perks_config(None)
        daybook.apply_credits_config(None)
        self.tmp.cleanup()

    def _next_time(self):
        if self.times:
            return self.times.pop(0)
        return "2026-10-27T20:00:09Z"

    def test_bits_tie_keeps_the_first_person(self):
        self.book.add_bits("ada", "Ada", 500)
        self.book.add_bits("ben", "Ben", 500)
        snap = self.book.snapshot()
        self.assertEqual(snap["bits"][0]["name"], "Ada")
        self.assertEqual(snap["bits"][0]["platform"], "twitch")
        self.assertEqual(snap["bits"][1]["name"], "Ben")
        self.assertEqual(snap["bitsTotal"], 1000)

    def test_later_cheer_takes_the_lead(self):
        self.book.add_bits("ada", "Ada", 500)
        self.book.add_bits("ben", "Ben", 500)
        self.book.add_bits("ben", "Ben", 1)
        snap = self.book.snapshot()
        self.assertEqual(snap["bits"][0]["name"], "Ben")
        self.assertEqual(snap["bits"][0]["total"], 501)

    def test_mystery_gift_is_not_counted_twice(self):
        self.book.add_gift_subs("ada", "Ada", 5, "bomb1", True)
        self.book.add_gift_subs("ada", "Ada", 1, "bomb1", False)
        self.book.add_gift_subs("ben", "Ben", 1, "", False)
        snap = self.book.snapshot()
        totals = {row["name"]: row["total"] for row in snap["giftSubs"]}
        self.assertEqual(totals["Ada"], 5)
        self.assertEqual(totals["Ben"], 1)

    def test_super_chats_stay_in_their_currency(self):
        self.book.add_super_chat("Ada", "$5.00")
        self.book.add_super_chat("Ada", "$1.50")
        self.book.add_super_chat("Ben", "¥500")
        snap = self.book.snapshot()
        ada = [row for row in snap["superChats"] if row["name"] == "Ada"]
        ben = [row for row in snap["superChats"] if row["name"] == "Ben"]
        self.assertEqual(ada[0]["display"], "$6.50")
        self.assertEqual(ben[0]["display"], "¥500")
        self.assertNotEqual(ada[0]["currency"], ben[0]["currency"])
        self.assertEqual(snap["superTotal"], "")
        self.assertEqual(ada[0]["platform"], "youtube")

    def test_twitch_charity_amount_is_a_donation(self):
        self.assertEqual(daybook.donation_text(1000, "USD", 2), "$10.00")
        self.assertEqual(daybook.donation_text(500, "JPY", 0), "¥500")
        self.assertEqual(daybook.donation_text(0, "USD", 2), "")

    def test_twitch_donations_share_the_super_chat_board(self):
        self.book.add_super_chat("Juniper", "$20.00")
        self.book.add_donation("Ada", "$10.00")
        self.book.add_donation("Ada", "$5.00")
        snap = self.book.snapshot()
        self.assertEqual(snap["donations"][0]["name"], "Juniper")
        self.assertEqual(snap["donations"][0]["display"], "$20.00")
        self.assertEqual(snap["donations"][0]["platform"], "youtube")
        self.assertEqual(snap["donations"][1]["name"], "Ada")
        self.assertEqual(snap["donations"][1]["display"], "$15.00")
        self.assertEqual(snap["donations"][1]["platform"], "twitch")

    def test_moment_links_fill_in_later_and_stay_out_of_the_snapshot(self):
        self.assertTrue(self.book.consume_moment("twitch", "ada", "Ada", "!moment the clutch", "2026-10-27T20:10:00Z"))
        self.assertFalse(self.book.consume_moment("twitch", "ada", "Ada", "hello"))
        with open(os.path.join(self.book.stats_dir, self.book.data["day"] + ".json"), encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(saved["moments"][0]["twitchUrl"], "")
        self.book.note_broadcast("twitch", "2911815156", "2026-10-27T20:00:00Z")
        self.book.note_broadcast("youtube", "abc123XYZ01", "2026-10-27T20:00:00Z")
        with open(os.path.join(self.book.stats_dir, self.book.data["day"] + ".json"), encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(
            saved["moments"][0]["twitchUrl"],
            "https://www.twitch.tv/videos/2911815156?t=0h10m0s",
        )
        self.assertEqual(
            saved["moments"][0]["youtubeUrl"],
            "https://www.youtube.com/watch?v=abc123XYZ01&t=600s",
        )
        self.assertEqual(self.book.snapshot()["moments"][0]["offset"], 600)
        self.assertNotIn("twitchUrl", self.book.snapshot()["moments"][0])
        self.assertFalse(self.book.snapshot()["moments"][0]["clipped"])
        self.assertFalse(self.book.note_moment_clip("Ada", "not a moment", ""))
        self.assertTrue(self.book.note_moment_clip(
            "Ada",
            "the clutch",
            "https://clips.twitch.tv/ExampleClip",
        ))
        snap = self.book.snapshot()["moments"][0]
        self.assertTrue(snap["clipped"])
        self.assertNotIn("clipUrl", snap)
        self.assertNotIn("twitchUrl", snap)

    def test_a_past_day_can_be_read_without_moving_today(self):
        self.book.add_comment("twitch", "ada", "Ada", "hello")
        today = self.book.snapshot()["day"]
        past = os.path.join(self.book.stats_dir, "2026-11-04.json")
        with open(past, "w", encoding="utf-8") as handle:
            json.dump({
                "day": "2026-11-04",
                "commenters": [{
                    "id": "twitch:nia",
                    "name": "Nia",
                    "total": 3,
                    "reachedAt": "2026-11-05T00:00:00Z",
                }],
            }, handle)
        replay = self.book.snapshot("2026-11-04")
        self.assertEqual(replay["day"], "2026-11-04")
        self.assertEqual(replay["commenters"][0]["name"], "Nia")
        current = self.book.snapshot()
        self.assertEqual(current["day"], today)
        self.assertEqual(current["commenters"][0]["name"], "Ada")
        self.assertIsNone(self.book.snapshot("../2026-11-04"))
        self.assertIsNone(self.book.snapshot("nope"))

    def test_moment_cooldown_and_empty_title(self):
        self.assertTrue(self.book.consume_moment("twitch", "ada", "Ada", "!moments first", "2026-10-27T20:10:00Z"))
        self.assertTrue(self.book.consume_moment("twitch", "ada", "Ada", "!moment second", "2026-10-27T20:10:10Z"))
        self.assertTrue(self.book.consume_moment("twitch", "ada", "Ada", "!moment", "2026-10-27T20:12:00Z"))
        self.assertEqual(len(self.book.snapshot()["moments"]), 1)
        self.assertEqual(self.book.snapshot()["moments"][0]["title"], "first")

    def test_a_moment_pauses_clips_for_one_minute(self):
        opened = self.book.moment_gate(
            "twitch", "ada", "Ada", "the clutch", "2026-10-27T20:10:00Z"
        )
        self.assertEqual(opened["clip"], "yes")
        self.assertIn("!moment or !vote", opened["message"])
        echo = self.book.moment_gate(
            "twitch", "ada", "Ada", "the clutch", "2026-10-27T20:10:01Z"
        )
        self.assertEqual(echo["clip"], "no")
        self.assertEqual(echo["message"], "")
        upvote = self.book.moment_gate(
            "twitch", "ben", "Ben", "something else", "2026-10-27T20:10:20Z"
        )
        self.assertEqual(upvote["clip"], "no")
        self.assertTrue(self.book.consume_vote(
            "twitch", "nia", "Nia", "!vote", "2026-10-27T20:10:30Z"
        ))
        self.assertEqual(len(self.book.snapshot()["moments"]), 1)
        self.assertEqual(self.book.snapshot()["moments"][0]["votes"], 2)
        nxt = self.book.moment_gate(
            "twitch", "ben", "Ben", "boss down", "2026-10-27T20:11:00Z"
        )
        self.assertEqual(nxt["clip"], "yes")
        self.assertEqual(len(self.book.snapshot()["moments"]), 2)
        self.assertEqual(
            self.book.moment_result("Ada", "the clutch", "2026-10-27T20:10:30Z"),
            "",
        )
        self.assertTrue(self.book.note_moment_clip(
            "Ada", "the clutch", "https://clips.twitch.tv/ExampleClip"
        ))
        self.assertEqual(
            self.book.moment_result("Ada", "the clutch", "2026-10-27T20:11:00Z"),
            '@Ada\'s moment "the clutch" has 2 upvotes. https://clips.twitch.tv/ExampleClip',
        )
        self.assertEqual(
            self.book.moment_result("Ada", "the clutch", "2026-10-27T20:11:05Z"),
            "",
        )

    def test_a_moment_is_announced_once(self):
        self.assertTrue(self.book.consume_moment(
            "twitch", "ada", "Ada", "!moment the clutch", "2026-10-27T20:10:00Z"
        ))
        self.assertEqual(
            self.book.moment_notice("twitch", "ada", "Ada", "the clutch", "2026-10-27T20:10:01Z"),
            "@Ada just added a favorite moment from the stream: the clutch. Send !moment or !vote in the next minute to upvote it.",
        )
        self.assertEqual(
            self.book.moment_notice("twitch", "ada", "Ada", "the clutch", "2026-10-27T20:10:02Z"),
            "",
        )
        self.assertTrue(self.book.consume_moment("youtube", "", "@Nia", "!moment rain game"))
        self.assertEqual(
            self.book.moment_notice("youtube", "", "@Nia", "rain game"),
            "@Nia just added a favorite moment from the stream: rain game. Send !moment or !vote in the next minute to upvote it.",
        )
        self.assertEqual(self.book.moment_notice("youtube", "", "@Nia", "rain game"), "")

    def test_a_new_stream_on_a_new_day_starts_empty(self):
        self.book.add_comment("twitch", "ada", "Ada", "hello")
        self.book.set_live(False)
        with self.book.lock:
            self.book.data["day"] = "2000-01-01"
            self.book._save()
        self.book.set_live(True)
        snap = self.book.snapshot()
        self.assertEqual(snap["day"], daybook.local_day())
        self.assertEqual(snap["commenters"], [])

    def test_the_same_live_stream_keeps_its_day(self):
        self.book.set_live(True)
        self.book.add_comment("twitch", "ada", "Ada", "hello")
        with self.book.lock:
            self.book.data["day"] = "2000-01-01"
        self.book.set_live(True)
        self.assertEqual(self.book.snapshot()["day"], "2000-01-01")
        self.assertEqual(self.book.snapshot()["commenters"][0]["name"], "Ada")

    def test_vote_moves_and_the_favorite_leads(self):
        self.assertTrue(self.book.consume_moment("twitch", "ada", "Ada", "!moment the clutch", "2026-10-27T20:10:00Z"))
        self.assertTrue(self.book.consume_moment("twitch", "ben", "Ben", "!moment boss down", "2026-10-27T20:11:00Z"))
        self.assertFalse(self.book.consume_vote("twitch", "nia", "Nia", "hello"))
        self.assertTrue(self.book.consume_vote("twitch", "nia", "Nia", "!vote"))
        self.assertEqual(sum(row["votes"] for row in self.book.snapshot()["moments"]), 0)
        self.assertEqual(self.book.vote_help(), ["!vote 1", "!vote title", "1. the clutch", "2. boss down"])
        self.assertTrue(self.book.consume_vote("twitch", "nia", "Nia", "!vote boss down"))
        self.assertTrue(self.book.consume_vote("twitch", "rio", "Rio", "!vote 1", "2026-10-27T20:12:00Z"))
        self.assertTrue(self.book.consume_vote("twitch", "rio", "Rio", "!vote 1", "2026-10-27T20:12:30Z"))
        self.assertTrue(self.book.consume_vote("twitch", "nia", "Nia", "!vote clutch", "2026-10-27T20:13:00Z"))
        snap = self.book.snapshot()
        self.assertEqual([row["title"] for row in snap["moments"]], ["the clutch", "boss down"])
        self.assertEqual(snap["moments"][0]["votes"], 2)
        self.assertEqual(snap["moments"][0]["platform"], "twitch")
        self.assertEqual(snap["moments"][1]["votes"], 0)
        self.assertNotIn("ballots", snap["moments"][0])

    def test_vote_tie_keeps_the_earlier_moment(self):
        self.book.consume_moment("twitch", "ada", "Ada", "!moment the clutch", "2026-10-27T20:10:00Z")
        self.book.consume_moment("twitch", "ben", "Ben", "!moment boss down", "2026-10-27T20:11:00Z")
        self.book.consume_vote("twitch", "nia", "Nia", "!vote boss down")
        self.book.consume_vote("twitch", "rio", "Rio", "!vote the clutch")
        snap = self.book.snapshot()
        self.assertEqual(snap["moments"][0]["title"], "the clutch")
        self.assertEqual(snap["moments"][0]["votes"], 1)
        self.assertEqual(snap["moments"][1]["votes"], 1)

    def test_ambiguous_vote_and_empty_board_stay_quiet(self):
        self.assertTrue(self.book.consume_vote("twitch", "nia", "Nia", "!vote"))
        self.assertEqual(self.book.vote_help(), ["!vote 1", "!vote title", "No moments yet"])
        self.assertEqual(self.book.snapshot()["moments"], [])
        self.book.consume_moment("twitch", "ada", "Ada", "!moment boss down", "2026-10-27T20:10:00Z")
        self.book.consume_moment("twitch", "ben", "Ben", "!moment never down", "2026-10-27T20:11:00Z")
        self.book.consume_vote("twitch", "nia", "Nia", "!vote down")
        self.book.consume_vote("twitch", "rio", "Rio", "!vote 9")
        self.assertEqual(self.book.snapshot()["moments"][0]["votes"], 0)
        self.assertEqual(self.book.snapshot()["moments"][1]["votes"], 0)

    def test_followers_are_a_net_count(self):
        self.book.note_followers(100)
        self.book.note_followers(108)
        self.assertEqual(self.book.snapshot()["followers"], 8)
        self.book.note_viewers("twitch", 10)
        self.book.note_viewers("twitch", 4)
        self.assertEqual(self.book.snapshot()["peakTwitch"], 10)

    def test_raids_count_and_keep_the_viewers(self):
        self.book.add_raid("ada", "Ada", 40)
        self.book.add_raid("ben", "Ben", "12")
        self.book.add_raid("cy", "Cy", "nope")
        snap = self.book.snapshot()
        self.assertEqual(snap["raids"], 3)
        self.assertEqual(snap["raidViewers"], 52)
        self.assertEqual([row["name"] for row in snap["raiders"]], ["Ada", "Ben", "Cy"])
        self.assertEqual(snap["raiders"][0]["viewers"], 40)
        self.assertEqual(snap["raiders"][0]["platform"], "twitch")

    def test_stream_length_uses_the_earlier_start(self):
        self.book.note_broadcast("youtube", "abc", "2026-10-27T19:30:00Z")
        self.book.note_broadcast("twitch", "1", "2026-10-27T18:00:00Z")
        now = daybook.parse_time("2026-10-27T20:14:00Z")
        self.assertEqual(daybook.stream_seconds(self.book.data, now), 2 * 3600 + 14 * 60)
        self.assertIsNone(daybook.stream_seconds(daybook.empty_day("2026-10-27"), now))
        self.book.note_obs_start("2026-10-27T20:00:00Z")
        self.assertEqual(daybook.stream_seconds(self.book.data, now), 14 * 60)

    def test_obs_start_sets_the_moment_clock(self):
        self.book.note_broadcast("youtube", "abc123XYZ01", "2026-10-27T19:00:00Z")
        self.book.note_obs_start("2026-10-27T20:05:00Z")
        self.book.consume_moment("twitch", "ada", "Ada", "!moment the clutch", "2026-10-27T20:10:00Z")
        with open(os.path.join(self.book.stats_dir, self.book.data["day"] + ".json"), encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(saved["obsStartedAt"], "2026-10-27T20:05:00Z")
        self.assertEqual(
            saved["moments"][0]["youtubeUrl"],
            "https://www.youtube.com/watch?v=abc123XYZ01&t=300s",
        )
        self.assertEqual(self.book.snapshot()["moments"][0]["offset"], 300)

    def test_idle_book_does_not_record(self):
        quiet = daybook.Daybook(self.tmp.name)
        quiet.add_bits("ada", "Ada", 100)
        self.assertEqual(quiet.snapshot()["bits"], [])

    def test_youtube_watch_parse(self):
        html = '"concurrentViewers":"42" "startTimestamp":"2026-10-27T20:00:00Z"'
        viewers, started = daybook.parse_youtube_watch(html)
        self.assertEqual(viewers, 42)
        self.assertEqual(started, "2026-10-27T20:00:00Z")

    def test_new_member_is_kept_apart_from_a_gift(self):
        self.book.add_member("Sable")
        self.book.add_member("Wren")
        self.book.add_member("Sable")
        self.book.add_memberships("Pell", 3)
        self.assertTrue(self.book.add_follow("Ada"))
        self.assertFalse(self.book.add_follow("Ada"))
        self.assertTrue(self.book.add_youtube_subscriber("Kit"))
        self.assertTrue(self.book.add_self_sub("moss", "Moss"))
        self.assertFalse(self.book.add_self_sub("moss", "Moss"))
        snap = self.book.snapshot()
        self.assertEqual([(row["name"], row["total"]) for row in snap["members"]], [("Sable", 1), ("Wren", 1)])
        self.assertEqual(snap["members"][0]["platform"], "youtube")
        self.assertEqual(snap["giftMemberships"][0]["name"], "Pell")
        self.assertEqual(snap["gifted"][0]["name"], "Pell")
        self.assertEqual(snap["gifted"][0]["unit"], "membership")
        self.assertEqual(snap["gifted"][0]["platform"], "youtube")
        self.assertEqual(snap["newFollows"], ["Ada"])
        self.assertEqual(snap["newSubscribers"], ["Kit"])
        self.assertEqual(snap["subs"], 1)
        self.assertEqual(snap["selfPaid"], [
            {"name": "Sable", "platform": "youtube"},
            {"name": "Wren", "platform": "youtube"},
            {"name": "Moss", "platform": "twitch"},
        ])
        self.assertEqual(daybook.member_name_from_item({
            "liveChatMembershipItemRenderer": {
                "authorName": {"simpleText": "Sable"},
                "headerSubtext": {"runs": [{"text": "New member"}]},
            }
        }), "Sable")
        self.assertEqual(daybook.member_name_from_item({
            "liveChatMembershipItemRenderer": {
                "authorName": {"simpleText": "Sable"},
                "headerPrimaryText": {"simpleText": "Member for 6 months"},
            }
        }), "")

    def test_vip_follows_the_bits_leader_until_the_stream_ends(self):
        self.assertEqual(self.book.add_bits("ada", "Ada", 100), "ada")
        self.assertEqual(self.book.add_bits("ben", "Ben", 100), "ada")
        self.assertEqual(self.book.add_bits("ben", "Ben", 1), "ben")
        self.assertEqual(self.book.release_vip(), "ben")
        self.assertEqual(self.book.release_vip(), "")

    def test_open_vip_names_a_leftover_login(self):
        self.book.add_bits("ada", "Ada", 10)
        with self.book.lock:
            self.book.data["vip"] = ""
        self.book._write_vip_file("old_vip")
        hold, remove = self.book.open_vip()
        self.assertEqual(hold, "")
        self.assertEqual(remove, "old_vip")
        self.assertEqual(self.book._read_vip_file(), "")

    def test_a_reward_is_announced_when_the_leader_changes(self):
        self.book.add_bits("ada", "Ada", 100)
        self.assertEqual(self.book.pop_rewards(), [{
            "name": "Ada",
            "platform": "twitch",
            "reward": "VIP for the day",
            "category": "Most bits awarded of the day",
            "command": "VIP for the day",
            "list": "",
            "key": "bits",
        }])
        self.book.add_bits("ada", "Ada", 50)
        self.book.add_bits("ben", "Ben", 150)
        self.assertEqual(self.book.pop_rewards(), [])
        self.book.add_bits("ben", "Ben", 1)
        self.assertEqual(self.book.pop_rewards()[0]["name"], "Ben")
        again = daybook.Daybook(self.tmp.name)
        again.arm(True)
        again.add_bits("ben", "Ben", 10)
        self.assertEqual(again.pop_rewards(), [])

    def test_comments_from_both_platforms_share_one_total(self):
        self.book.add_comment("youtube", "nia", "Nia")
        self.book.add_comment("youtube", "nia", "Nia")
        self.book.add_comment("twitch", "ada", "Ada")
        snap = self.book.snapshot()
        self.assertEqual(snap["comments"], 3)
        self.assertEqual(snap["chatters"], 2)
        self.assertEqual([row["name"] for row in snap["commenters"]], ["Nia", "Ada"])
        self.assertEqual(snap["commenters"][0]["platform"], "youtube")
        self.assertEqual(snap["commenters"][1]["platform"], "twitch")

    def test_gift_renderer_count(self):
        renderer = {
            "authorName": {"simpleText": "Ada"},
            "header": {"runs": [{"text": "Gifted 5 memberships"}]},
            "giftedMembershipsCount": 5,
        }
        self.assertEqual(daybook.gift_count_from_renderer(renderer), 5)

    def test_voice_belongs_to_the_donation_leader(self):
        self.book.add_super_chat("Juniper", "$20.00")
        allowed = ["chipmunk", "deep"]
        self.assertEqual(self.book.grant_reward(
            "voice", "nope", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T20:50:00Z",
        ), "no")
        self.assertEqual(self.book.data.get("rewardUsed") or {}, {})
        self.assertEqual(self.book.grant_reward(
            "voice", "Chipmunk", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "voice", "deep", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T21:19:00Z",
        ), "wait")
        self.assertEqual(self.book.grant_reward(
            "voice", "nope", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T21:19:00Z",
        ), "no")
        self.assertEqual(self.book.data["rewardUsed"]["voice"], "2026-10-27T21:00:00Z")
        self.assertEqual(self.book.grant_reward(
            "voice", "deep", "youtube", "", "Sable", allowed, 20,
            now="2026-10-27T22:00:00Z",
        ), "no")
        again = daybook.Daybook(self.tmp.name)
        again.arm(True)
        self.assertEqual(again.grant_reward(
            "voice", "deep", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T21:19:00Z",
        ), "wait")
        self.assertEqual(again.grant_reward(
            "voice", "deep", "youtube", "", "Juniper", allowed, 20,
            now="2026-10-27T21:20:00Z",
        ), "yes")

    def test_a_successful_command_is_kept_for_the_day(self):
        self.book.add_super_chat("Juniper", "$20.00")
        self.book.add_comment("twitch", "nia", "Nia")
        self.assertEqual(self.book.grant_reward(
            "voice", "nope", "youtube", "", "Juniper", ["chipmunk"], 20,
            now="2026-10-27T21:00:00Z",
        ), "no")
        self.assertEqual(self.book.grant_reward(
            "voice", "chipmunk", "youtube", "", "Juniper", ["chipmunk"], 20,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "nia", "Nia", ["horn", "laugh"], 30,
            now="2026-10-27T21:05:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "sound", "laugh", "twitch", "nia", "Nia", ["horn", "laugh"], 30,
            now="2026-10-27T21:06:00Z",
        ), "wait")
        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "nia", "Nia", ["horn", "laugh"], 30,
            now="2026-10-27T21:35:00Z",
        ), "yes")
        again = daybook.Daybook(self.tmp.name)
        again.arm(True)
        snap = again.snapshot()
        self.assertEqual(snap["commandUses"], [
            {"at": "2026-10-27T21:00:00Z", "category": "voice", "item": "chipmunk", "name": "Juniper", "platform": "youtube"},
            {"at": "2026-10-27T21:05:00Z", "category": "sound", "item": "horn", "name": "Nia", "platform": "twitch"},
            {"at": "2026-10-27T21:35:00Z", "category": "sound", "item": "horn", "name": "Nia", "platform": "twitch"},
        ])
        self.assertEqual(snap["commandTotals"], [
            {"category": "sound", "item": "horn", "total": 2},
            {"category": "voice", "item": "chipmunk", "total": 1},
        ])
        self.assertEqual(snap["commandPeople"], [
            {"name": "Nia", "platform": "twitch", "category": "sound", "item": "horn", "total": 2},
            {"name": "Juniper", "platform": "youtube", "category": "voice", "item": "chipmunk", "total": 1},
        ])

    def test_sound_uses_the_twitch_login(self):
        self.book.add_comment("twitch", "cool_user", "Cool User")
        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "cool_user", "Cool User", ["horn"], 30,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "someone", "Cool User", ["horn"], 30,
            now="2026-10-27T21:10:00Z",
        ), "no")

    def test_effect_belongs_to_the_gift_leader(self):
        self.book.add_gift_subs("moss", "Moss", 2, "", False)
        self.book.consume_moment("youtube", "", "Nia", "!moment the clutch")
        self.book.consume_vote("twitch", "ada", "Ada", "!vote 1")
        allowed = ["confetti"]
        self.assertEqual(self.book.grant_reward(
            "effect", "confetti", "twitch", "moss", "Moss", allowed, 20,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "effect", "confetti", "youtube", "", "Nia", allowed, 20,
            now="2026-10-27T21:10:00Z",
        ), "no")

    def test_a_new_leader_can_use_the_reward_immediately(self):
        self.book.add_super_chat("Juniper", "$20.00")
        self.book.add_comment("twitch", "nia", "Nia")
        self.assertEqual(self.book.grant_reward(
            "voice", "chipmunk", "youtube", "", "Juniper", ["chipmunk"], 20,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.book.add_super_chat("Juniper", "$1.00")
        self.assertEqual(self.book.grant_reward(
            "voice", "chipmunk", "youtube", "", "Juniper", ["chipmunk"], 20,
            now="2026-10-27T21:05:00Z",
        ), "wait")
        self.book.add_super_chat("Sable", "$30.00")
        self.assertNotIn("voice", self.book.data.get("rewardUsed") or {})
        self.assertEqual(self.book.grant_reward(
            "voice", "chipmunk", "youtube", "", "Sable", ["chipmunk"], 20,
            now="2026-10-27T21:06:00Z",
        ), "yes")

        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "nia", "Nia", ["horn"], 30,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.book.add_comment("twitch", "ada", "Ada")
        self.book.add_comment("twitch", "ada", "Ada")
        self.assertNotIn("sound", self.book.data.get("rewardUsed") or {})
        self.assertEqual(self.book.grant_reward(
            "sound", "horn", "twitch", "ada", "Ada", ["horn"], 30,
            now="2026-10-27T21:10:00Z",
        ), "yes")

        self.book.add_gift_subs("moss", "Moss", 2, "", False)
        self.book.consume_moment("youtube", "", "Nia", "!moment the clutch")
        self.book.consume_vote("twitch", "ben", "Ben", "!vote 1")
        self.assertEqual(self.book.grant_reward(
            "effect", "confetti", "twitch", "moss", "Moss", ["confetti"], 20,
            now="2026-10-27T21:00:00Z",
        ), "yes")
        self.assertEqual(self.book.grant_reward(
            "effect", "confetti", "youtube", "", "Nia", ["confetti"], 20,
            now="2026-10-27T21:05:00Z",
        ), "no")
        self.book.consume_moment("twitch", "ada", "Ada", "!moment the save")
        self.book.consume_vote("twitch", "ben", "Ben", "!vote the save")
        self.assertIn("effect", self.book.data.get("rewardUsed") or {})
        self.assertEqual(self.book.grant_reward(
            "effect", "confetti", "twitch", "ada", "Ada", ["confetti"], 20,
            now="2026-10-27T21:06:00Z",
        ), "no")

    def test_perks_lists_only_the_seats_this_viewer_holds(self):
        self.assertIn("No seats are taken yet", self.book.perk_message("twitch", "ada", "Ada"))
        self.book.add_bits("ada", "Ada", 500)
        self.book.add_donation("Juniper", "$20.00")
        self.book.add_comment("twitch", "nia", "Nia", "hello")
        self.book.add_comment("twitch", "nia", "Nia", "again")
        self.book.add_gift_subs("moss", "Moss", 2, "", False)
        held = self.book.perk_message("twitch", "ada", "Ada")
        self.assertIn("VIP for the day.", held)
        self.assertNotIn("!chipmunk", held)
        donor = self.book.perk_message("twitch", "", "Juniper")
        self.assertIn("!chipmunk", donor)
        self.assertNotIn("Cheer more than that", donor)
        stranger = self.book.perk_message("twitch", "sable", "Sable")
        self.assertIn("@Ada holds VIP for the day with 500 bits. Cheer more than that to take it.", stranger)
        self.assertIn("@Juniper holds the voice changer with $20.00. Donate more than that to take it.", stranger)
        self.assertIn("@Moss holds the background effect with 2 gifts. Gift more than that to take it.", stranger)
        self.assertIn("@Nia holds the soundboard with 2 comments. Comment more than that to take it.", stranger)
        self.assertNotIn("still open", stranger)

    def test_perks_can_be_disabled_or_renamed(self):
        daybook.apply_perks_config({"enabled": False, "titles": {}, "lines": {}})
        self.book.add_bits("ada", "Ada", 100)
        self.assertEqual(self.book.pop_rewards(), [])
        self.assertEqual(
            self.book.perk_message("twitch", "ada", "Ada"),
            "Perks are turned off on this channel.",
        )
        daybook.apply_perks_config({
            "enabled": True,
            "titles": {
                "bits": "Golden Badge",
                "donations": "",
                "gifts": "Background effect",
                "chat": "Soundboard",
            },
            "lines": {
                "bits": "Golden Badge: wear it proud.",
                "donations": "",
                "gifts": "Background effect.",
                "chat": "Soundboard.",
            },
        })
        self.book.add_bits("ben", "Ben", 200)
        notice = self.book.pop_rewards()[0]
        self.assertEqual(notice["reward"], "Golden Badge")
        self.book.add_donation("Juniper", "$5.00")
        self.assertEqual(self.book.pop_rewards(), [])
        held = self.book.perk_message("twitch", "ben", "Ben")
        self.assertIn("Golden Badge: wear it proud.", held)

    def test_reward_alerts_use_credits_card_titles(self):
        daybook.apply_credits_config({
            "cards": {
                "bits": {"enabled": True, "title": "Top Cheerers"},
                "donations": {"enabled": False, "title": "Biggest donation of the day"},
            }
        })
        daybook.apply_perks_config({
            "enabled": True,
            "titles": {
                "bits": "VIP for the day",
                "donations": "Voice changer",
                "gifts": "Background effect",
                "chat": "Soundboard",
            },
            "lines": {},
        })
        self.book.add_bits("ada", "Ada", 100)
        notice = self.book.pop_rewards()[0]
        self.assertEqual(notice["category"], "Top Cheerers")
        self.book.add_donation("Juniper", "$20.00")
        self.assertEqual(self.book.pop_rewards(), [])

    def test_a_refused_command_names_the_owner(self):
        self.assertEqual(
            self.book.reward_owner_message("voice", "youtube", "", "Sable"),
            "Nobody owns this command yet.",
        )
        self.book.add_super_chat("Juniper", "$20.00")
        self.book.add_comment("twitch", "nia", "Nia")
        self.assertEqual(
            self.book.reward_owner_message("voice", "youtube", "", "Sable"),
            "@Juniper currently owns this command because they are the top donor.",
        )
        self.assertEqual(self.book.reward_owner_message("voice", "youtube", "", "Juniper"), "")
        self.assertEqual(
            self.book.reward_owner_message("sound", "twitch", "ada", "Ada"),
            "@Nia currently owns this command because they are the top commenter.",
        )
        self.book.add_gift_subs("moss", "Moss", 2, "", False)
        self.book.consume_moment("youtube", "", "Ada", "!moment the clutch")
        self.book.consume_vote("twitch", "ben", "Ben", "!vote 1")
        self.assertEqual(
            self.book.reward_owner_message("effect", "twitch", "sable", "Sable"),
            "@Moss currently owns this command because they are the top gifter.",
        )
        self.book.consume_moment("twitch", "moss", "Moss", "!moment the save")
        self.book.consume_vote("twitch", "ben", "Ben", "!vote the save")
        self.assertEqual(
            self.book.reward_owner_message("effect", "youtube", "", "Ada"),
            "@Moss currently owns this command because they are the top gifter.",
        )

    def test_a_reward_is_refused_until_the_stream_is_open(self):
        self.book.add_donation("Ada", "$10.00")
        quiet = daybook.Daybook(self.tmp.name)
        self.assertEqual(quiet.grant_reward(
            "voice", "robot", "twitch", "ada", "Ada", ["robot"], 20,
            now="2026-10-27T21:00:00Z",
        ), "no")

    def test_emojis_are_counted_without_a_prize(self):
        self.assertEqual(daybook.emoji_counts("Kappa PogChamp"), {})
        self.assertEqual(daybook.emoji_counts("hello Kappa 😀", [{"start": 6, "end": 10}]), {"😀": 1})
        self.assertEqual(daybook.emoji_counts("🇺🇸"), {"🇺🇸": 1})
        self.assertEqual(daybook.emoji_counts("👍🏽"), {"👍🏽": 1})
        self.assertEqual(daybook.emoji_counts("👨‍👩‍👧"), {"👨‍👩‍👧": 1})
        self.assertEqual(daybook.emoji_counts("1️⃣"), {"1️⃣": 1})
        self.assertEqual(daybook.emoji_counts("❤️"), {"❤️": 1})
        self.book.add_comment("twitch", "ada", "Ada", "nice 🔥🔥")
        self.book.add_comment("youtube", "nia", "Nia", "🔥 😀")
        snap = self.book.snapshot()
        self.assertEqual(snap["emojis"], [
            {"emoji": "🔥", "total": 3},
            {"emoji": "😀", "total": 1},
        ])
        notices = self.book.pop_rewards()
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["key"], "chat")
        self.assertEqual(notices[0]["category"], "Most comments of the day")
        self.assertEqual(notices[0]["command"], "Soundboard")
        self.assertEqual(notices[0]["list"], "!perks")
        again = daybook.Daybook(self.tmp.name)
        again.arm(True)
        self.assertEqual(again.snapshot()["emojis"][0], {"emoji": "🔥", "total": 3})

    def test_emoji_board_keeps_the_most_used(self):
        counts = {chr(0x1F600 + i): 1 for i in range(101)}
        counts["🔥"] = 50
        kept = daybook.keep_popular_emojis(counts, 100)
        self.assertEqual(len(kept), 100)
        self.assertEqual(kept["🔥"], 50)
        self.assertNotIn(chr(0x1F600 + 100), kept)


class RewardRouteTests(unittest.TestCase):
    def test_route_and_settings(self):
        import chat_server
        self.assertEqual(chat_server.reward_route("/voice/Chipmunk"), ("voice", "Chipmunk"))
        self.assertEqual(chat_server.reward_route("/sound/air%20horn"), ("sound", "air horn"))
        self.assertIsNone(chat_server.reward_route("/stats"))
        self.assertEqual(chat_server.reward_payload("no", "horn", ""), {
            "answer": "no",
            "item": "",
            "message": "You do not have that reward.",
        })
        self.assertEqual(chat_server.reward_payload(
            "no", "horn", "@Nia currently owns this command because they are the top commenter.",
        )["message"], "@Nia currently owns this command because they are the top commenter.")
        self.assertEqual(chat_server.reward_payload("yes", "Horn", "")["item"], "horn")
        self.assertNotIn("message", chat_server.reward_payload("wait", "horn", ""))
        self.assertEqual(chat_server.reward_settings({
            "rewardItems": {"voice": ["Chipmunk", "chipmunk", "nope!"], "sound": "horn"},
            "rewardMinutes": {"voice": 15, "sound": 0, "effect": 99999},
        }), {
            "items": {"voice": ["chipmunk"], "sound": [], "effect": []},
            "minutes": {"voice": 15, "sound": 30, "effect": 1440},
        })


class VipDeskTests(unittest.TestCase):
    def _desk(self, calls, client="client", token="token"):
        def fetch(method, url, headers):
            calls.append((method, url))
            if "/users?" in url:
                return 200, json.dumps({"data": [
                    {"id": "1", "login": "qaulity"},
                    {"id": "2", "login": "ada"},
                    {"id": "3", "login": "ben"},
                ]})
            return 204, ""

        return twitch_vip.VipDesk("Qaulity", client, token, fetch=fetch, log=lambda message: None)

    def test_passing_the_leader_moves_vip_and_the_end_removes_it(self):
        calls = []
        desk = self._desk(calls)
        desk.hold("ada")
        desk.join(2)
        desk.hold("ben")
        desk.join(2)
        desk.clear("ben")
        desk.join(2)
        posts = [url for method, url in calls if method == "POST"]
        deletes = [url for method, url in calls if method == "DELETE"]
        self.assertIn("user_id=2", posts[0])
        self.assertIn("user_id=3", posts[1])
        self.assertIn("user_id=2", deletes[0])
        self.assertIn("user_id=3", deletes[1])

    def test_missing_token_does_not_call_twitch(self):
        calls = []
        desk = self._desk(calls, client="", token="")
        desk.hold("ada")
        desk.join(2)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
