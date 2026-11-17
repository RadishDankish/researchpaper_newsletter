import calendar
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from ..config_loader import MAX_ABSTRACT_CHARS, TIER_SCORES
from .http import clean_text


def canonical_key(doi, title):
    """The same key for dedupe and history: DOI, else normalised title."""
    if doi:
        return "doi:" + doi.lower()
    slug = re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()
    return "title:" + slug


@dataclass
class Paper:
    id: str
    title: str
    abstract: str
    authors: list = field(default_factory=list)
    published: datetime = None
    url: str = ""
    pdf_url: str = ""
    categories: list = field(default_factory=list)
    primary_category: str = ""
    source: str = "openalex"
    doi: str = ""
    citations: int = 0
    # False means "we have no citation data", not "this paper has zero citations".
    # Ranking must not punish a paper for missing data (see discovery.score_paper).
    citations_known: bool = False
    influential_citations: int = 0
    upvotes: int = 0
    # Venue metadata, filled from config/venues.yaml
    venue_key: str = ""
    venue_label: str = ""
    venue_tier: int = 0
    venue_kind: str = ""
    # Undergrad-readability annotations (see discovery.annotate)
    difficulty: int = 0
    math_terms: list = field(default_factory=list)
    has_code: bool = False
    code_url: str = ""
    is_survey: bool = False
    genre: str = ""
    score: float = 0.0
    score_parts: dict = field(default_factory=dict)

    @property
    def venue_tier_score(self):
        return TIER_SCORES.get(self.venue_tier, 1.0)

    @property
    def s2_id(self):
        if self.doi:
            return f"DOI:{self.doi}"
        if self.source in ("arxiv", "huggingface"):
            return f"arXiv:{re.sub(r'v[0-9]+$', '', self.id)}"
        return ""

    @property
    def dedupe_key(self):
        return canonical_key(self.doi, self.title)

    @property
    def year(self):
        return self.published.year if self.published else None

    @classmethod
    def from_arxiv(cls, result):
        short_id = result.get_short_id()
        return cls(
            id=short_id,
            title=clean_text(result.title),
            abstract=clean_text(result.summary)[:MAX_ABSTRACT_CHARS],
            authors=[a.name for a in result.authors],
            published=result.published,
            url=f"https://arxiv.org/abs/{short_id}",
            pdf_url=result.pdf_url,
            categories=list(result.categories or []),
            primary_category=result.primary_category,
            source="arxiv",
        )

    @classmethod
    def from_semantic_scholar(cls, row):
        external = row.get("externalIds") or {}
        arxiv_id = external.get("ArXiv")
        doi = external.get("DOI") or ""
        abstract = clean_text(row.get("abstract") or "")
        title = clean_text(row.get("title") or "")
        if not title or not abstract:
            return None
        published = parse_date(row.get("publicationDate"), row.get("year"))
        oa = row.get("openAccessPdf") or {}
        return cls(
            id=doi or arxiv_id or row.get("paperId", ""),
            title=title,
            abstract=abstract[:MAX_ABSTRACT_CHARS],
            authors=[clean_text(a.get("name", "")) for a in row.get("authors", []) if a.get("name")],
            published=published,
            url=oa.get("url") or row.get("url") or (f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else ""),
            pdf_url=oa.get("url") or "",
            source="semanticscholar",
            doi=doi,
            citations=int(row.get("citationCount") or 0),
            citations_known=True,
            influential_citations=int(row.get("influentialCitationCount") or 0),
        )

    def __repr__(self):
        return f"Paper({self.id!r}, {self.title!r})"


def parse_date(date_value, year=None):
    if date_value:
        try:
            return datetime.fromisoformat(date_value).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    if year:
        try:
            return datetime(int(year), 1, 1, tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None
    return None


def utc_today():
    return datetime.now(timezone.utc).date()


def months_ago_date(months):
    """Calendar date `months` months before today (UTC)."""
    today = datetime.now(timezone.utc).date()
    index = today.year * 12 + (today.month - 1) - int(months)
    year, month = divmod(index, 12)
    day = min(today.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day)
