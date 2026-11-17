import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config_loader import Domain, Venue
from src.discovery import discover_domain
from src.sources.base import Paper


def make_domain():
    venue = Venue(
        key="coling",
        label="COLING",
        full="International Conference on Computational Linguistics",
        openalex="S4306419219",
    )
    return Domain(
        name="Test",
        weight=1.0,
        queries=["quantization"],
        venues=[venue],
        keywords=["quantization"],
    )


class EmptyVenueWarningTests(unittest.TestCase):
    @patch("src.discovery.discover_openalex", return_value=[])
    def test_zero_source_candidates_warns_once(self, _discover):
        diagnostics = []
        output = io.StringIO()
        with redirect_stdout(output):
            papers = discover_domain(make_domain(), diagnostics=diagnostics)

        self.assertEqual(papers, [])
        log = output.getvalue()
        self.assertIn("WARNING COLING (coling)", log)
        self.assertIn("source returned 0 candidates", log)
        self.assertEqual(log.count("WARNING"), 1)
        self.assertEqual(len(diagnostics), 1)

    @patch("src.discovery.discover_openalex")
    def test_zero_relevant_candidates_warns(self, discover):
        discover.return_value = [
            Paper(
                id="soil-1",
                title="Soil moisture estimation",
                abstract="A study of agricultural soil and crop water.",
            )
        ]
        output = io.StringIO()
        with redirect_stdout(output):
            papers = discover_domain(make_domain())

        self.assertEqual(papers, [])
        self.assertIn("0 relevant of 1", output.getvalue())


if __name__ == "__main__":
    unittest.main()
