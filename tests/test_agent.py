import unittest

from agent import _deduplicate_by_topic


class AgentDedupTests(unittest.TestCase):
    def test_deduplicates_similar_headlines(self):
        items = [
            {"title": "Apple unveils new AI features for iPhone", "score": 100, "num_comments": 20},
            {"title": "New iPhone AI features announced by Apple", "score": 80, "num_comments": 10},
            {"title": "SpaceX launches new rocket", "score": 50, "num_comments": 5},
        ]

        result = _deduplicate_by_topic(items, threshold=0.3)
        titles = [r["title"] for r in result]

        self.assertEqual(len(result), 2)
        self.assertIn("SpaceX launches new rocket", titles)

    def test_coverage_boost_is_applied(self):
        items = [
            {"title": "Meta launches AI glasses", "score": 10, "num_comments": 0},
            {"title": "Meta unveils AI smart glasses", "score": 9, "num_comments": 0},
        ]

        result = _deduplicate_by_topic(items, threshold=0.2)
        self.assertEqual(len(result), 1)
        self.assertGreaterEqual(result[0]["coverage"], 2)
        self.assertGreaterEqual(result[0]["score"], 19)


if __name__ == "__main__":
    unittest.main()
