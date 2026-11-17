import json
import os
from datetime import datetime, timedelta, timezone

from .config_loader import HISTORY_MAX_AGE_DAYS, HISTORY_PATH
from .sources.base import canonical_key


class History:
    def __init__(self, path=None, max_age_days=HISTORY_MAX_AGE_DAYS):
        self.path = path or HISTORY_PATH
        self.max_age_days = max_age_days
        # One digest can contain several picks and runners-up. The scheduler
        # counts unique run ids, not individual papers.
        self.run_id = datetime.now(timezone.utc).isoformat()
        self.data = {"sent": []}
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
        self.prune()

    def prune(self):
        cutoff = datetime.now(timezone.utc) - timedelta(days=self.max_age_days)
        kept = []
        for entry in self.data.get("sent", []):
            try:
                sent_at = datetime.fromisoformat(entry["sent_at"])
            except (KeyError, TypeError, ValueError):
                continue
            if sent_at.tzinfo is None:
                sent_at = sent_at.replace(tzinfo=timezone.utc)
            if sent_at >= cutoff:
                kept.append(entry)
        removed = len(self.data.get("sent", [])) - len(kept)
        if removed:
            print(f"History pruned: dropped {removed} entries older than {self.max_age_days} days")
        self.data["sent"] = kept

    def sent_ids(self, email=None):
        return {
            entry.get("paper_id")
            for entry in self.data.get("sent", [])
            if entry.get("paper_id")
            and (email is None or entry.get("email") == email)
        }

    def sent_keys(self, email=None):
        """Everything that must block a repeat.

        New entries store the same canonical key used for in-run dedupe. Old
        entries predate that field, so their paper id and title-derived key are
        included as well.
        """
        keys = set()
        for entry in self.data.get("sent", []):
            if email is not None and entry.get("email") != email:
                continue
            paper_id = entry.get("paper_id")
            if paper_id:
                keys.add(paper_id)
                if paper_id.lower().startswith("10."):
                    keys.add(canonical_key(paper_id, ""))
            dedupe_key = entry.get("dedupe_key")
            if dedupe_key:
                keys.add(dedupe_key)
            title = entry.get("title")
            if title:
                keys.add(canonical_key("", title))
        return keys

    def record(self, email, paper, domain_name, role="pick"):
        self.data["sent"].append(
            {
                "email": email,
                "paper_id": paper.id,
                "dedupe_key": paper.dedupe_key,
                "title": paper.title,
                "domain": domain_name,
                "role": role,
                "run_id": self.run_id,
                "sent_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)


def _is_sent(paper, already_sent):
    return (
        paper.id in already_sent
        or paper.dedupe_key in already_sent
        or canonical_key("", paper.title) in already_sent
    )


def select_paper(ranked, already_sent):
    for paper, score, domain_name in ranked:
        # New history entries carry dedupe_key; old ones are matched by id or
        # by the title-derived fallback added in History.sent_keys().
        if not _is_sent(paper, already_sent):
            return paper, domain_name
    return None, None


def select_digest(ranked, already_sent, picks=3, runners=5):
    """Return the next unseen picks and a set of one-line runners-up."""
    selected = []
    runners_up = []
    seen = set()
    for paper, score, domain_name in ranked:
        if _is_sent(paper, already_sent):
            continue
        key = paper.dedupe_key
        if key in seen:
            continue
        seen.add(key)
        item = (paper, score, domain_name)
        if len(selected) < picks:
            selected.append(item)
        elif len(runners_up) < runners:
            runners_up.append(item)
        else:
            break
    return selected, runners_up
