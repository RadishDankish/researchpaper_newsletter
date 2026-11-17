import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config_loader import Domain
from src.discovery import domain_terms, rank_papers, relevance_score, score_paper
from src.sources.base import Paper


def paper(title, abstract, genre, authors=("a", "b"), citations=10):
    p = Paper(
        id=title,
        title=title,
        abstract=abstract,
        authors=list(authors),
        published=datetime.now(timezone.utc),
        citations=citations,
        venue_tier=1,
    )
    p.genre = genre
    p.citations_known = True
    return p


DOMAIN = Domain(
    name="TestDomain",
    weight=1.0,
    queries=["low-bit inference"],
    venues=[],
    keywords=["quantization"],
)


class RankingTests(unittest.TestCase):
    def setUp(self):
        # Keep assertions independent of any local feedback file.
        self.venue_patch = patch("src.discovery.venue_bonus", return_value=0.0)
        self.genre_patch = patch("src.discovery.genre_bonus", return_value=0.0)
        self.venue_patch.start()
        self.genre_patch.start()
        self.addCleanup(self.venue_patch.stop)
        self.addCleanup(self.genre_patch.stop)

    def test_genre_bonus_applied(self):
        now = datetime.now(timezone.utc)
        p = paper("A dataset", "We release a corpus.", "dataset")
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["genre"], 1.4)

    def test_theory_genre_penalised(self):
        now = datetime.now(timezone.utc)
        p = paper("A theorem", "We prove a bound.", "theory")
        score_paper(p, DOMAIN, now)
        self.assertLess(p.score_parts["genre"], 0)

    def test_dataset_mention_bonus(self):
        now = datetime.now(timezone.utc)
        p = paper("A method", "We evaluate on a benchmark.", "method")
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["dataset"], 0.4)

    def test_theory_only_penalty(self):
        now = datetime.now(timezone.utc)
        p = paper(
            "A proof",
            "We prove a theorem and a lemma under weaker assumptions.",
            "method",
        )
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["theory"], -0.8)

    @patch("src.discovery.venue_bonus", return_value=0.5)
    @patch("src.discovery.genre_bonus", return_value=0.3)
    def test_feedback_bonuses_feed_the_score(self, _genre, _venue):
        now = datetime.now(timezone.utc)
        p = paper("A dataset", "We release a corpus.", "dataset")
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["venue"], 3.5)
        self.assertEqual(p.score_parts["genre"], 1.7)

    def test_missing_citations_are_not_scored_as_zero(self):
        now = datetime.now(timezone.utc)
        p = paper(
            "Quantized dataset",
            "We study quantized low-bit inference and release a corpus.",
            "dataset",
            citations=0,
        )
        p.citations_known = False
        score_paper(p, DOMAIN, now)
        self.assertIsNone(p.score_parts["citation"])
        self.assertGreater(p.score, 7.9)
        self.assertAlmostEqual(p.score, 9.4, places=1)

    def test_known_zero_citations_keep_the_citation_term(self):
        now = datetime.now(timezone.utc)
        p = paper(
            "Quantized dataset",
            "We study quantized low-bit inference and release a corpus.",
            "dataset",
            citations=0,
        )
        p.citations_known = True
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["citation"], 0.0)
        self.assertAlmostEqual(p.score, 7.9, places=1)

    def test_ranking_imputes_median_instead_of_maximum(self):
        now = datetime.now(timezone.utc)
        unknown = paper(
            "Quantized dataset",
            "We study quantized low-bit inference and release a corpus.",
            "dataset",
            citations=0,
        )
        unknown.citations_known = False
        low_one = paper(
            "Quantized method",
            "We study quantized low-bit inference.",
            "method",
            citations=0,
        )
        low_two = paper(
            "Quantized evaluation",
            "We study quantized low-bit inference and release a corpus.",
            "evaluation",
            citations=0,
        )
        high = paper(
            "Quantized method",
            "We study quantized low-bit inference and release a corpus.",
            "method",
            citations=100,
        )
        ranked = rank_papers([unknown, low_one, low_two, high], DOMAIN, now)
        self.assertEqual(ranked[0][0], high)
        self.assertLess(unknown.score, high.score)

    def test_missing_citations_do_not_scale_penalties(self):
        now = datetime.now(timezone.utc)
        p = paper("A theorem", "We prove a bound.", "theory", citations=0)
        p.citations_known = False
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["theory"], -0.8)
        self.assertEqual(p.score_parts["genre"], -1.0)

    def test_theory_with_experiments_is_not_theory_only(self):
        now = datetime.now(timezone.utc)
        p = paper(
            "A proof",
            "We prove a theorem and also run experiments on two datasets.",
            "method",
        )
        score_paper(p, DOMAIN, now)
        self.assertEqual(p.score_parts["theory"], 0.0)

    def test_no_actionability_term(self):
        now = datetime.now(timezone.utc)
        p = paper("A method", "We propose a model.", "method")
        score_paper(p, DOMAIN, now)
        self.assertNotIn("actionability", p.score_parts)

    def test_synonym_is_enough_for_relevance(self):
        p = paper("Quantized models", "We study int8 weights.", "method")
        self.assertGreater(relevance_score(p, DOMAIN), 0)

    def test_query_term_is_enough_for_relevance(self):
        p = paper("Low-Bit Inference", "We study inference cost.", "method")
        self.assertGreater(relevance_score(p, DOMAIN), 0)

    def test_unrelated_paper_scores_zero_relevance(self):
        p = paper("Soil moisture", "A study of agricultural soil.", "method")
        self.assertEqual(relevance_score(p, DOMAIN), 0)

    def test_graph_vocabulary_does_not_leak_neuroscience(self):
        graph = Domain(
            name="GraphOnly",
            weight=1.0,
            queries=["graph neural network"],
            venues=[],
            keywords=["graph neural network"],
        )
        terms = domain_terms(graph)
        for wrong in ("brain", "eeg", "fmri", "spike", "forecast", "temporal"):
            self.assertNotIn(wrong, terms)

    def test_speech_keyword_matches_acoustic_phrase(self):
        speech = Domain(
            name="SpeechOnly", weight=1.0, queries=["speech"], venues=[], keywords=["speech"]
        )
        p = paper("Acoustic modelling", "We study spoken language and speaker recognition.", "method")
        self.assertGreater(relevance_score(p, speech), 0)

    def test_tabular_matches_boosting_synonym(self):
        tabular = Domain(
            name="TabularOnly", weight=1.0, queries=["tabular"], venues=[], keywords=["tabular"]
        )
        p = paper("A study", "We use gradient boosting on categorical columns.", "method")
        self.assertGreater(relevance_score(p, tabular), 0)

    def test_short_acronym_needs_word_boundary(self):
        rag = Domain(name="RagOnly", weight=1.0, queries=["rag"], venues=[], keywords=["rag"])
        p = paper("Storage systems", "We study storage reliability.", "method")
        self.assertEqual(relevance_score(p, rag), 0)


if __name__ == "__main__":
    unittest.main()
