"""Resolve venues that have an `openalex_search` but no pinned id.

Run this after setting OPENALEX_API_KEY:

    python -m src.audit_venues
    python -m src.audit_venues --limit 20
    python -m src.audit_venues --no-verify

OpenAlex often keeps an old, near-empty source record for a conference alongside the
live one (MICCAI's legacy record has 44 works; ECCV's has 18). So a name match alone is
not enough: the audit checks up to `--max-candidates` plausible sources and accepts the
most similar one that actually published something in the last two years.

Results go to data/venue_ids.json, which the daily run reads. Venues that cannot be
resolved are printed with candidates so you can pin one by hand, or move the venue to
Semantic Scholar with an `s2:` alias.
"""

import argparse
import re
import time

from .config_loader import VENUE_IDS_PATH, load_venues
from .sources.base import months_ago_date
from .sources.openalex import (
    SOURCES_URL,
    WORKS_URL,
    BudgetExhausted,
    _get_json,
    _load_cache,
    _norm,
    _save_cache,
    source_ready,
)

STOPWORDS = {
    "on", "of", "and", "the", "for", "in", "a", "an", "at", "to",
    "proceedings", "proc",
}

# Sources that a fuzzy search reliably confuses with a different venue.
# ICSE's search returns SEKE ("Software Engineering and Knowledge Engineering").
BLOCKED_SOURCES = {
    "icse": {"S4220650826"},
}


def _tokens(text):
    return {
        token
        for token in _norm(text).split()
        if token and token not in STOPWORDS
    }


def _similarity(target, candidate):
    """Token F1, not character similarity.

    Character similarity accepts "Automated Software Engineering" for
    "International Conference on Software Engineering" (0.81). Token F1 penalises
    the extra words and scores it 0.73 instead.
    """
    left, right = _tokens(target), _tokens(candidate)
    if not left or not right:
        return 0.0
    overlap = len(left & right)
    if not overlap:
        return 0.0
    precision = overlap / len(right)
    recall = overlap / len(left)
    f1 = 2 * precision * recall / (precision + recall)
    # Single-token names ("Interspeech" vs "Interspeech (USB)") are punished by F1
    # for one harmless extra token; treat full recall as a strong match.
    if recall == 1.0 and len(right) <= len(left) + 1:
        f1 = max(f1, 0.85)
    return f1


def _candidates(venue, per_page=12):
    payload = _get_json(SOURCES_URL, {"search": venue.openalex_search, "per-page": per_page})
    scored = []
    for row in payload.get("results") or []:
        name = row.get("display_name") or ""
        scored.append((_similarity(venue.full, name), row))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored


def _recent_works(source_id, months=24):
    payload = _get_json(
        WORKS_URL,
        {
            "filter": (
                f"primary_location.source.id:{source_id},"
                f"from_publication_date:{months_ago_date(months).isoformat()}"
            ),
            "per-page": 1,
            "select": "id",
        },
    )
    return payload.get("meta", {}).get("count", 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=0.75, help="minimum token F1")
    parser.add_argument("--max-candidates", type=int, default=4, help="sources checked per venue")
    parser.add_argument("--min-recent", type=int, default=5, help="minimum works in the window")
    parser.add_argument("--delay", type=float, default=0.35, help="seconds between requests")
    parser.add_argument("--limit", type=int, default=0, help="only try the first N venues")
    parser.add_argument("--no-verify", action="store_true", help="skip the recent-works check")
    args = parser.parse_args()

    venues = load_venues()
    pending = [
        v
        for v in venues.values()
        if not v.openalex and not v.s2 and not v.openreview and not source_ready(v) and v.openalex_search
    ]
    if args.limit:
        pending = pending[: args.limit]

    print(f"venues total: {len(venues)}")
    print(f"pending resolution: {len(pending)}")
    print(
        f"threshold: {args.threshold}  candidates/venue: {args.max_candidates}  "
        f"verify: {not args.no_verify}\n"
    )

    cache = _load_cache()
    accepted, rejected = [], []

    for index, venue in enumerate(pending, 1):
        try:
            scored = _candidates(venue)
        except BudgetExhausted as exc:
            print(f"\nSTOP after {index - 1}: {exc}")
            break
        except Exception as exc:
            print(f"{index:3}. ERR  {venue.label:26} {exc}")
            continue

        shortlist = [pair for pair in scored if pair[0] >= args.threshold][: args.max_candidates]
        blocked = BLOCKED_SOURCES.get(venue.key, set())
        verified = []
        budget_hit = False

        for ratio, row in shortlist:
            source_id = (row.get("id") or "").rsplit("/", 1)[-1]
            if not source_id or source_id in blocked:
                continue
            recent = None
            if not args.no_verify:
                try:
                    recent = _recent_works(source_id)
                except BudgetExhausted as exc:
                    print(f"\nSTOP during verify: {exc}")
                    budget_hit = True
                    break
                except Exception:
                    recent = None
            if recent is not None and recent < args.min_recent:
                continue
            verified.append((ratio, row, source_id, recent))

        if budget_hit:
            break

        if verified:
            ratio, row, source_id, recent = max(verified, key=lambda item: item[0])
            cache[venue.key] = {
                "id": source_id,
                "name": row.get("display_name"),
                "score": round(ratio, 3),
                "recent_works": recent,
            }
            accepted.append(venue.key)
            extra = f"recent={recent}" if recent is not None else "unverified"
            print(
                f"{index:3}. OK   {venue.label:26} -> {source_id} "
                f"({ratio:.2f}, {extra}) {str(row.get('display_name'))[:44]}"
            )
        else:
            reason = "no plausible source with recent works"
            rejected.append((venue, scored, reason))
            best = shortlist[0][0] if shortlist else (scored[0][0] if scored else 0.0)
            print(f"{index:3}. ???? {venue.label:26} best={best:.2f}  {reason}")

        time.sleep(args.delay)

    if accepted:
        _save_cache()
        print(f"\nwrote {VENUE_IDS_PATH} ({len(accepted)} new ids)")

    print(f"\nresolved: {len(accepted)}   unresolved: {len(rejected)}")
    if rejected:
        print("\nUnresolved. Pin with `openalex: S...` or switch to `s2:` in config/venues.yaml:")
        for venue, scored, reason in rejected:
            print(f"\n  {venue.key}  ({venue.label}) - {reason}")
            for ratio, row in scored[:5]:
                print(
                    f"    {ratio:.2f}  {(row.get('id') or '').rsplit('/', 1)[-1]:14} "
                    f"w={row.get('works_count')}  {str(row.get('display_name'))[:62]}"
                )


if __name__ == "__main__":
    main()
