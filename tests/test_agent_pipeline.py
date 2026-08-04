import threading
import unittest
from unittest.mock import patch

import agent


class AgentPipelineTests(unittest.TestCase):
    def test_run_returns_titles_and_warnings(self):
        done = threading.Event()
        captured: dict[str, object] = {}

        def result_cb(titles, raw_count, warnings, source_metrics):
            captured["titles"] = titles
            captured["raw_count"] = raw_count
            captured["warnings"] = warnings
            captured["source_metrics"] = source_metrics
            done.set()

        def error_cb(err):
            captured["error"] = err
            done.set()

        def fake_hn_fetch(days, diagnostics=None):
            if diagnostics is not None:
                diagnostics.append("HN partial failure")
            return [{"title": "AI Phone Features", "score": 10, "num_comments": 2}]

        def fake_gh_fetch(days, diagnostics=None):
            return []

        def fake_rss_fetch(days, progress_callback=None, diagnostics=None):
            if diagnostics is not None:
                diagnostics.append("RSS failures: 2/30 sources")
            return [{"title": "EV Software Updates", "score": 4, "num_comments": 1}]

        with patch("agent.hackernews.fetch", side_effect=fake_hn_fetch), patch(
            "agent.github_trending.fetch", side_effect=fake_gh_fetch
        ), patch("agent.rss_feeds.fetch", side_effect=fake_rss_fetch), patch(
            "agent.analyze", return_value=["Top Tech Story"]
        ):
            t = agent.run(
                days=10,
                top_n=20,
                result_callback=result_cb,
                error_callback=error_cb,
            )
            t.join(timeout=2)

        self.assertFalse(t.is_alive())
        self.assertTrue(done.is_set())
        self.assertNotIn("error", captured)

        self.assertEqual(captured["titles"], ["Top Tech Story"])
        self.assertEqual(captured["raw_count"], 2)

        warnings = captured["warnings"]
        self.assertIsInstance(warnings, list)
        self.assertTrue(any("HN partial failure" in w for w in warnings))
        self.assertTrue(any("GitHub Trending returned no items" in w for w in warnings))
        self.assertTrue(any("RSS failures" in w for w in warnings))

        metrics = captured["source_metrics"]
        self.assertEqual(metrics["hacker_news"], 1)
        self.assertEqual(metrics["github_trending"], 0)
        self.assertEqual(metrics["rss"], 1)

    def test_run_routes_exception_to_error_callback(self):
        done = threading.Event()
        captured: dict[str, object] = {}

        def result_cb(titles, raw_count, warnings, source_metrics):
            captured["result"] = (titles, raw_count, warnings, source_metrics)
            done.set()

        def error_cb(err):
            captured["error"] = err
            done.set()

        with patch("agent.hackernews.fetch", side_effect=RuntimeError("boom")):
            t = agent.run(result_callback=result_cb, error_callback=error_cb)
            t.join(timeout=2)

        self.assertFalse(t.is_alive())
        self.assertTrue(done.is_set())
        self.assertIn("error", captured)
        self.assertIn("boom", str(captured["error"]))


if __name__ == "__main__":
    unittest.main()
