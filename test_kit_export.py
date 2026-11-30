import json
import os
import tempfile
import unittest
from unittest import mock

import kit_export


def _write(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


class KitExportTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.parent = os.path.join(self.root, "out")
        os.makedirs(self.parent, exist_ok=True)
        _write(os.path.join(self.root, "qaulity_obs.py"), "# script\n")
        _write(os.path.join(self.root, "layouts", "brb.html"), "<html></html>\n")
        _write(
            os.path.join(self.root, "config.example.json"),
            json.dumps(
                {
                    "channelName": "QAULITY",
                    "youtubeApiKey": "secret-key",
                    "theme": {"colors": ["#e06aa8"]},
                }
            )
            + "\n",
        )
        _write(
            os.path.join(self.root, "config.json"),
            json.dumps(
                {
                    "channelName": "QAULITY",
                    "youtubeApiKey": "live-secret",
                    "ports": {"chat": 8765, "alerts": 8766, "music": 8767},
                    "streamerBot": {"alertScene": "Alerts Scene", "alertSource": "Alerts"},
                    "theme": {"colors": ["#e06aa8", "#e2ac2b", "#49b7ef"]},
                }
            )
            + "\n",
        )
        _write(os.path.join(self.root, "deploy.local.example.json"), "{}\n")
        _write(
            os.path.join(self.root, "deploy.local.json"),
            json.dumps({"destination": "C:\\\\OBS\\\\kit", "obsWebsocket": {"password": "pw"}})
            + "\n",
        )
        _write(
            os.path.join(self.root, "chat", "chat-config.json"),
            json.dumps({"twitchAccessToken": "token"}) + "\n",
        )
        _write(os.path.join(self.root, "chat", "stats", "2026-01-01.json"), "{}\n")
        _write(os.path.join(self.root, "chat", "demo.gif"), "gif")
        _write(os.path.join(self.root, "__pycache__", "x.pyc"), "nope")

    def tearDown(self):
        self._tmp.cleanup()

    def test_redact_config_clears_api_key(self):
        redacted = kit_export.redact_config({"youtubeApiKey": "abc", "channelName": "QAULITY"})
        self.assertEqual(redacted["youtubeApiKey"], "")
        self.assertEqual(redacted["channelName"], "QAULITY")

    def test_export_kit_skips_secrets_stats_and_writes_sb(self):
        result = kit_export.export_kit(root=self.root, parent=self.parent, mode="kit")
        out = result["path"]
        self.assertTrue(os.path.isdir(out))
        self.assertTrue(os.path.isfile(os.path.join(out, "INSTALL.txt")))
        self.assertTrue(os.path.isfile(os.path.join(out, kit_export.SB_FILENAME)))
        self.assertTrue(os.path.isfile(os.path.join(out, "config.json")))
        self.assertTrue(os.path.isfile(os.path.join(out, "config.js")))
        self.assertTrue(os.path.isfile(os.path.join(out, "layouts", "brb.html")))
        self.assertFalse(os.path.isfile(os.path.join(out, "deploy.local.json")))
        self.assertFalse(os.path.isfile(os.path.join(out, "chat", "chat-config.json")))
        self.assertFalse(os.path.isfile(os.path.join(out, "chat", "stats", "2026-01-01.json")))
        self.assertFalse(os.path.isfile(os.path.join(out, "chat", "demo.gif")))
        with open(os.path.join(out, "INSTALL.txt"), encoding="utf-8") as handle:
            install = handle.read()
        self.assertIn("OBS area vs config tool", install)
        self.assertIn("layouts/", install)
        self.assertIn("config-ui/", install)
        with open(os.path.join(out, "config.json"), encoding="utf-8") as handle:
            cfg = json.load(handle)
        self.assertEqual(cfg.get("youtubeApiKey"), "")
        with open(os.path.join(out, kit_export.SB_FILENAME), encoding="utf-8") as handle:
            text = handle.read().strip()
        self.assertTrue(text.startswith("U0JBR") or text.startswith("SBAE") or len(text) > 20)

    def test_backup_includes_local_state(self):
        with mock.patch("kit_export.obs_setup.obs_is_running", return_value=True):
            result = kit_export.export_kit(root=self.root, parent=self.parent, mode="backup")
        out = result["path"]
        self.assertTrue(os.path.isfile(os.path.join(out, "RESTORE.txt")))
        self.assertTrue(os.path.isfile(os.path.join(out, "deploy.local.json")))
        self.assertTrue(os.path.isfile(os.path.join(out, "chat", "chat-config.json")))
        self.assertTrue(os.path.isfile(os.path.join(out, "chat", "stats", "2026-01-01.json")))
        with open(os.path.join(out, "config.json"), encoding="utf-8") as handle:
            cfg = json.load(handle)
        self.assertEqual(cfg.get("youtubeApiKey"), "live-secret")
        self.assertTrue(any("OBS was running" in w for w in result["warnings"]))

    def test_backup_copies_scene_collection_when_obs_closed(self):
        collection = os.path.join(self.root, "Untitled.json")
        _write(collection, '{"name":"Untitled"}\n')
        with mock.patch("kit_export.obs_setup.obs_is_running", return_value=False), mock.patch(
            "kit_export.obs_setup.scene_collection_path", return_value=collection
        ):
            result = kit_export.export_kit(root=self.root, parent=self.parent, mode="backup")
        out = result["path"]
        self.assertTrue(os.path.isfile(os.path.join(out, "obs", "Untitled.json")))
        self.assertTrue(os.path.isfile(os.path.join(out, "obs", "scene-collection-meta.json")))
        self.assertFalse(any("OBS was running" in w for w in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
