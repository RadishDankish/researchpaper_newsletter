import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import main
from src.emailer import render_digest_html
from src.selection import select_digest
from src.sources.base import Paper


def make_paper(index):
    return Paper(
        id=f"paper-{index}",
        title=f"Paper number {index}",
        abstract="x" * 100,
        url=f"https://example.org/{index}",
        venue_key="icml",
        venue_label="ICML",
        venue_tier=1,
        genre="dataset",
    )


class DigestSelectionTests(unittest.TestCase):
    def test_three_picks_and_five_runners_up(self):
        ranked = [(make_paper(i), 10 - i / 10, "Test") for i in range(12)]
        picks, runners = select_digest(ranked, set(), picks=3, runners=5)
        self.assertEqual(len(picks), 3)
        self.assertEqual(len(runners), 5)
        self.assertEqual(picks[0][0].id, "paper-0")
        self.assertEqual(runners[0][0].id, "paper-3")
        self.assertFalse(
            {paper.id for paper, _, _ in picks}
            & {paper.id for paper, _, _ in runners}
        )

    def test_already_sent_papers_are_skipped(self):
        ranked = [(make_paper(i), 10 - i / 10, "Test") for i in range(8)]
        already_sent = {"paper-0", "paper-1"}
        picks, runners = select_digest(ranked, already_sent, picks=3, runners=5)
        self.assertEqual([paper.id for paper, _, _ in picks], ["paper-2", "paper-3", "paper-4"])
        self.assertEqual(
            [paper.id for paper, _, _ in runners],
            ["paper-5", "paper-6", "paper-7"],
        )


class DigestRenderTests(unittest.TestCase):
    @patch.dict(os.environ, {"FEEDBACK_URL": "https://feedback.example/feedback"}, clear=False)
    def test_digest_has_picks_runners_and_feedback_links(self):
        picks = [
            (make_paper(i), "## In Plain Terms\nA concise explanation.") for i in range(3)
        ]
        runners = [(make_paper(i), 7.5 - i / 10, "Test") for i in range(3, 6)]
        html = render_digest_html(picks, "Test Domain", runners)

        self.assertIn("Paper 1 of 3", html)
        self.assertIn("Paper number 2", html)
        self.assertIn("Also worth a look", html)
        self.assertIn("Paper number 3", html)
        self.assertIn("👍 Useful", html)
        self.assertIn("https://feedback.example/feedback", html)


class FailureAlertTests(unittest.TestCase):
    @patch("src.main.send_email")
    @patch("src.main.env")
    def test_failure_alert_is_sent(self, env, send_email):
        env.side_effect = lambda key, default=None: (
            "me@example.com" if key == "ALERT_EMAIL" else default
        )
        main._send_failure_alert("Nothing was sent", "traceback details")
        send_email.assert_called_once()
        args = send_email.call_args[0]
        self.assertEqual(args[0], "me@example.com")
        self.assertIn("failed", args[1].lower())

    @patch("src.main.load_users", return_value=[])
    def test_no_users_is_a_failed_run(self, _load_users):
        code, summary, details = main.run()
        self.assertEqual(code, 1)
        self.assertIn("No users", summary)


if __name__ == "__main__":
    unittest.main()
