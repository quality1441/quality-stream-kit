import os
import tempfile
import unittest

import chat_server


class AlbumTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = chat_server.ALBUM_DIR
        chat_server.ALBUM_DIR = self.tmp.name
        with open(os.path.join(self.tmp.name, "Feels This Good.wav"), "wb") as handle:
            handle.write(b"RIFF")
        open(os.path.join(self.tmp.name, "notes.txt"), "w", encoding="utf-8").close()

    def tearDown(self):
        chat_server.ALBUM_DIR = self.old
        self.tmp.cleanup()

    def test_album_lists_audio_only(self):
        self.assertEqual(chat_server.album_tracks(), ["Feels This Good.wav"])

    def test_album_rejects_paths_outside_the_folder(self):
        self.assertEqual(chat_server.album_track_path("../chat-config.json"), "")
        self.assertEqual(chat_server.album_track_path("notes.txt"), "")
        self.assertTrue(chat_server.album_track_path("Feels This Good.wav"))


if __name__ == "__main__":
    unittest.main()
