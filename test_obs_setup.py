import os
import tempfile
import unittest

import obs_setup


class MergeScriptsToolTest(unittest.TestCase):
    def test_adds_script_when_empty(self):
        merged, changed = obs_setup.merge_scripts_tool([], r"C:\OBS\qaulity-obs\qaulity_obs.py")
        self.assertTrue(changed)
        self.assertEqual(len(merged), 1)
        self.assertTrue(merged[0]["path"].endswith("qaulity_obs.py"))

    def test_removes_old_pack_scripts_and_keeps_others(self):
        scripts = [
            {"path": r"E:/old/chat_obs.py", "settings": {}},
            {"path": r"E:/old/alerts_obs.py", "settings": {}},
            {
                "path": r"E:/old/music_obs.py",
                "settings": {"next_hotkey": [{"key": "OBS_KEY_RIGHT"}], "prev_hotkey": []},
            },
            {"path": r"C:/dev/stream/qaulity/qaulity-obs-scripts/obs-mic-guard.py", "settings": {}},
        ]
        merged, changed = obs_setup.merge_scripts_tool(
            scripts, r"C:\OBS\qaulity-obs\qaulity_obs.py"
        )
        self.assertTrue(changed)
        names = [os.path.basename(item["path"]).lower() for item in merged]
        self.assertEqual(names.count("qaulity_obs.py"), 1)
        self.assertIn("obs-mic-guard.py", names)
        self.assertNotIn("chat_obs.py", names)
        self.assertNotIn("alerts_obs.py", names)
        self.assertNotIn("music_obs.py", names)
        qaulity = next(item for item in merged if item["path"].endswith("qaulity_obs.py"))
        self.assertIn("next_hotkey", qaulity["settings"])

    def test_idempotent_when_already_registered(self):
        path = r"C:\OBS\qaulity-obs\qaulity_obs.py"
        scripts = [{"path": path.replace("\\", "/"), "settings": {}}]
        merged, changed = obs_setup.merge_scripts_tool(scripts, path)
        self.assertFalse(changed)
        self.assertEqual(len(merged), 1)

    def test_updates_path_for_same_filename(self):
        scripts = [{"path": r"E:/old/qaulity_obs.py", "settings": {"keep": True}}]
        merged, changed = obs_setup.merge_scripts_tool(
            scripts, r"C:\OBS\qaulity-obs\qaulity_obs.py"
        )
        self.assertTrue(changed)
        self.assertEqual(len(merged), 1)
        self.assertIn("qaulity-obs/qaulity_obs.py", merged[0]["path"].replace("\\", "/"))
        self.assertEqual(merged[0]["settings"].get("keep"), True)


class RegisterScriptGateTest(unittest.TestCase):
    def test_register_refuses_when_obs_running(self):
        original = obs_setup.obs_is_running
        obs_setup.obs_is_running = lambda: True
        try:
            with self.assertRaises(obs_setup.ObsSetupError) as ctx:
                obs_setup.register_script(tempfile.gettempdir(), {"destination": tempfile.gettempdir()})
            self.assertIn("Close OBS", str(ctx.exception))
        finally:
            obs_setup.obs_is_running = original


class WebsocketSettingsTest(unittest.TestCase):
    def test_defaults_and_merge(self):
        ws = obs_setup.websocket_settings({})
        self.assertEqual(ws["host"], "127.0.0.1")
        self.assertEqual(ws["port"], 4455)
        merged = obs_setup.merge_deploy_websocket(
            {"destination": "C:\\OBS\\qaulity-obs"},
            {"host": "127.0.0.1", "port": 4456, "password": "secret"},
        )
        self.assertEqual(merged["obsWebsocket"]["port"], 4456)
        self.assertEqual(merged["obsWebsocket"]["password"], "secret")


class DeployPackTest(unittest.TestCase):
    def test_deploy_pack_copies_script_and_seeds_config(self):
        root = os.path.abspath(os.path.dirname(__file__))
        with tempfile.TemporaryDirectory() as tmp:
            destination = os.path.join(tmp, "dest")
            result = obs_setup.deploy_pack(root, {"destination": destination})
            self.assertTrue(result["ok"])
            self.assertTrue(result["configCreated"])
            self.assertGreater(result["copied"], 0)
            self.assertTrue(os.path.isfile(os.path.join(destination, "qaulity_obs.py")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "bundle_config.py")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "scenes.py")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "layouts", "brb.html")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "chat", "chat_obs.py")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "fonts", "Anton-Regular.ttf")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "config.json")))
            self.assertTrue(os.path.isfile(os.path.join(destination, "config.js")))
            self.assertFalse(os.path.isfile(os.path.join(destination, "deploy.local.json")))
            self.assertFalse(os.path.isdir(os.path.join(destination, "config-ui")))
            self.assertFalse(os.path.isfile(os.path.join(destination, "config_gui.py")))
            self.assertFalse(os.path.isfile(os.path.join(destination, "test_obs_setup.py")))
            self.assertFalse(os.path.isfile(os.path.join(destination, "chat", "test_daybook.py")))
            self.assertFalse(os.path.isfile(os.path.join(destination, "alerts", "README.md")))

    def test_resolve_destination_requires_folder(self):
        with self.assertRaises(obs_setup.ObsSetupError):
            obs_setup.resolve_destination(tempfile.gettempdir(), {"destination": ""})

    def test_deploy_destination_rejects_missing_folder(self):
        missing = os.path.join(tempfile.gettempdir(), "qaulity-missing-dest-" + str(os.getpid()))
        with self.assertRaises(obs_setup.ObsSetupError) as ctx:
            obs_setup.deploy_destination(
                tempfile.gettempdir(), {"destination": missing}
            )
        self.assertIn("does not exist", str(ctx.exception))

    def test_ensure_deployed_copies_when_missing(self):
        root = os.path.abspath(os.path.dirname(__file__))
        with tempfile.TemporaryDirectory() as tmp:
            destination = os.path.join(tmp, "dest")
            first = obs_setup.ensure_deployed(root, {"destination": destination})
            self.assertTrue(first["deployed"])
            self.assertTrue(os.path.isfile(os.path.join(destination, "qaulity_obs.py")))
            second = obs_setup.ensure_deployed(root, {"destination": destination})
            self.assertFalse(second["deployed"])


if __name__ == "__main__":
    unittest.main()
