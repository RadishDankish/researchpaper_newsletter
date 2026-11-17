import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.sources.base import Paper
from src.sources import scholar
from src.sources.scholar import _title_matches


class TitleMatchTests(unittest.TestCase):
    def test_exact_title_matches(self):
        self.assertTrue(
            _title_matches(
                "VoiceBench: Benchmarking LLM-Based Voice Assistants",
                "VoiceBench: Benchmarking LLM-Based Voice Assistants",
            )
        )

    def test_punctuation_and_case_are_normalised(self):
        self.assertTrue(
            _title_matches(
                "VoiceBench: Benchmarking LLM-Based Voice Assistants",
                "VoiceBench - Benchmarking LLM Based Voice Assistants",
            )
        )

    def test_different_paper_is_rejected(self):
        self.assertFalse(
            _title_matches(
                "VoiceBench: Benchmarking LLM-Based Voice Assistants",
                "A Survey of Retrieval Augmented Generation",
            )
        )


class CitationLookupTests(unittest.TestCase):
    def _paper(self):
        return Paper(
            id="note-1",
            title="VoiceBench: Benchmarking LLM-Based Voice Assistants",
            abstract="x" * 100,
            published=datetime(2025, 1, 1, tzinfo=timezone.utc),
            source="openreview",
        )

    @patch("src.sources.scholar.MATCH_SPACING_SECONDS", 0)
    @patch("src.sources.scholar._match_with_backoff")
    def test_title_match_marks_citations_known(self, match):
        paper = self._paper()
        match.return_value = {
            "data": [
                {
                    "title": paper.title,
                    "year": 2025,
                    "citationCount": 42,
                    "influentialCitationCount": 5,
                }
            ]
        }
        enriched = scholar.enrich_citations_by_title([paper], limit=1)
        self.assertEqual(enriched, 1)
        self.assertTrue(paper.citations_known)
        self.assertEqual(paper.citations, 42)

    @patch("src.sources.scholar.MATCH_SPACING_SECONDS", 0)
    @patch("src.sources.scholar._match_with_backoff")
    def test_wrong_title_stays_unknown(self, match):
        paper = self._paper()
        match.return_value = {
            "data": [
                {
                    "title": "A Survey of Retrieval Augmented Generation",
                    "year": 2025,
                    "citationCount": 999,
                }
            ]
        }
        enriched = scholar.enrich_citations_by_title([paper], limit=1)
        self.assertEqual(enriched, 0)
        self.assertFalse(paper.citations_known)
        self.assertEqual(paper.citations, 0)


if __name__ == "__main__":
    unittest.main()
