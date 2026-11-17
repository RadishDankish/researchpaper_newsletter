import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config_loader import Venue
from src.sources import openreview
from src.sources.openreview import _is_accepted, _published


def venue(key="icml", label="ICML", pub_month=7):
    return Venue(
        key=key,
        label=label,
        full="Test Venue",
        kind="conference",
        tier=1,
        openreview="ICML.cc/{year}/Conference",
        pub_month=pub_month,
    )


class OpenReviewDateTests(unittest.TestCase):
    def test_pdate_wins_over_cdate(self):
        note = {
            "cdate": 1737662576105,  # 2025-01-23
            "pdate": 1746105611361,  # 2025-05-01
            "content": {},
        }
        published = _published(note, venue(), "ICML.cc/2025/Conference")
        self.assertEqual((published.year, published.month), (2025, 5))

    def test_known_publication_month_is_used_when_pdate_is_missing(self):
        note = {
            "cdate": 1737662576105,  # submission in January
            "content": {"venue": {"value": "ICML 2025 poster"}},
        }
        published = _published(note, venue(), "ICML.cc/2025/Conference")
        self.assertEqual(
            (published.year, published.month, published.day), (2025, 7, 1)
        )

    def test_journal_without_a_fixed_month_falls_back_to_cdate(self):
        note = {
            "cdate": 1737662576105,
            "content": {"venue": {"value": "TMLR"}},
        }
        tmlr = venue(key="tmlr", label="TMLR", pub_month=0)
        published = _published(note, tmlr, "TMLR")
        self.assertEqual((published.year, published.month), (2025, 1))


class OpenReviewAcceptanceTests(unittest.TestCase):
    def test_exact_venueid_is_accepted(self):
        note = {
            "content": {
                "venueid": {"value": "ICML.cc/2025/Conference"},
                "venue": {"value": "ICML 2025 poster"},
            }
        }
        self.assertTrue(_is_accepted(note, "ICML.cc/2025/Conference"))

    def test_rejected_venueid_is_rejected(self):
        note = {
            "content": {
                "venueid": {"value": "ICML.cc/2025/Conference/Rejected"},
                "venue": {"value": "Submitted to ICML"},
            }
        }
        self.assertFalse(_is_accepted(note, "ICML.cc/2025/Conference"))

    def test_legacy_venue_string_fallback(self):
        accepted = {"content": {"venue": {"value": "ICML 2025 poster"}}}
        rejected = {"content": {"venue": {"value": "Submitted to ICML"}}}
        self.assertTrue(_is_accepted(accepted, "ICML.cc/2025/Conference"))
        self.assertFalse(_is_accepted(rejected, "ICML.cc/2025/Conference"))


class OpenReviewListingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cache = os.path.join(self.tmp, "cache")
        self.cache_patch = patch.object(openreview, "CACHE_DIR", self.cache)
        self.cache_patch.start()
        self.addCleanup(self.cache_patch.stop)
        openreview._listing_unavailable = False

    def tearDown(self):
        openreview._listing_unavailable = False

    def _note(self, note_id, venueid):
        return {
            "id": note_id,
            "content": {"venueid": {"value": venueid}},
        }

    @patch.dict(os.environ, {"OPENREVIEW_TOKEN": "test-token"})
    @patch("src.sources.openreview.POLITE_DELAY_SECONDS", 0)
    @patch("src.sources.openreview.PAGE_LIMIT", 2)
    @patch("src.sources.openreview._listing_page")
    def test_listing_paginates_filters_and_caches(self, listing_page):
        accepted = self._note("a", "ICML.cc/2025/Conference")
        rejected = self._note("r", "ICML.cc/2025/Conference/Rejected")
        accepted_two = self._note("b", "ICML.cc/2025/Conference")
        listing_page.side_effect = [
            {"notes": [accepted, rejected]},
            {"notes": [accepted_two]},
        ]

        notes = openreview._list_group("ICML.cc/2025/Conference")
        self.assertEqual([note["id"] for note in notes], ["a", "b"])
        self.assertEqual(
            [call.args[1] for call in listing_page.call_args_list], [0, 2]
        )

        listing_page.reset_mock()
        cached = openreview._list_group("ICML.cc/2025/Conference")
        self.assertEqual([note["id"] for note in cached], ["a", "b"])
        listing_page.assert_not_called()


if __name__ == "__main__":
    unittest.main()
