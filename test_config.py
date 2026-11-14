import unittest

import bundle_config


class ThemeConfigTest(unittest.TestCase):
    def test_missing_theme_matches_the_current_look(self):
        theme = bundle_config.normalize({})["theme"]
        self.assertEqual(theme["colors"], ["#e06aa8", "#e2ac2b", "#49b7ef"])
        self.assertTrue(theme["colorWheel"])
        self.assertEqual(theme["background"], "#07080a")
        self.assertEqual(theme["shapes"], ["circle", "square", "triangle"])
        self.assertEqual(theme["shapeShow"], "both")
        self.assertTrue(theme["shapeCycle"])
        self.assertTrue(theme["shapeSpin"])
        self.assertEqual(theme["shapeWhere"], "both")
        self.assertEqual(theme["shapeCycleSeconds"], 10)
        self.assertTrue(theme["collision"])
        self.assertTrue(theme["collisionClear"])
        self.assertTrue(theme["orbs"])
        self.assertEqual(theme["orbCount"], 9)
        self.assertFalse(theme["orbRandom"])
        self.assertTrue(theme["motes"])
        self.assertEqual(theme["moteCount"], 22)
        self.assertTrue(theme["glow"])
        self.assertEqual(theme["nowPlaying"], "letters")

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
        self.assertEqual(theme["nowPlaying"], "glow")
        self.assertEqual(theme["moteCount"], 80)


if __name__ == "__main__":
    unittest.main()
