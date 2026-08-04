import unittest
from unittest.mock import patch

import analyzer
from analyzer import _sanitize_titles, _extract_titles_from_raw
from http_client import HttpClientError


class AnalyzerHelpersTests(unittest.TestCase):
    def test_sanitize_titles_deduplicates_and_trims(self):
        raw = [
            "  The Future of AI in Smartphones  ",
            "The Future of AI in Smartphones",
            "short",
            "\"How EV Software Is Changing Car Ownership\"",
        ]

        out = _sanitize_titles(raw, top_n=5)

        self.assertEqual(len(out), 2)
        self.assertEqual(out[0], "The Future of AI in Smartphones")
        self.assertEqual(out[1], "How EV Software Is Changing Car Ownership")

    def test_sanitize_titles_respects_top_n(self):
        raw = [f"Interesting Technology Story Number {i}" for i in range(10)]
        out = _sanitize_titles(raw, top_n=3)
        self.assertEqual(len(out), 3)

    def test_extract_titles_from_raw_prefers_json(self):
        raw = (
            "Here are your results:\n"
            "[\"AI in Phones Is Finally Useful\", "
            "\"Why EV Software Updates Now Matter More Than Horsepower\"]"
        )
        out = _extract_titles_from_raw(raw, top_n=5)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0], "AI in Phones Is Finally Useful")

    def test_extract_titles_from_raw_fallbacks_to_lines(self):
        raw = (
            "1. How AI Assistants Are Reshaping Daily Search\n"
            "2. Why Social Platforms Are Rebuilding Around Video Communities\n"
            "3. short"
        )
        out = _extract_titles_from_raw(raw, top_n=5)
        self.assertEqual(len(out), 2)
        self.assertTrue(out[0].startswith("How AI Assistants"))

    def test_extract_titles_from_raw_handles_invalid_input(self):
        self.assertEqual(_extract_titles_from_raw("", top_n=3), [])
        self.assertEqual(_extract_titles_from_raw("   ", top_n=3), [])

    def test_analyze_raises_when_no_headlines(self):
        with self.assertRaises(RuntimeError) as ctx:
            analyzer.analyze([], top_n=5)
        self.assertIn("No headlines collected", str(ctx.exception))

    def test_analyze_maps_http_client_error_to_user_friendly_message(self):
        class FakeClient:
            def get_json(self, *args, **kwargs):
                return {"data": [{"id": "model-a"}]}

            def post_json(self, *args, **kwargs):
                raise HttpClientError("AI request failed using model 'model-a' (connection failed)")

        items = [{"title": "AI breakthrough in healthcare"}]
        with patch("analyzer.get_http_client", return_value=FakeClient()), patch(
            "analyzer.config.get_ai_endpoint", return_value="http://localhost:11434"
        ), patch("analyzer.config.get_model", return_value="model-a"):
            with self.assertRaises(RuntimeError) as ctx:
                analyzer.analyze(items, top_n=5)

        msg = str(ctx.exception)
        self.assertIn("Cannot complete AI analysis", msg)
        self.assertIn("Verify endpoint/model settings", msg)


if __name__ == "__main__":
    unittest.main()
