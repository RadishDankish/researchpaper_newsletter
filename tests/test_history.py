import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.selection import History, select_paper
from src.sources.base import Paper, canonical_key


def make_paper(paper_id, title, doi=""):
    return Paper(
        id=paper_id,
        title=title,
        abstract="x" * 100,
        doi=doi,
    )


class CanonicalKeyTests(unittest.TestCase):
    def test_doi_key_is_lowercased(self):
        self.assertEqual(
            canonical_key("10.1234/ABC", "Ignored"),
            "doi:10.1234/abc",
        )

    def test_title_key_is_normalised(self):
        self.assertEqual(
            canonical_key("", "A  Great: Paper!"),
            "title:a great paper",
        )


class HistoryKeyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "history.json")

    def _write_history(self, entries):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"sent": entries}, f)

    def _old_entry(self, paper_id, title):
        return {
            "email": "t@example.com",
            "paper_id": paper_id,
            "title": title,
            "domain": "Test",
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }

    def test_record_saves_dedupe_key(self):
        history = History(path=self.path)
        paper = make_paper("note-1", "A Great Paper")
        history.record("t@example.com", paper, "Test")
        self.assertEqual(
            history.data["sent"][0]["dedupe_key"], "title:a great paper"
        )

    def test_new_entry_blocks_same_title_with_different_id(self):
        history = History(path=self.path)
        old = make_paper("note-1", "A Great Paper")
        new = make_paper("note-2", "A great paper")
        history.record("t@example.com", old, "Test")
        selected, _ = select_paper(
            [(new, 1.0, "Test")], history.sent_keys("t@example.com")
        )
        self.assertIsNone(selected)

    def test_old_entry_blocks_same_paper_id(self):
        self._write_history(
            [self._old_entry("note-123", "A completely different title")]
        )
        history = History(path=self.path)
        paper = make_paper("note-123", "A New Title")
        selected, _ = select_paper(
            [(paper, 1.0, "Test")], history.sent_keys("t@example.com")
        )
        self.assertIsNone(selected)

    def test_old_entry_blocks_same_title(self):
        self._write_history(
            [self._old_entry("arXiv:2401.00001v1", "A Great Paper")]
        )
        history = History(path=self.path)
        paper = make_paper("10.5555/new", "A great paper", doi="10.5555/new")
        selected, _ = select_paper(
            [(paper, 1.0, "Test")], history.sent_keys("t@example.com")
        )
        self.assertIsNone(selected)

    def test_old_doi_entry_blocks_doi_key(self):
        self._write_history([self._old_entry("10.1234/ABC", "Old title")])
        history = History(path=self.path)
        paper = make_paper("note-9", "New title", doi="10.1234/abc")
        selected, _ = select_paper(
            [(paper, 1.0, "Test")], history.sent_keys("t@example.com")
        )
        self.assertIsNone(selected)

    def test_unseen_paper_is_selected(self):
        history = History(path=self.path)
        old = make_paper("note-1", "A Great Paper")
        new = make_paper("note-2", "Another Paper")
        history.record("t@example.com", old, "Test")
        selected, domain = select_paper(
            [(new, 1.0, "Test")], history.sent_keys("t@example.com")
        )
        self.assertEqual(selected, new)
        self.assertEqual(domain, "Test")


if __name__ == "__main__":
    unittest.main()
