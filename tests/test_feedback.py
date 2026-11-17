import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import feedback
from src.sources.base import Paper


def vote(value, domain="A", venue="icml", genre="dataset"):
    return {
        "vote": value,
        "paper_id": f"paper-{value}-{domain}-{genre}",
        "title": "Test paper",
        "domain": domain,
        "venue_key": venue,
        "genre": genre,
    }


class WeightTests(unittest.TestCase):
    def test_upvotes_raise_all_three_weights(self):
        weights = feedback.compute_adjustments(
            [vote("up"), vote("up"), vote("up")]
        )
        self.assertGreater(weights["domains"]["A"]["multiplier"], 1.0)
        self.assertGreater(weights["venues"]["icml"]["bonus"], 0.0)
        self.assertGreater(weights["genres"]["dataset"]["bonus"], 0.0)

    def test_downvotes_lower_all_three_weights(self):
        weights = feedback.compute_adjustments(
            [vote("down", "B", "neurips", "theory")]
        )
        self.assertLess(weights["domains"]["B"]["multiplier"], 1.0)
        self.assertLess(weights["venues"]["neurips"]["bonus"], 0.0)
        self.assertLess(weights["genres"]["theory"]["bonus"], 0.0)

    def test_one_vote_is_damped(self):
        weights = feedback.compute_adjustments([vote("up")])
        self.assertLess(weights["domains"]["A"]["multiplier"], 1.2)
        self.assertLess(weights["venues"]["icml"]["bonus"], 0.2)


class RecordVoteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.feedback_path = os.path.join(self.tmp, "feedback.json")
        self.weights_path = os.path.join(self.tmp, "weights.json")
        self.path_patch = patch.object(feedback, "FEEDBACK_PATH", self.feedback_path)
        self.weights_patch = patch.object(
            feedback, "FEEDBACK_WEIGHTS_PATH", self.weights_path
        )
        self.path_patch.start()
        self.weights_patch.start()
        self.addCleanup(self.path_patch.stop)
        self.addCleanup(self.weights_patch.stop)
        self.addCleanup(feedback.reset_cache)
        feedback.reset_cache()

    def test_vote_is_saved_and_weights_are_built(self):
        entry, created = feedback.record_vote(vote("up"))
        self.assertTrue(created)
        self.assertEqual(entry["vote"], "up")
        with open(self.feedback_path, "r", encoding="utf-8") as f:
            stored = json.load(f)["votes"]
        self.assertEqual(len(stored), 1)
        with open(self.weights_path, "r", encoding="utf-8") as f:
            weights = json.load(f)
        self.assertIn("A", weights["domains"])

    def test_same_vote_same_day_is_not_double_counted(self):
        payload = vote("up")
        feedback.record_vote(payload)
        entry, created = feedback.record_vote(payload)
        self.assertFalse(created)
        self.assertEqual(entry["vote"], "up")
        with open(self.feedback_path, "r", encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["votes"]), 1)

    def test_ingest_issue_parses_hidden_payload(self):
        body = (
            "Feedback for **Test paper**\n\n"
            '<!-- feedback:{"vote":"up","paper_id":"issue-1",'
            '"domain":"A","venue_key":"icml","genre":"dataset"} -->'
        )
        entry, created = feedback.ingest_issue("[feedback] test", body, 7)
        self.assertTrue(created)
        self.assertEqual(entry["paper_id"], "issue-1")
        self.assertEqual(entry["issue"], "7")

    def test_opposite_vote_is_recorded(self):
        payload = vote("up")
        feedback.record_vote(payload)
        _, created = feedback.record_vote({**payload, "vote": "down"})
        self.assertTrue(created)
        with open(self.feedback_path, "r", encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["votes"]), 2)


class RuntimeWeightTests(unittest.TestCase):
    def test_multipliers_and_bonuses_are_read_from_weights_file(self):
        tmp = tempfile.mkdtemp()
        weights_path = os.path.join(tmp, "weights.json")
        with open(weights_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "domains": {"A": {"multiplier": 1.25}},
                    "venues": {"icml": {"bonus": 0.2}},
                    "genres": {"dataset": {"bonus": -0.1}},
                },
                f,
            )
        with patch.object(feedback, "FEEDBACK_WEIGHTS_PATH", weights_path), patch.object(
            feedback, "FEEDBACK_PATH", os.path.join(tmp, "missing.json")
        ):
            feedback.reset_cache()
            self.assertEqual(feedback.domain_multiplier("A"), 1.25)
            self.assertEqual(feedback.venue_bonus("icml"), 0.2)
            self.assertEqual(feedback.genre_bonus("dataset"), -0.1)
            self.assertEqual(feedback.domain_multiplier("missing"), 1.0)
        feedback.reset_cache()


class FeedbackUrlTests(unittest.TestCase):
    def _paper(self):
        return Paper(
            id="note-1",
            title="A Great Paper",
            abstract="x" * 100,
            doi="10.1234/ABC",
            venue_key="icml",
            venue_label="ICML",
            venue_tier=1,
            genre="dataset",
        )

    @patch.dict(
        os.environ,
        {"FEEDBACK_URL": "https://feedback.example/feedback", "FEEDBACK_TOKEN": "s3cret"},
        clear=False,
    )
    def test_endpoint_url_contains_vote_and_payload(self):
        url = feedback.feedback_url(self._paper(), "up", "LLM Evaluation")
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "feedback.example")
        self.assertEqual(params["vote"], ["up"])
        self.assertEqual(params["dedupe_key"], ["doi:10.1234/abc"])
        self.assertEqual(params["token"], ["s3cret"])
        self.assertEqual(params["domain"], ["LLM Evaluation"])

    @patch.dict(
        os.environ,
        {
            "FEEDBACK_URL": "",
            "FEEDBACK_GITHUB_REPO": "owner/repo",
            "GITHUB_REPOSITORY": "",
        },
        clear=False,
    )
    def test_github_issue_fallback(self):
        url = feedback.feedback_url(self._paper(), "down", "LLM Evaluation")
        self.assertTrue(url.startswith("https://github.com/owner/repo/issues/new?"))
        self.assertIn("feedback", url)


if __name__ == "__main__":
    unittest.main()
