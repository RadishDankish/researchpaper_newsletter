import re
import time
from datetime import datetime, timezone

from ..config_loader import env
from .base import Paper, months_ago_date
from .http import request_json

BATCH_URL = "https://api.semanticscholar.org/graph/v1/paper/batch"
SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
MATCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search/match"
FIELDS = "citationCount,influentialCitationCount"
MATCH_FIELDS = "title,year,citationCount,influentialCitationCount,externalIds"
MATCH_SPACING_SECONDS = 1.1
MATCH_MAX_ATTEMPTS = 3
SEARCH_FIELDS = (
    "title,abstract,year,publicationDate,citationCount,influentialCitationCount,"
    "authors,externalIds,openAccessPdf,url,venue,publicationVenue,publicationTypes"
)
BATCH_LIMIT = 500
S2_MAX_ATTEMPTS = 5


def _headers():
    headers = {}
    api_key = env("SEMANTIC_SCHOLAR_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key
    return headers


def has_api_key():
    return bool(env("SEMANTIC_SCHOLAR_API_KEY"))


def fetch_citations(papers, enabled=True):
    if not enabled:
        return 0
    targets = [(p, p.s2_id) for p in papers if p.s2_id]
    if not targets:
        return 0
    enriched = 0
    for start in range(0, len(targets), BATCH_LIMIT):
        chunk = targets[start : start + BATCH_LIMIT]
        payload = {"ids": [s2_id for _, s2_id in chunk]}
        results = request_json(
            BATCH_URL,
            params={"fields": FIELDS},
            json_body=payload,
            headers=_headers(),
            timeout=90,
        )
        if not isinstance(results, list):
            raise RuntimeError(f"Unexpected Semantic Scholar response: {type(results).__name__}")
        for (paper, _), entry in zip(chunk, results):
            if not entry:
                continue
            paper.citations = int(entry.get("citationCount") or 0)
            paper.citations_known = True
            paper.influential_citations = int(entry.get("influentialCitationCount") or 0)
            enriched += 1
    return enriched


def _normalise_title(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _title_matches(query, candidate):
    """Conservative match so a wrong paper cannot donate its citation count."""
    left = _normalise_title(query)
    right = _normalise_title(candidate)
    if not left or not right:
        return False
    if left == right:
        return True
    left_tokens = set(left.split())
    right_tokens = set(right.split())
    if not left_tokens or not right_tokens:
        return False
    overlap = len(left_tokens & right_tokens)
    return overlap / len(left_tokens | right_tokens) >= 0.9


def _match_with_backoff(query, deadline):
    last_error = None
    for attempt in range(MATCH_MAX_ATTEMPTS):
        try:
            return request_json(
                MATCH_URL,
                params={"query": query, "fields": MATCH_FIELDS},
                headers=_headers(),
                timeout=30,
                retries=1,
            )
        except Exception as exc:
            last_error = exc
            # A 404 means Semantic Scholar does not have this title at all;
            # retrying only burns the lookup budget.
            if "404" in str(exc):
                break
            wait = min(4 * (2**attempt), 20)
            if attempt == MATCH_MAX_ATTEMPTS - 1 or time.time() + wait > deadline:
                break
            print(f"    [s2] match busy, retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError(str(last_error))


def enrich_citations_by_title(papers, limit=30, deadline_seconds=90):
    """Fill citations for papers whose DOI/arXiv ids are unavailable.

    OpenReview notes have neither, so the batch endpoint cannot see them. The
    match endpoint takes a title; we cap the work to the strongest candidates.
    """
    targets = [paper for paper in papers if not paper.citations_known][:limit]
    if not targets:
        return 0

    deadline = time.time() + deadline_seconds
    enriched = 0
    for paper in targets:
        if time.time() >= deadline:
            break
        try:
            payload = _match_with_backoff(paper.title, deadline)
        except Exception as exc:
            print(f"  [s2] title match failed for {paper.title[:60]}: {exc}")
            continue

        rows = payload.get("data") if isinstance(payload, dict) else None
        if not rows:
            time.sleep(MATCH_SPACING_SECONDS)
            continue
        row = rows[0]
        if not _title_matches(paper.title, row.get("title")):
            time.sleep(MATCH_SPACING_SECONDS)
            continue
        try:
            matched_year = int(row.get("year"))
        except (TypeError, ValueError):
            matched_year = None
        if paper.year and matched_year and abs(matched_year - paper.year) > 1:
            time.sleep(MATCH_SPACING_SECONDS)
            continue

        paper.citations = int(row.get("citationCount") or 0)
        paper.citations_known = True
        paper.influential_citations = int(row.get("influentialCitationCount") or 0)
        enriched += 1
        time.sleep(MATCH_SPACING_SECONDS)

    return enriched


def _search_with_backoff(params, deadline):
    """Bulk search that tolerates the 429s S2 hands out to unauthenticated callers."""
    last_error = None
    for attempt in range(S2_MAX_ATTEMPTS):
        try:
            return request_json(
                SEARCH_URL, params=params, headers=_headers(), timeout=60, retries=1
            )
        except Exception as exc:
            last_error = exc
            wait = min(5 * (2**attempt), 30)
            if attempt == S2_MAX_ATTEMPTS - 1 or time.time() + wait > deadline:
                break
            print(f"    [s2] busy, retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError(str(last_error))


def search_venue(venue, query, months, limit=60, deadline_seconds=120):
    """Papers at one specific venue.

    Only used for venues OpenAlex does not index (ICLR, ICML, TMLR), where the
    venue string in Semantic Scholar is clean and exact.
    """
    if not venue.s2:
        return []
    deadline = time.time() + deadline_seconds
    year_from = months_ago_date(months).year
    year_to = datetime.now(timezone.utc).year

    for alias in venue.s2:
        params = {
            "query": query,
            "venue": alias,
            "year": f"{year_from}-{year_to}",
            "sort": "citationCount:desc",
            "fields": SEARCH_FIELDS,
            "limit": limit,
        }
        try:
            payload = _search_with_backoff(params, deadline)
        except Exception as exc:
            print(f"  [s2] {venue.label} '{alias}' failed: {exc}")
            continue
        if not isinstance(payload, dict):
            continue
        rows = payload.get("data") or []
        papers = []
        for row in rows:
            paper = Paper.from_semantic_scholar(row)
            if paper is None:
                continue
            paper.venue_key = venue.key
            paper.venue_label = venue.label
            paper.venue_tier = venue.tier
            paper.venue_kind = venue.kind
            paper.source = "semanticscholar"
            papers.append(paper)
        if papers:
            return papers
        # A zero-result alias is usually a wording mismatch; try the next one.
    return []
