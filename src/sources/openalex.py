"""OpenAlex discovery.

OpenAlex is the backbone for every venue that has a real publisher behind it
(ACM, IEEE, ACL Anthology, Elsevier, Springer, Nature). It does not index
OpenReview, so ICLR / ICML come from Semantic Scholar instead -- see scholar.py.

Venue matching is done on the stable OpenAlex source id, never on the venue
display name: searching sources for "Pattern Recognition" puts CVPR first.

Authentication: OpenAlex now puts keyless requests on a daily budget shared by
everyone on the same IP. A free key removes that contention, so OPENALEX_API_KEY
is supported and recommended.
"""

import json
import os
import re
import time

import requests

from ..config_loader import MAX_ABSTRACT_CHARS, VENUE_IDS_PATH, env
from .base import Paper, months_ago_date, parse_date
from .http import clean_text

WORKS_URL = "https://api.openalex.org/works"
SOURCES_URL = "https://api.openalex.org/sources"
USER_AGENT = "research-digest-agent/1.0"
SELECT = (
    "id,doi,title,publication_date,primary_location,locations,authorships,"
    "cited_by_count,abstract_inverted_index,open_access,best_oa_location,is_retracted"
)
POLITE_DELAY_SECONDS = 0.25
MAX_ATTEMPTS = 4
RETRYABLE = (429, 500, 502, 503, 504)

_budget_exhausted = False
_resolved_ids = None


class BudgetExhausted(RuntimeError):
    pass


def budget_exhausted():
    return _budget_exhausted


def _mailto():
    return (
        env("OPENALEX_MAILTO")
        or env("GMAIL_ADDRESS")
        or "research-digest-agent@users.noreply.github.com"
    )


def _get_json(url, params):
    global _budget_exhausted
    if _budget_exhausted:
        raise BudgetExhausted("OpenAlex daily budget already exhausted this run")

    params = dict(params)
    params["mailto"] = _mailto()
    api_key = env("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key

    last_error = None
    for attempt in range(MAX_ATTEMPTS):
        resp = requests.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=60)
        if resp.status_code == 200:
            return resp.json()

        body = resp.text[:600]
        if "Insufficient budget" in body or "budget is used up" in body:
            already = _budget_exhausted
            _budget_exhausted = True
            if api_key:
                detail = (
                    "OpenAlex daily budget exhausted for OPENALEX_API_KEY; "
                    "skipping remaining OpenAlex venues."
                )
            else:
                detail = (
                    "OpenAlex keyless daily budget exhausted for this IP; "
                    "skipping remaining OpenAlex venues. Set OPENALEX_API_KEY (free) to fix."
                )
            if not already:
                print(f"  [openalex] {detail}")
            raise BudgetExhausted(detail)

        if resp.status_code in RETRYABLE:
            last_error = RuntimeError(f"HTTP {resp.status_code}: {body[:120]}")
            if attempt < MAX_ATTEMPTS - 1:
                retry_after = resp.headers.get("Retry-After")
                wait = int(retry_after) if (retry_after or "").isdigit() else min(2**attempt, 8)
                time.sleep(min(wait, 20))
            continue

        raise RuntimeError(f"OpenAlex HTTP {resp.status_code}: {body[:200]}")
    raise RuntimeError(f"OpenAlex request failed after {MAX_ATTEMPTS} attempts: {last_error}")


# ---------------------------------------------------------------- source ids


def _norm(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _load_cache():
    global _resolved_ids
    if _resolved_ids is not None:
        return _resolved_ids
    try:
        with open(VENUE_IDS_PATH, "r", encoding="utf-8") as f:
            _resolved_ids = json.load(f)
    except (OSError, ValueError):
        _resolved_ids = {}
    return _resolved_ids


def _save_cache():
    if _resolved_ids is None:
        return
    try:
        os.makedirs(os.path.dirname(VENUE_IDS_PATH), exist_ok=True)
        with open(VENUE_IDS_PATH, "w", encoding="utf-8") as f:
            json.dump(_resolved_ids, f, indent=2, sort_keys=True)
    except OSError as exc:
        print(f"  [openalex] could not cache venue ids: {exc}")


def source_ready(venue):
    """True when this venue has a usable OpenAlex id (pinned or cached)."""
    if venue.openalex:
        return True
    return bool(_load_cache().get(venue.key, {}).get("id"))


def resolve_source_id(venue, allow_network=False):
    """Return a pinned or cached OpenAlex source id.

    Network resolution only happens in the audit tool (`python -m src.audit_venues`).
    The daily run reads the cache and skips unknown venues, so an unresolved venue
    can never cost a request per run -- let alone 145 of them.

    Only an exact (normalised) match on the venue's `full` name is accepted when
    resolving. A fuzzy match is how you silently ingest CVPR instead of Pattern
    Recognition.
    """
    if venue.openalex:
        return venue.openalex

    cache = _load_cache()
    if venue.key in cache:
        return cache[venue.key].get("id") or ""

    if not allow_network or not venue.openalex_search:
        return ""

    try:
        payload = _get_json(
            SOURCES_URL, {"search": venue.openalex_search, "per-page": 25}
        )
    except Exception as exc:
        print(f"  [openalex] could not resolve {venue.label}: {exc}")
        return ""

    target = _norm(venue.full)
    for row in payload.get("results") or []:
        if _norm(row.get("display_name")) != target:
            continue
        source_id = (row.get("id") or "").rsplit("/", 1)[-1]
        if not source_id:
            continue
        _resolved_ids[venue.key] = {"id": source_id, "name": row.get("display_name")}
        _save_cache()
        print(f"  [openalex] resolved {venue.label} -> {source_id} ({row.get('display_name')})")
        return source_id

    return ""


# ---------------------------------------------------------------- parsing


def reconstruct_abstract(inverted_index):
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the sentence."""
    if not inverted_index:
        return ""
    placed = []
    for word, positions in inverted_index.items():
        for position in positions:
            placed.append((position, word))
    placed.sort(key=lambda pair: pair[0])
    return clean_text(" ".join(word for _, word in placed))


def _normalise_doi(doi):
    if not doi:
        return ""
    return doi.replace("https://doi.org/", "").replace("http://doi.org/", "").strip()


def _is_preprint(name_and_type):
    name, kind = name_and_type
    lowered = (name or "").lower()
    return "arxiv" in lowered or "biorxiv" in lowered or kind == "repository"


def _paper_from_work(work, venue):
    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    title = clean_text(work.get("title") or "")
    if not title or len(abstract) < 80:
        return None

    doi = _normalise_doi(work.get("doi"))
    primary = work.get("primary_location") or {}
    oa = work.get("open_access") or {}
    best_oa = work.get("best_oa_location") or {}

    # Prefer a published landing page over the arXiv copy when both exist.
    published_locations = [
        loc
        for loc in (work.get("locations") or [])
        if loc
        and not _is_preprint(
            ((loc.get("source") or {}).get("display_name"), (loc.get("source") or {}).get("type"))
        )
    ]
    landing = ""
    if published_locations:
        landing = published_locations[0].get("landing_page_url") or ""
    landing = landing or primary.get("landing_page_url") or best_oa.get("landing_page_url") or ""

    pdf_url = primary.get("pdf_url") or best_oa.get("pdf_url") or ""
    if not pdf_url and oa.get("is_oa") and (oa.get("oa_url") or "").lower().endswith(".pdf"):
        pdf_url = oa["oa_url"]

    authors = [
        clean_text(((a.get("author") or {}).get("display_name") or ""))
        for a in work.get("authorships") or []
    ]
    authors = [a for a in authors if a]

    openalex_id = (work.get("id") or "").rsplit("/", 1)[-1]

    return Paper(
        id=doi or openalex_id,
        title=title,
        abstract=abstract[:MAX_ABSTRACT_CHARS],
        authors=authors,
        published=parse_date(work.get("publication_date")),
        url=f"https://doi.org/{doi}" if doi else landing,
        pdf_url=pdf_url,
        source="openalex",
        doi=doi,
        citations=int(work.get("cited_by_count") or 0),
        citations_known=True,
        venue_key=venue.key,
        venue_label=venue.label,
        venue_tier=venue.tier,
        venue_kind=venue.kind,
    )


def _fetch(source_id, query, months, sort, per_page, field):
    return _get_json(
        WORKS_URL,
        {
            "search": query,
            "filter": (
                f"{field}:{source_id},"
                f"from_publication_date:{months_ago_date(months).isoformat()},"
                "is_retracted:false"
            ),
            "sort": sort,
            "per-page": per_page,
            "select": SELECT,
        },
    ).get("results") or []


def discover_openalex(venue, query, months, per_page_date, per_page_cited):
    """Recent + most-cited work for one allowlisted venue."""
    if _budget_exhausted:
        return []
    source_id = resolve_source_id(venue)
    if not source_id:
        return []

    papers = []
    seen = set()
    # Two orderings on purpose: date-only misses impact, citations-only misses
    # the frontier, and a single OR'd query would return whichever proceedings
    # happened to be published most recently.
    field = "primary_location.source.id"
    for sort, per_page in (
        ("publication_date:desc", per_page_date),
        ("cited_by_count:desc", per_page_cited),
    ):
        if per_page <= 0:
            continue
        try:
            works = _fetch(source_id, query, months, sort, per_page, field)
        except BudgetExhausted:
            return papers
        except Exception as exc:
            print(f"  [openalex] {venue.label} {sort} failed: {exc}")
            continue

        # Some venues (e.g. SIAM SDM) never appear as anyone's primary location;
        # fall back to any location once, before giving up on the venue.
        if not works and field == "primary_location.source.id":
            field = "locations.source.id"
            try:
                works = _fetch(source_id, query, months, sort, per_page, field)
            except BudgetExhausted:
                return papers
            except Exception as exc:
                print(f"  [openalex] {venue.label} {sort} (any location) failed: {exc}")

        for work in works:
            paper = _paper_from_work(work, venue)
            if paper is None or paper.dedupe_key in seen:
                continue
            seen.add(paper.dedupe_key)
            papers.append(paper)
        time.sleep(POLITE_DELAY_SECONDS)

    return papers
