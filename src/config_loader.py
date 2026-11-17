import os
from dataclasses import dataclass, field

import yaml
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY_PATH = os.path.join(PROJECT_ROOT, "data", "history.json")
VENUE_CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "venues.yaml")
VENUE_IDS_PATH = os.path.join(PROJECT_ROOT, "data", "venue_ids.json")
HEALTH_PATH = os.path.join(PROJECT_ROOT, "data", "domain_health.json")
RUN_REPORT_PATH = os.path.join(PROJECT_ROOT, "data", "last_run.txt")

MAX_ABSTRACT_CHARS = 3000
HISTORY_MAX_AGE_DAYS = 730

# Only papers published inside this window are considered.
VENUE_WINDOW_MONTHS = 24
# Papers newer than this get full recency credit before the score starts decaying.
RECENCY_FULL_CREDIT_MONTHS = 9

# Candidates pulled per venue, split across a date-sorted and a citation-sorted query.
PER_VENUE_DATE = 30
PER_VENUE_CITED = 30

# A domain that keeps coming back empty goes on cooldown instead of winning the
# deficit race every day. The cooldown lengthens with consecutive failures.
EMPTY_DOMAIN_COOLDOWN_DAYS = 3
EMPTY_DOMAIN_MAX_STREAK = 4

CITATIONS_ENABLED = os.environ.get("CITATIONS_ENABLED", "true").lower() in ("1", "true", "yes")

# Compressed on purpose: a tier-3 workshop paper that is reproducible should be
# able to beat a tier-1 paper that is not. That is the whole point of this digest.
TIER_SCORES = {1: 3.0, 2: 2.4, 3: 2.0}


@dataclass
class Venue:
    key: str
    label: str
    full: str
    kind: str = "conference"
    tier: int = 2
    openalex: str = ""
    openalex_search: str = ""
    s2: list = field(default_factory=list)
    openreview: str = ""
    # Month (1-12) when the proceedings are normally published. Used only when
    # OpenReview gives us no pdate; 0 means "no fixed month" (e.g. TMLR).
    pub_month: int = 0

    @property
    def tier_score(self):
        return TIER_SCORES.get(self.tier, 1.0)


@dataclass
class Domain:
    name: str
    weight: float = 1.0
    queries: list = field(default_factory=list)
    venues: list = field(default_factory=list)
    keywords: list = field(default_factory=list)

    @property
    def query(self):
        return self.queries[0] if self.queries else self.name


@dataclass
class User:
    name: str
    email: str
    focus: str = ""
    domains: list = field(default_factory=list)


def load_venues(path=None):
    path = path or VENUE_CONFIG_PATH
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    venues = {}
    for key, raw in (cfg.get("venues") or {}).items():
        raw = raw or {}
        venues[key] = Venue(
            key=key,
            label=raw.get("label", key),
            full=raw.get("full", raw.get("label", key)),
            kind=raw.get("kind", "conference"),
            tier=int(raw.get("tier", 2)),
            openalex=(raw.get("openalex") or "").strip(),
            openalex_search=(raw.get("openalex_search") or "").strip(),
            s2=[s for s in (raw.get("s2") or []) if s],
            openreview=(raw.get("openreview") or "").strip(),
            pub_month=int(raw.get("pub_month") or 0),
        )
    return venues


def _parse_domain(raw, venues):
    keys = list(raw.get("venues", []))
    resolved = []
    for key in keys:
        venue = venues.get(key)
        if venue is None:
            raise KeyError(f"domain '{raw.get('name')}' references unknown venue '{key}'")
        resolved.append(venue)
    queries = raw.get("queries") or ([raw["query"]] if raw.get("query") else [raw.get("name", "")])
    return Domain(
        name=raw.get("name", "General"),
        weight=float(raw.get("weight", 1.0)),
        queries=[q for q in queries if q],
        venues=resolved,
        keywords=[k.lower() for k in raw.get("keywords", [])],
    )


def load_users(path=None):
    path = path or os.path.join(PROJECT_ROOT, "config", "users.yaml")
    venues = load_venues()
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    users = []
    for raw in cfg.get("users", []):
        users.append(
            User(
                name=raw.get("name", raw["email"]),
                email=raw["email"],
                focus=raw.get("focus", ""),
                domains=[_parse_domain(d, venues) for d in raw.get("domains", [])],
            )
        )
    return users


def env(key, default=None, required=False):
    value = os.environ.get(key)
    if value is None or not value.strip():
        value = default
    if required and not value:
        raise RuntimeError(f"Missing required environment variable: {key}")
    return value
