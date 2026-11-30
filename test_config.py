import unittest

import bundle_config


class ThemeConfigTest(unittest.TestCase):
    def test_missing_theme_matches_the_current_look(self):
        theme = bundle_config.normalize({})["theme"]
        self.assertEqual(theme["colors"], ["#e06aa8", "#e2ac2b", "#49b7ef"])
        self.assertTrue(theme["colorWheel"])
        self.assertFalse(theme["useThemeColors"])
        self.assertEqual(theme["background"], "#07080a")
        self.assertEqual(theme["backgroundOpacity"], 100)
        self.assertEqual(theme["nameColor"], "#ffffff")
        self.assertEqual(theme["markColor"], "#ffffff")
        self.assertEqual(theme["sceneNameColor"], "#ffffff")
        self.assertEqual(theme["taglineColor"], "#ffffff")
        self.assertEqual(theme["shapes"], ["circle", "square", "triangle"])
        self.assertEqual(theme["shapeShow"], "both")
        self.assertTrue(theme["shapeCycle"])
        self.assertTrue(theme["shapeSpin"])
        self.assertEqual(theme["shapeWhere"], "both")
        self.assertEqual(theme["shapeCycleSeconds"], 10)
        self.assertFalse(theme["shapeExtrude"])
        self.assertFalse(theme["shapeTilt"])
        self.assertFalse(theme["shapeBevel"])
        self.assertTrue(theme["collision"])
        self.assertTrue(theme["collisionClear"])
        self.assertTrue(theme["orbs"])
        self.assertEqual(theme["orbCount"], 9)
        self.assertFalse(theme["orbRandom"])
        self.assertTrue(theme["motes"])
        self.assertEqual(theme["moteCount"], 22)
        self.assertTrue(theme["glow"])
        self.assertEqual(theme["nowPlaying"], "letters")

    def test_scene_name_color_and_line_color_alias(self):
        theme = bundle_config.normalize({
            "theme": {"sceneNameColor": "#aabbcc"},
        })["theme"]
        self.assertEqual(theme["sceneNameColor"], "#aabbcc")
        self.assertNotIn("lineColor", theme)
        legacy = bundle_config.normalize({
            "theme": {"lineColor": "#ccddee"},
        })["theme"]
        self.assertEqual(legacy["sceneNameColor"], "#ccddee")

    def test_use_theme_colors_flag(self):
        theme = bundle_config.normalize({
            "theme": {"useThemeColors": True},
        })["theme"]
        self.assertTrue(theme["useThemeColors"])

    def test_background_opacity(self):
        theme = bundle_config.normalize({
            "theme": {"backgroundOpacity": 40},
        })["theme"]
        self.assertEqual(theme["backgroundOpacity"], 40)
        clamped = bundle_config.normalize({
            "theme": {"backgroundOpacity": 140},
        })["theme"]
        self.assertEqual(clamped["backgroundOpacity"], 100)

    def test_empty_shapes_and_flags(self):
        theme = bundle_config.normalize({
            "theme": {
                "colors": ["#abc", "nope", "#112233"],
                "shapes": [],
                "shapeShow": "individually",
                "shapeCycle": "off",
                "shapeSpin": False,
                "orbs": False,
                "orbCount": 4,
                "orbRandom": True,
                "collision": False,
                "collisionClear": "no",
                "nowPlaying": "glow",
                "moteCount": 500,
            }
        })["theme"]
        self.assertEqual(theme["colors"], ["#aabbcc", "#112233"])
        self.assertEqual(theme["shapes"], [])
        self.assertEqual(theme["shapeShow"], "individually")
        self.assertFalse(theme["shapeCycle"])
        self.assertFalse(theme["shapeSpin"])
        self.assertFalse(theme["orbs"])
        self.assertEqual(theme["orbCount"], 4)
        self.assertTrue(theme["orbRandom"])
        self.assertFalse(theme["collision"])
        self.assertFalse(theme["collisionClear"])
        self.assertEqual(theme["nowPlaying"], "pulse")
        self.assertEqual(theme["moteCount"], 80)

    def test_extra_shapes_are_kept(self):
        theme = bundle_config.normalize({
            "theme": {
                "shapes": ["star", "hexagon", "nope", "diamond", "star", "pentagon"],
            }
        })["theme"]
        self.assertEqual(theme["shapes"], ["star", "hexagon", "diamond", "pentagon"])

    def test_shape_depth_flags(self):
        theme = bundle_config.normalize({
            "theme": {
                "shapeExtrude": True,
                "shapeTilt": "on",
                "shapeBevel": "yes",
            }
        })["theme"]
        self.assertTrue(theme["shapeExtrude"])
        self.assertTrue(theme["shapeTilt"])
        self.assertTrue(theme["shapeBevel"])

    def test_perks_defaults_and_disable(self):
        perks = bundle_config.normalize({})["perks"]
        self.assertTrue(perks["enabled"])
        self.assertEqual(perks["titles"]["bits"], "VIP for the day")
        self.assertIn("!chipmunk", perks["lines"]["donations"])
        off = bundle_config.normalize({"perks": {"enabled": False, "bits": "Custom VIP"}})["perks"]
        self.assertFalse(off["enabled"])
        self.assertEqual(off["titles"]["bits"], "Custom VIP")
        blank = bundle_config.normalize({
            "perks": {"titles": {"donations": ""}, "lines": {"donations": ""}}
        })["perks"]
        self.assertEqual(blank["titles"]["donations"], "")
        self.assertEqual(blank["lines"]["donations"], "")

    def test_chat_on_screen_time(self):
        cfg = bundle_config.normalize({})
        self.assertEqual(cfg["messageLife"], 30)
        self.assertEqual(cfg["messageFade"], 0.8)
        custom = bundle_config.normalize({"messageLife": 12.5, "messageFade": 0.25})
        self.assertEqual(custom["messageLife"], 12.5)
        self.assertEqual(custom["messageFade"], 0.25)
        clamped = bundle_config.normalize({"messageLife": 9999, "messageFade": 0})
        self.assertEqual(clamped["messageLife"], 600)
        self.assertEqual(clamped["messageFade"], 0.05)

    def test_layout_chat_defaults_and_flags(self):
        defaults = bundle_config.normalize({})["layoutChat"]
        self.assertEqual(
            defaults,
            {
                "justChatting": True,
                "brb": True,
                "startingSoon": True,
                "streamEnding": True,
            },
        )
        custom = bundle_config.normalize({
            "layoutChat": {
                "brb": False,
                "startingSoon": "off",
                "justChatting": True,
            }
        })["layoutChat"]
        self.assertTrue(custom["justChatting"])
        self.assertFalse(custom["brb"])
        self.assertFalse(custom["startingSoon"])
        self.assertTrue(custom["streamEnding"])

    def test_layout_game_defaults_and_flags(self):
        defaults = bundle_config.normalize({})["layoutGame"]
        self.assertEqual(defaults, {"justChatting": True})
        custom = bundle_config.normalize({
            "layoutGame": {"justChatting": False}
        })["layoutGame"]
        self.assertFalse(custom["justChatting"])

    def test_scenes_chat_music_defaults_and_flags(self):
        cfg = bundle_config.normalize({})
        self.assertTrue(cfg["chatEnabled"])
        self.assertTrue(cfg["musicEnabled"])
        self.assertTrue(cfg["alertsEnabled"])
        self.assertTrue(cfg["momentsEnabled"])
        self.assertTrue(cfg["credits"]["enabled"])
        self.assertEqual(
            cfg["scenes"],
            {
                "justChatting": True,
                "brb": True,
                "startingSoon": True,
                "streamEnding": True,
                "alertsScene": True,
            },
        )
        self.assertEqual(
            cfg["layoutMusic"],
            {
                "justChatting": True,
                "brb": True,
                "startingSoon": True,
                "streamEnding": True,
            },
        )
        custom = bundle_config.normalize({
            "chatEnabled": False,
            "musicEnabled": "off",
            "alertsEnabled": False,
            "momentsEnabled": "0",
            "credits": {"enabled": False},
            "scenes": {"brb": False, "alertsScene": False},
            "layoutMusic": {"justChatting": False},
        })
        self.assertFalse(custom["chatEnabled"])
        self.assertFalse(custom["musicEnabled"])
        self.assertFalse(custom["alertsEnabled"])
        self.assertFalse(custom["momentsEnabled"])
        self.assertFalse(custom["credits"]["enabled"])
        self.assertFalse(custom["scenes"]["brb"])
        self.assertFalse(custom["scenes"]["alertsScene"])
        self.assertTrue(custom["scenes"]["justChatting"])
        self.assertFalse(custom["layoutMusic"]["justChatting"])
        self.assertTrue(custom["layoutMusic"]["brb"])

    def test_streamer_bot_defaults(self):
        bot = bundle_config.normalize({})["streamerBot"]
        self.assertFalse(bot["confirmed"])
        self.assertEqual(bot["alertScene"], "Alerts Scene")
        self.assertEqual(bot["alertSource"], "Alerts")
        custom = bundle_config.normalize({
            "streamerBot": {
                "confirmed": True,
                "alertScene": "[NS] Alerts",
                "alertSource": "Alerts-BrowserSource",
            }
        })["streamerBot"]
        self.assertTrue(custom["confirmed"])
        self.assertEqual(custom["alertScene"], "[NS] Alerts")
        self.assertEqual(custom["alertSource"], "Alerts-BrowserSource")

    def test_alerts_layout_titles_and_fireworks(self):
        alerts = bundle_config.normalize({})["alerts"]
        self.assertEqual(alerts["x"], 1010)
        self.assertEqual(alerts["holdMs"], 3600)
        self.assertEqual(alerts["enter"], "pop")
        self.assertEqual(alerts["exit"], "fade")
        self.assertEqual(alerts["enterMs"], 420)
        self.assertTrue(alerts["fireworks"])
        self.assertEqual(alerts["fireworksOn"], ["raid", "resub", "gift"])
        self.assertEqual(alerts["titles"]["follow"], "NEW FOLLOWER")
        custom = bundle_config.normalize({
            "alerts": {
                "x": 100,
                "y": 50,
                "width": 600,
                "height": 140,
                "holdMs": 5000,
                "enter": "bounce",
                "exit": "slideLeft",
                "enterMs": 600,
                "exitMs": 450,
                "fireworks": False,
                "fireworksOn": ["cheer", "raid", "raid"],
                "titles": {"follow": "HELLO", "cheer": "CHEERS"},
            }
        })["alerts"]
        self.assertEqual(custom["x"], 100)
        self.assertEqual(custom["width"], 600)
        self.assertEqual(custom["enter"], "bounce")
        self.assertEqual(custom["exit"], "slideLeft")
        self.assertEqual(custom["enterMs"], 600)
        self.assertFalse(custom["fireworks"])
        self.assertEqual(custom["fireworksOn"], ["cheer", "raid"])
        self.assertEqual(custom["titles"]["follow"], "HELLO")
        self.assertEqual(custom["titles"]["cheer"], "CHEERS")
        self.assertEqual(custom["titles"]["raid"], "RAID")
        alias = bundle_config.normalize({"alerts": {"enter": "scale", "exit": "slide"}})["alerts"]
        self.assertEqual(alias["enter"], "pop")
        self.assertEqual(alias["exit"], "slideUp")

    def test_reward_alerts_layout_and_fireworks(self):
        reward = bundle_config.normalize({})["rewardAlerts"]
        self.assertEqual(reward["width"], 680)
        self.assertEqual(reward["height"], 220)
        self.assertEqual(reward["holdMs"], 4000)
        self.assertEqual(reward["enter"], "drop")
        self.assertEqual(reward["exit"], "fall")
        self.assertEqual(reward["enterMs"], 1100)
        self.assertEqual(reward["exitMs"], 900)
        self.assertTrue(reward["fireworks"])
        self.assertEqual(reward["fireworksOn"], ["bits", "donations", "gifts", "chat"])
        self.assertEqual(reward["titles"]["bits"], "Most Bits Today")
        custom = bundle_config.normalize({
            "rewardAlerts": {
                "x": 100,
                "y": 200,
                "width": 500,
                "height": 260,
                "enter": "slideDown",
                "exit": "fade",
                "enterMs": 800,
                "exitMs": 700,
                "holdMs": 2500,
                "fireworks": False,
                "fireworksOn": ["bits", "gifts"],
                "awardPrefix": "Got ",
                "awardPerkSuffix": "!",
                "titles": {"bits": "Cheer King"},
            }
        })["rewardAlerts"]
        self.assertEqual(custom["x"], 100)
        self.assertEqual(custom["width"], 500)
        self.assertEqual(custom["height"], 260)
        self.assertEqual(custom["enter"], "slideDown")
        self.assertEqual(custom["exit"], "fade")
        self.assertEqual(custom["enterMs"], 800)
        self.assertEqual(custom["dropMs"], 800)
        self.assertFalse(custom["fireworks"])
        self.assertEqual(custom["fireworksOn"], ["bits", "gifts"])
        self.assertEqual(custom["awardPrefix"], "Got ")
        self.assertEqual(custom["titles"]["bits"], "Cheer King")
        self.assertEqual(custom["titles"]["chat"], "Most Comments Today")
        legacy = bundle_config.normalize({
            "rewardAlerts": {"dropMs": 650, "fallMs": 500}
        })["rewardAlerts"]
        self.assertEqual(legacy["enterMs"], 650)
        self.assertEqual(legacy["exitMs"], 500)

    def test_credits_cards_and_signoff(self):
        credits = bundle_config.normalize({})["credits"]
        self.assertTrue(credits["cards"]["bits"]["enabled"])
        self.assertEqual(credits["cards"]["bits"]["title"], "Most Bits Today")
        self.assertEqual(credits["thanks"], "THANK YOU FOR WATCHING!")
        custom = bundle_config.normalize({
            "credits": {
                "cards": {
                    "bits": {"enabled": False, "title": "Top Cheerers"},
                    "moments": False,
                    "emoji": "Emoji party",
                },
                "thanks": "THANKS FOR HANGING OUT",
                "soon": "Back soon",
                "empty": "Quiet day.",
            }
        })["credits"]
        self.assertFalse(custom["cards"]["bits"]["enabled"])
        self.assertEqual(custom["cards"]["bits"]["title"], "Top Cheerers")
        self.assertFalse(custom["cards"]["moments"]["enabled"])
        self.assertEqual(custom["cards"]["emoji"]["title"], "Emoji party")
        self.assertEqual(custom["thanks"], "THANKS FOR HANGING OUT")
        self.assertEqual(custom["soon"], "Back soon")
        self.assertEqual(custom["empty"], "Quiet day.")


if __name__ == "__main__":
    unittest.main()
