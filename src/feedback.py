"""Feedback capture and learned ranking/scheduling weights.

Votes are stored in data/feedback.json. Each vote carries the paper's domain,
venue and genre, so one file can drive three adjustments:

* domain multiplier — how often the scheduler should pick that domain
* venue bonus       — added to the venue tier score
* genre bonus       — added to the detected genre score

The maths is deliberately conservative: a Laplace-style prior of five votes
means one click moves a weight only slightly, and every adjustment is clamped.
"""

import argparse
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from urllib.parse import urlencode

from .config_loader import PROJECT_ROOT, env

FEEDBACK_PATH = os.path.join(PROJECT_ROOT, "data", "feedback.json")
FEEDBACK_WEIGHTS_PATH = os.path.join(PROJECT_ROOT, "data", "feedback_weights.json")

PRIOR_VOTES = 5.0
DOMAIN_MAX_ADJUST = 0.6
VENUE_BONUS_MAX = 0.5
GENRE_BONUS_MAX = 0.5

_LOCK = threading.Lock()
_WEIGHTS_CACHE = None


def reset_cache():
    global _WEIGHTS_CACHE
    _WEIGHTS_CACHE = None


def _atomic_json(path, payload):
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(prefix=".feedback-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def load_feedback(path=None):
    path = path or FEEDBACK_PATH
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("votes"), list):
        return payload["votes"]
    return []


def save_feedback(votes, path=None):
    _atomic_json(path or FEEDBACK_PATH, {"votes": votes})


def _vote_value(entry):
    vote = entry.get("vote")
    if vote in ("up", 1, "1", "👍"):
        return 1
    if vote in ("down", -1, "-1", "👎"):
        return -1
    return 0


def _stats(entries):
    ups = sum(1 for entry in entries if _vote_value(entry) == 1)
    downs = sum(1 for entry in entries if _vote_value(entry) == -1)
    total = ups + downs
    preference = (ups - downs) / (total + PRIOR_VOTES) if total else 0.0
    return preference, ups, downs, total


def _group(votes, field):
    grouped = {}
    for entry in votes:
        key = (entry.get(field) or "").strip()
        if not key:
            continue
        grouped.setdefault(key, []).append(entry)
    return grouped


def _clamp(value, low, high):
    return max(low, min(high, value))


def compute_adjustments(votes):
    domains = {}
    for key, entries in _group(votes, "domain").items():
        preference, ups, downs, total = _stats(entries)
        domains[key] = {
            "up": ups,
            "down": downs,
            "votes": total,
            "multiplier": round(
                _clamp(1 + preference * DOMAIN_MAX_ADJUST, 0.4, 1.6), 3
            ),
        }

    venues = {}
    for key, entries in _group(votes, "venue_key").items():
        preference, ups, downs, total = _stats(entries)
        venues[key] = {
            "up": ups,
            "down": downs,
            "votes": total,
            "bonus": round(
                _clamp(preference * VENUE_BONUS_MAX, -VENUE_BONUS_MAX, VENUE_BONUS_MAX),
                3,
            ),
        }

    genres = {}
    for key, entries in _group(votes, "genre").items():
        preference, ups, downs, total = _stats(entries)
        genres[key] = {
            "up": ups,
            "down": downs,
            "votes": total,
            "bonus": round(
                _clamp(preference * GENRE_BONUS_MAX, -GENRE_BONUS_MAX, GENRE_BONUS_MAX),
                3,
            ),
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "prior_votes": PRIOR_VOTES,
        "total_votes": len(votes),
        "domains": domains,
        "venues": venues,
        "genres": genres,
    }


def write_adjustments(weights, path=None):
    _atomic_json(path or FEEDBACK_WEIGHTS_PATH, weights)


def _weights_from_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def get_weights():
    global _WEIGHTS_CACHE
    if _WEIGHTS_CACHE is not None:
        return _WEIGHTS_CACHE

    weights = _weights_from_file(FEEDBACK_WEIGHTS_PATH)
    if weights is not None:
        try:
            if os.path.getmtime(FEEDBACK_WEIGHTS_PATH) < os.path.getmtime(FEEDBACK_PATH):
                weights = None
        except OSError:
            pass

    if weights is None:
        votes = load_feedback()
        weights = compute_adjustments(votes)
        if votes or os.path.exists(FEEDBACK_PATH):
            try:
                write_adjustments(weights)
            except OSError as exc:
                print(f"could not write feedback weights: {exc}")
    _WEIGHTS_CACHE = weights
    return weights


def domain_multiplier(domain_name):
    try:
        entry = get_weights().get("domains", {}).get(domain_name) or {}
        return float(entry.get("multiplier", 1.0))
    except (TypeError, ValueError):
        return 1.0


def venue_bonus(venue_key):
    try:
        entry = get_weights().get("venues", {}).get(venue_key) or {}
        return float(entry.get("bonus", 0.0))
    except (TypeError, ValueError):
        return 0.0


def genre_bonus(genre):
    try:
        entry = get_weights().get("genres", {}).get(genre) or {}
        return float(entry.get("bonus", 0.0))
    except (TypeError, ValueError):
        return 0.0


def record_vote(payload, path=None, weights_path=None, dedupe=True):
    """Validate and persist one vote, then rebuild the derived weights."""
    vote = payload.get("vote")
    if vote not in ("up", "down"):
        raise ValueError("vote must be 'up' or 'down'")
    paper_id = (payload.get("paper_id") or "").strip()
    if not paper_id:
        raise ValueError("paper_id is required")

    now = datetime.now(timezone.utc)
    entry = {
        "recorded_at": now.isoformat(),
        "vote": vote,
        "paper_id": paper_id,
        "dedupe_key": payload.get("dedupe_key") or "",
        "title": payload.get("title") or "",
        "domain": payload.get("domain") or "",
        "venue_key": payload.get("venue_key") or "",
        "venue_label": payload.get("venue_label") or "",
        "genre": payload.get("genre") or "",
        "tier": payload.get("tier") or "",
        "source": payload.get("source") or "email",
    }
    if payload.get("issue"):
        entry["issue"] = str(payload["issue"])

    with _LOCK:
        votes = load_feedback(path)
        if dedupe:
            today = now.date().isoformat()
            for existing in votes:
                if (
                    existing.get("paper_id") == paper_id
                    and existing.get("vote") == vote
                    and (existing.get("recorded_at") or "")[:10] == today
                ):
                    return existing, False

        votes.append(entry)
        save_feedback(votes, path)
        weights = compute_adjustments(votes)
        write_adjustments(weights, weights_path)
        global _WEIGHTS_CACHE
        _WEIGHTS_CACHE = weights
    return entry, True


def ingest_issue(title, body, number=None):
    """Parse the hidden feedback payload from a GitHub issue body."""
    match = re.search(r"<!--\s*feedback:(.*?)\s*-->", body or "", re.S)
    if not match:
        raise ValueError("issue body has no feedback payload")
    payload = json.loads(match.group(1))
    payload["source"] = "github-issue"
    if number:
        payload["issue"] = number
    return record_vote(payload)


def feedback_url(paper, vote, domain_name):
    """Return a feedback URL, preferring the write endpoint over GitHub issues."""
    if vote not in ("up", "down"):
        raise ValueError("vote must be 'up' or 'down'")
    payload = {
        "vote": vote,
        "paper_id": paper.id,
        "dedupe_key": paper.dedupe_key,
        "title": paper.title,
        "domain": domain_name or "",
        "venue_key": paper.venue_key,
        "venue_label": paper.venue_label,
        "genre": paper.genre,
        "tier": paper.venue_tier,
        "source": "email",
    }

    base = env("FEEDBACK_URL")
    if base:
        token = env("FEEDBACK_TOKEN")
        if token:
            payload["token"] = token
        separator = "&" if "?" in base else "?"
        return base + separator + urlencode(payload)

    repo = env("FEEDBACK_GITHUB_REPO") or env("GITHUB_REPOSITORY")
    if repo:
        icon = "👍" if vote == "up" else "👎"
        title = f"[feedback] {icon} {paper.title[:80]}"
        body = (
            f"Feedback for **{paper.title}**\n\n"
            f"<!-- feedback:{json.dumps(payload, ensure_ascii=False)} -->"
        )
        return "https://github.com/" + repo + "/issues/new?" + urlencode(
            {"title": title, "body": body}
        )

    return ""


def _main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command")

    ingest = subparsers.add_parser("ingest-issue")
    ingest.add_argument("--title", default=os.environ.get("ISSUE_TITLE", ""))
    ingest.add_argument("--body", default=os.environ.get("ISSUE_BODY", ""))
    ingest.add_argument("--number", default=os.environ.get("ISSUE_NUMBER", ""))

    subparsers.add_parser("recompute")
    args = parser.parse_args()

    if args.command == "ingest-issue":
        entry, created = ingest_issue(args.title, args.body, args.number or None)
        verb = "recorded" if created else "already recorded"
        print(f"{verb}: {entry.get('vote')} for {entry.get('title') or entry.get('paper_id')}")
    elif args.command == "recompute":
        weights = compute_adjustments(load_feedback())
        write_adjustments(weights)
        print(
            f"recomputed from {weights['total_votes']} votes: "
            f"{len(weights['domains'])} domains, "
            f"{len(weights['venues'])} venues, "
            f"{len(weights['genres'])} genres"
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    _main()
