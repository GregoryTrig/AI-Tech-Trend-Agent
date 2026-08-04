import json
import tempfile
import unittest
from pathlib import Path

import config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self._orig_dir = config.CONFIG_DIR
        self._orig_file = config.CONFIG_FILE
        self._tmp = tempfile.TemporaryDirectory()
        config.CONFIG_DIR = Path(self._tmp.name)
        config.CONFIG_FILE = config.CONFIG_DIR / "config.json"

    def tearDown(self):
        config.CONFIG_DIR = self._orig_dir
        config.CONFIG_FILE = self._orig_file
        self._tmp.cleanup()

    def test_load_defaults_when_missing(self):
        cfg = config.load_config()
        self.assertEqual(cfg["ai_endpoint"], config.DEFAULT_AI_ENDPOINT)
        self.assertEqual(cfg["model"], config.DEFAULT_MODEL)

    def test_save_then_load_roundtrip(self):
        ok = config.save_config("http://localhost:8000", "my-model")
        self.assertTrue(ok)

        cfg = config.load_config()
        self.assertEqual(cfg["ai_endpoint"], "http://localhost:8000")
        self.assertEqual(cfg["model"], "my-model")

    def test_load_recovers_missing_keys(self):
        config.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(config.CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump({"ai_endpoint": "http://x"}, f)

        cfg = config.load_config()
        self.assertEqual(cfg["ai_endpoint"], "http://x")
        self.assertEqual(cfg["model"], config.DEFAULT_MODEL)

    def test_load_recovers_corrupted_json(self):
        config.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(config.CONFIG_FILE, "w", encoding="utf-8") as f:
            f.write("{bad json")

        cfg = config.load_config()
        self.assertEqual(cfg["ai_endpoint"], config.DEFAULT_AI_ENDPOINT)
        self.assertEqual(cfg["model"], config.DEFAULT_MODEL)


if __name__ == "__main__":
    unittest.main()
