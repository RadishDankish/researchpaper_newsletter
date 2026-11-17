"""OpenReview discovery.

OpenReview hosts ICLR, ICML, COLM, TMLR and many workshops. The clean listing
endpoint (`/notes?content.venueid=...`) is challenge-protected for anonymous
callers, so it is used when `OPENREVIEW_TOKEN` is configured. Without a token we
fall back to the public `/notes/search` endpoint, now with offset pagination so
the local relevance gate sees far more than the first 1,000 hits.

Acceptance is decided by `content.venueid == group` when that field exists.
The old venue-string blacklist remains only as a fallback for old notes.
"""

import json
import os
import re
import time
from datetime import datetime, timezone

import requests

from ..config_loader import MAX_ABSTRACT_CHARS, PROJECT_ROOT, env
from .base import Paper, months_ago_date
from .http import clean_text

API_URL = "https://api2.openreview.net/notes/search"
LIST_URL = "https://api2.openreview.net/notes"
PAGE_LIMIT = 1000
SEARCH_MAX_PAGES = 5
LIST_MAX_PAGES = 10
POLITE_DELAY_SECONDS = 1.2
TIMEOUT = 90
CACHE_DIR = os.path.join(PROJECT_ROOT, "data", "openreview_cache")
CACHE_TTL_SECONDS = 30 * 24 * 60 * 60
OPENREVIEW_RUN_BUDGET_SECONDS = 420

BLOCKED_VENUE_MARKERS = (
    "submitted",
    "withdrawn",
    "rejected",
    "retracted",
    "under review",
    "decision pending",
    "desk reject",
)

_listing_unavailable = False
_listed_groups = set()
_run_deadline = None
_budget_warned = False


class ChallengeRequired(RuntimeError):
    pass


def _budget_spent():
    """Keep pagination from eating the whole 20-minute cron window."""
    global _run_deadline, _budget_warned
    if _run_deadline is None:
        _run_deadline = time.time() + OPENREVIEW_RUN_BUDGET_SECONDS
    if time.time() < _run_deadline:
        return False
    if not _budget_warned:
        print(
            f"  [openreview] {OPENREVIEW_RUN_BUDGET_SECONDS}s run budget spent; "
            "using partial results"
        )
        _budget_warned = True
    return True


def _headers():
    headers = {
        "User-Agent": "research-digest-agent/1.0",
        "Accept": "application/json",
    }
    token = env("OPENREVIEW_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _groups(template, months):
    """Expand a group template for every year inside the window."""
    if "{year}" not in template:
        return [template]
    start = months_ago_date(months).year
    end = datetime.now(timezone.utc).year
    return [template.format(year=year) for year in range(start, end + 1)]


def _request(url, params):
    resp = requests.get(url, params=params, headers=_headers(), timeout=TIMEOUT)
    if resp.status_code == 403:
        raise ChallengeRequired(resp.text[:300])
    if resp.status_code != 200:
        raise RuntimeError(f"OpenReview HTTP {resp.status_code}: {resp.text[:120]}")
    return resp.json()


def _search_page(group, query, offset):
    return _request(
        API_URL,
        {
            "term": query,
            "group": group,
            "limit": PAGE_LIMIT,
            "offset": offset,
            "source": "forum",
        },
    )


def _listing_page(group, offset):
    return _request(
        LIST_URL,
        {
            "content.venueid": group,
            "limit": PAGE_LIMIT,
            "offset": offset,
            "source": "forum",
        },
    )


def _search_group(group, query):
    """Public search, paginated past the old 1,000-note cutoff."""
    notes = []
    offset = 0
    while offset < SEARCH_MAX_PAGES * PAGE_LIMIT and not _budget_spent():
        payload = _search_page(group, query, offset)
        batch = payload.get("notes") or []
        if not batch:
            break
        notes.extend(batch)
        offset += len(batch)
        if len(batch) < PAGE_LIMIT:
            break
        try:
            count = int(payload.get("count") or 0)
        except (TypeError, ValueError):
            count = 0
        if count and offset >= count:
            break
        time.sleep(POLITE_DELAY_SECONDS)
    return notes


def _cache_path(group):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", group).strip("_")
    return os.path.join(CACHE_DIR, f"{safe}.json")


def _compact_note(note):
    """Keep only the fields discovery needs, so the cache stays small."""
    content = note.get("content") or {}
    keep = (
        "title",
        "abstract",
        "authors",
        "venue",
        "venueid",
        "pdf",
        "link_to_code",
        "keywords",
    )
    return {
        "id": note.get("id"),
        "forum": note.get("forum"),
        "cdate": note.get("cdate"),
        "tcdate": note.get("tcdate"),
        "pdate": note.get("pdate"),
        "mdate": note.get("mdate"),
        "content": {key: content[key] for key in keep if key in content},
    }


def _load_cached(group):
    try:
        with open(_cache_path(group), "r", encoding="utf-8") as f:
            payload = json.load(f)
        fetched_at = datetime.fromisoformat(payload["fetched_at"])
        if fetched_at.tzinfo is None:
            fetched_at = fetched_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - fetched_at).total_seconds()
        if age > CACHE_TTL_SECONDS:
            return None
        return payload.get("notes") or []
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _save_cached(group, notes):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(_cache_path(group), "w", encoding="utf-8") as f:
            json.dump(
                {
                    "group": group,
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "notes": [_compact_note(note) for note in notes],
                },
                f,
            )
    except OSError as exc:
        print(f"  [openreview] could not cache {group}: {exc}")


def _list_group(group):
    """All accepted notes for one venue-year, or None to use search fallback."""
    global _listing_unavailable
    if _listing_unavailable:
        return None
    if not env("OPENREVIEW_TOKEN"):
        print(
            "  [openreview] OPENREVIEW_TOKEN not set; "
            "using paginated public search"
        )
        _listing_unavailable = True
        return None

    cached = _load_cached(group)
    if cached is not None:
        print(f"  [openreview] {group}: {len(cached)} cached accepted notes")
        return cached

    if _budget_spent():
        return None

    notes = []
    offset = 0
    try:
        while len(notes) < LIST_MAX_PAGES * PAGE_LIMIT and not _budget_spent():
            payload = _listing_page(group, offset)
            batch = payload.get("notes") or []
            notes.extend(batch)
            if len(batch) < PAGE_LIMIT:
                break
            offset += len(batch)
            time.sleep(POLITE_DELAY_SECONDS)
    except ChallengeRequired as exc:
        print(
            f"  [openreview] listing blocked for {group} "
            f"({exc}); falling back to paginated search"
        )
        _listing_unavailable = True
        return None
    except Exception as exc:
        print(f"  [openreview] listing failed for {group}: {exc}")
        return None

    notes = [note for note in notes if _is_accepted(note, group)]
    _save_cached(group, notes)
    print(f"  [openreview] {group}: {len(notes)} accepted notes from listing")
    return notes


def _value(content, key):
    entry = content.get(key)
    if isinstance(entry, dict):
        return entry.get("value")
    return entry


def _is_accepted(note, group):
    """Exact venueid match; the string blacklist is only a legacy fallback."""
    content = note.get("content") or {}
    venueid = _value(content, "venueid")
    if isinstance(venueid, str) and venueid.strip():
        return venueid.strip() == group

    venue_string = _value(content, "venue") or ""
    lowered = str(venue_string).lower()
    if not lowered:
        return False
    return not any(marker in lowered for marker in BLOCKED_VENUE_MARKERS)


def _timestamp(note, field):
    value = note.get(field)
    if isinstance(value, (int, float)) and value > 0:
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    return None


def _year_from(group, content):
    for text in (group, _value(content or {}, "venue")):
        match = re.search(r"(20\d{2})", str(text or ""))
        if match:
            return int(match.group(1))
    return None


def _published(note, venue, group=None):
    """Publication date, not submission date.

    pdate is the camera-ready/proceedings date. When it is absent, conferences
    with a known publication month get that month instead of the submission
    cdate; TMLR has no fixed month and falls back to the note timestamps.
    """
    pdate = _timestamp(note, "pdate")
    if pdate is not None:
        return pdate

    if venue.pub_month:
        year = _year_from(group or "", note.get("content") or {})
        if year:
            return datetime(year, venue.pub_month, 1, tzinfo=timezone.utc)

    for field in ("tcdate", "cdate", "mdate"):
        value = _timestamp(note, field)
        if value is not None:
            return value
    return None


def _paper_from_note(note, venue, group=None):
    content = note.get("content") or {}
    title = clean_text(_value(content, "title") or "")
    abstract = clean_text(_value(content, "abstract") or "")
    if not title or len(abstract) < 80:
        return None

    authors = _value(content, "authors") or []
    if not isinstance(authors, list):
        authors = [str(authors)]
    authors = [clean_text(a) for a in authors if a]

    note_id = note.get("id") or note.get("forum") or ""
    if not note_id:
        return None

    return Paper(
        id=note_id,
        title=title,
        abstract=abstract[:MAX_ABSTRACT_CHARS],
        authors=authors,
        published=_published(note, venue, group),
        url=f"https://openreview.net/forum?id={note_id}",
        pdf_url=f"https://openreview.net/pdf?id={note_id}",
        source="openreview",
        venue_key=venue.key,
        venue_label=venue.label,
        venue_tier=venue.tier,
        venue_kind=venue.kind,
    )


def discover_openreview(venue, query, months, limit=PAGE_LIMIT):
    if not venue.openreview:
        return []

    papers = []
    seen = set()
    cutoff = months_ago_date(months)

    for group in _groups(venue.openreview, months):
        notes = _list_group(group)
        if notes is not None:
            # The listing ignores the query, so the second query would only
            # re-parse the same accepted notes.
            if group in _listed_groups:
                continue
            _listed_groups.add(group)
        else:
            try:
                notes = _search_group(group, query)
            except ChallengeRequired as exc:
                print(f"  [openreview] {venue.label} {group} blocked: {exc}")
                continue
            except Exception as exc:
                print(f"  [openreview] {venue.label} {group} failed: {exc}")
                continue

        for note in notes:
            if not _is_accepted(note, group):
                continue
            paper = _paper_from_note(note, venue, group)
            if paper is None:
                continue
            if paper.published and paper.published.date() < cutoff:
                continue
            if paper.id in seen:
                continue
            seen.add(paper.id)
            papers.append(paper)
        time.sleep(POLITE_DELAY_SECONDS)

    return papers
