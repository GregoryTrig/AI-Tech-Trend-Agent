import logging
import tempfile
import unittest
from pathlib import Path

from app_logging import configure_logging


class AppLoggingTests(unittest.TestCase):
    def test_configure_logging_creates_log_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_file = configure_logging(log_dir=Path(tmp))
            self.assertEqual(log_file.name, "app.log")

            logger = logging.getLogger("test.logging")
            logger.info("hello test log")

            self.assertTrue(log_file.exists())
            content = log_file.read_text(encoding="utf-8")
            self.assertIn("hello test log", content)

            root = logging.getLogger()
            for handler in list(root.handlers):
                root.removeHandler(handler)
                handler.close()


if __name__ == "__main__":
    unittest.main()
