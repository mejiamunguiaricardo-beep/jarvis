import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from jarvis.envfile import ALLOWED_KEYS, load_local_env


class EnvFileTest(unittest.TestCase):
    def test_loads_only_allowed_keys_and_cleans_quotes(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, ".env").write_text(
                "JARVIS_NUM_CTX=4096\n"
                "EVIL_KEY=nope\n"
                "# comentario\n"
                "MALFORMED\n"
                "FISH_API_KEY=\"abc\"\n",
                encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=False):
                for key in ("JARVIS_NUM_CTX", "EVIL_KEY", "FISH_API_KEY"):
                    os.environ.pop(key, None)
                load_local_env(Path(tmp))
                self.assertEqual(os.environ.get("JARVIS_NUM_CTX"), "4096")
                self.assertEqual(os.environ.get("FISH_API_KEY"), "abc")
                self.assertNotIn("EVIL_KEY", os.environ)

    def test_does_not_override_existing_variables(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, ".env").write_text("JARVIS_NUM_CTX=111\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"JARVIS_NUM_CTX": "222"}):
                load_local_env(Path(tmp))
                self.assertEqual(os.environ["JARVIS_NUM_CTX"], "222")

    def test_missing_file_is_noop(self):
        load_local_env(Path("/no/existe/jarvis-xyz"))

    def test_search_keys_are_allowed(self):
        self.assertTrue({"JARVIS_SEARCH", "TAVILY_API_KEY", "BRAVE_API_KEY"} <= ALLOWED_KEYS)

    def test_kokoro_keys_are_allowed(self):
        self.assertTrue({"KOKORO_URL", "KOKORO_VOICE"} <= ALLOWED_KEYS)

    def test_creator_key_is_allowed(self):
        self.assertIn("JARVIS_CREATOR", ALLOWED_KEYS)

    def test_whisper_preload_key_is_allowed(self):
        self.assertIn("JARVIS_WHISPER_PRELOAD", ALLOWED_KEYS)

    def test_filtered_load_only_sets_requested_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, ".env").write_text(
                "JARVIS_CREATOR=Ada Lovelace\nJARVIS_NUM_CTX=1234\n",
                encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=False):
                for key in ("JARVIS_CREATOR", "JARVIS_NUM_CTX"):
                    os.environ.pop(key, None)
                load_local_env(Path(tmp), keys={"JARVIS_CREATOR"})
                self.assertEqual(os.environ.get("JARVIS_CREATOR"), "Ada Lovelace")
                self.assertNotIn("JARVIS_NUM_CTX", os.environ)


if __name__ == "__main__":
    unittest.main()
