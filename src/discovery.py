import math
import re
import time
from datetime import datetime, timezone

from .config_loader import (
    PER_VENUE_CITED,
    PER_VENUE_DATE,
    RECENCY_FULL_CREDIT_MONTHS,
    TIER_SCORES,
    VENUE_WINDOW_MONTHS,
)
from .feedback import genre_bonus, venue_bonus
from .sources import discover_openalex, discover_openreview, search_venue
from .sources.openalex import source_ready

# Ranking. There is deliberately no composite "actionability" score: the three
# signals that mattered are kept as separate, readable terms.
GENRE_POINTS = {
    "dataset": 1.4,
    "evaluation": 1.2,
    "application": 1.0,
    "method": 0.6,
    "survey": -0.6,
    "theory": -1.0,
}
DATASET_MENTION_POINTS = 0.4
THEORY_ONLY_PENALTY = -0.8
THEORY_ONLY_MIN_HITS = 2
RELEVANCE_WEIGHT = 0.4
RELEVANCE_CAP = 4.0
CITATION_WEIGHT = 1.5
CITATION_SATURATION_LOG10 = 2.0
RECENCY_WEIGHT = 1.5

# When citation data is unavailable, the other positive terms are rescaled so a
# paper is not punished for a missing signal. Penalties stay absolute.
MAX_VENUE_SCORE = max(TIER_SCORES.values())
MAX_GENRE_SCORE = max(GENRE_POINTS.values())
FULL_POSITIVE_SCORE = (
    MAX_VENUE_SCORE
    + MAX_GENRE_SCORE
    + DATASET_MENTION_POINTS
    + RELEVANCE_CAP * RELEVANCE_WEIGHT
    + RECENCY_WEIGHT
    + CITATION_WEIGHT
)
CITATION_MISSING_SCALE = FULL_POSITIVE_SCORE / (FULL_POSITIVE_SCORE - CITATION_WEIGHT)

S2_REQUEST_SPACING_SECONDS = 2.0
S2_DEADLINE_SECONDS = 60
# Total wall-clock allowance for Semantic Scholar across one domain. Five S2
# venues with retries would otherwise dominate the cron run.
S2_TOTAL_BUDGET_SECONDS = 180

CODE_MARKERS = re.compile(
    r"github\.com/|gitlab\.com/|huggingface\.co/|open-?source|we release|"
    r"publicly available|code is available|code and data",
    re.I,
)
CODE_URL_PATTERN = re.compile(
    r"https?://(?:github\.com|gitlab\.com|huggingface\.co)/[^\s,;)\]]+", re.I
)

EMPIRICAL_MARKERS = (
    "we propose",
    "we introduce",
    "we present",
    "we evaluate",
    "we demonstrate",
    "we show",
    "experiments",
    "outperforms",
    "benchmark",
    "achieves",
    "improves",
)
THEORY_MARKERS = (
    "we prove",
    "theorem",
    "lemma",
    "corollary",
    "proof",
    "asymptotic",
    "convergence guarantee",
    "upper bound",
    "lower bound",
)
DATA_MARKERS = ("dataset", "benchmark", "corpus", "test set", "data set")

GENRE_MARKERS = {
    "dataset": (
        "we release",
        "we introduce a dataset",
        "new dataset",
        "dataset of",
        "benchmark suite",
        "corpus of",
        "annotated dataset",
        "data collection",
        "we contribute a",
        "challenge dataset",
    ),
    "evaluation": (
        "we benchmark",
        "benchmarking",
        "empirical study",
        "systematic evaluation",
        "re-evaluat",
        "comparison of",
        "diagnostic accuracy",
        "ablation study",
    ),
    "application": (
        "clinical",
        "patient",
        "cohort",
        "hospital",
        "deployed",
        "deployment",
        "case study",
        "screening",
        "diagnosis",
    ),
    "theory": (
        "we prove",
        "theorem",
        "lemma",
        "corollary",
        "convergence rate",
        "regret bound",
        "probably approximately correct",
    ),
    "survey": ("survey", "systematic review", "literature review", "a review of"),
}
GENRE_ORDER = ["dataset", "evaluation", "application", "theory", "survey"]

# Relevance vocabulary. A paper no longer has to mention a specific keyword from
# the domain list: the query terms, morphological variants, and a small synonym
# map all count as evidence.
# Relevance vocabulary. A paper no longer has to mention a specific keyword from
# the domain list: the query terms, morphological variants, and these concept
# groups all count as evidence. Triggers are matched as whole phrases, so
# "graph neural" cannot pull in neuroscience terms.
SYNONYM_GROUPS = (
    (("llm", "large language model", "language model"),
     ("foundation model", "gpt", "transformer", "instruction tuning", "prompt",
      "in-context learning", "fine-tuning", "tokenization", "decoder-only")),
    (("evaluation", "benchmark", "benchmarking"),
     ("leaderboard", "test suite", "held-out", "contamination", "metric",
      "ablation", "reproducibility", "error analysis")),
    (("reasoning", "chain-of-thought", "chain of thought"),
     ("multi-step", "logical deduction", "math word problem", "verifier",
      "test-time compute", "self-consistency", "planning")),
    (("hallucination", "factuality", "faithfulness"),
     ("groundedness", "attribution", "citation", "truthfulness", "fabrication",
      "evidence support")),
    (("alignment", "safety", "jailbreak", "guardrail"),
     ("preference optimization", "rlhf", "dpo", "red teaming", "harmful",
      "refusal", "adversarial prompt", "prompt injection", "harmlessness")),
    (("calibration", "uncertainty", "confidence"),
     ("selective prediction", "abstention", "epistemic", "conformal",
      "predictive uncertainty", "risk control")),
    (("interpretability", "explainability", "mechanistic", "probing"),
     ("attribution", "saliency", "sparse autoencoder", "circuit",
      "feature visualization", "concept", "faithfulness", "steering")),
    (("retrieval", "rag", "reranking"),
     ("dense retrieval", "sparse retrieval", "hybrid retrieval", "index",
      "embedding search", "query expansion", "multi-hop", "knowledge base",
      "grounding", "citation")),
    (("agent", "tool use", "tool calling"),
     ("planning", "multi-agent", "orchestration", "function calling", "browser",
      "computer use", "self-correction", "memory", "workflow", "environment")),
    (("data quality", "label noise", "data selection", "annotation"),
     ("deduplication", "synthetic data", "active learning", "weak supervision",
      "long-tail", "imbalance", "curriculum", "provenance", "label error")),
    (("quantization", "pruning", "distillation", "efficient inference"),
     ("quantized", "low-bit", "low bit", "int8", "fp8", "compression", "sparsity",
      "low-rank", "speculative decoding", "kv cache", "flash attention",
      "mixture of experts", "throughput", "latency", "on-device",
      "memory footprint")),
    (("lora", "peft", "parameter-efficient"),
     ("adapter", "low-rank", "fine-tuning", "quantization", "prompt tuning")),
    (("multimodal", "vision-language", "vlm", "document understanding"),
     ("image-text", "ocr", "layout", "table understanding", "chart", "diagram",
      "video understanding", "visual question answering", "grounding",
      "modality", "cross-modal")),
    (("medical", "clinical", "healthcare", "patient"),
     ("diagnosis", "radiology", "pathology", "histopathology", "retinal",
      "fundus", "oct", "eeg", "ecg", "electronic health record", "prognosis",
      "hospital", "cohort", "screening", "biomedical")),
    (("genomic", "genomics", "bioinformatics", "single-cell", "transcriptom"),
     ("gene expression", "rna-seq", "dna", "variant", "epigenomics",
      "proteomics", "multi-omics", "microbiome", "cell type", "batch correction",
      "sequence model")),
    (("molecular", "drug", "ligand", "protein"),
     ("molecule", "binding affinity", "admet", "toxicity", "scaffold", "docking",
      "virtual screening", "retrosynthesis", "materials", "chemistry")),
    (("neural data", "neuroscience", "brain", "eeg", "fmri", "spike"),
     ("neural decoding", "neural encoding", "population activity", "connectome",
      "bci", "meg", "computational neuroscience", "neuron")),
    (("scientific machine learning", "physics-informed", "neural operator",
      "dynamical system"),
     ("pde", "ode", "surrogate", "simulation", "data assimilation",
      "inverse problem", "system identification", "conservation", "chaos",
      "numerical solver")),
    (("time series", "forecasting", "temporal"),
     ("forecast", "prediction", "anomaly detection", "change point",
      "irregular sampling", "imputation", "seasonal", "spatiotemporal",
      "regime", "rolling origin")),
    (("tabular", "structured data"),
     ("table", "column", "feature", "gradient boosting", "decision tree",
      "categorical")),
    (("graph neural", "gnn", "graph learning"),
     ("node classification", "link prediction", "message passing",
      "knowledge graph", "graph transformer", "subgraph", "heterogeneous graph")),
    (("recommender", "recommendation", "collaborative filtering"),
     ("ranking", "personalization", "cold-start", "popularity bias",
      "session-based", "sequential recommendation", "user modeling")),
    (("speech", "audio", "asr"),
     ("acoustic", "spoken", "whisper", "speaker", "diarization",
      "speech synthesis", "paralinguistic", "music", "source separation",
      "enhancement", "tts")),
    (("robot", "robotic", "embodied", "manipulation"),
     ("grasping", "navigation", "imitation learning", "sim-to-real",
      "vision-language-action", "planning", "control", "locomotion")),
    (("software engineering", "code generation", "program repair", "repository"),
     ("bug", "debugging", "test generation", "static analysis", "code review",
      "vulnerability", "program synthesis", "patch", "compiler")),
    (("adversarial", "poisoning", "backdoor", "privacy", "watermark"),
     ("membership inference", "model extraction", "differential privacy",
      "federated", "attack", "defense", "jailbreak", "prompt injection",
      "provenance", "fairness", "bias", "audit")),
    (("human-ai", "human-agent", "user study", "interaction"),
     ("trust", "reliance", "explanation", "decision support", "usability",
      "participant", "survey", "interface", "oversight", "delegation")),
    (("financial", "market", "risk", "fraud"),
     ("credit", "portfolio", "trading", "backtesting", "default",
      "econometric", "treatment effect", "causal inference")),
    (("education", "tutoring", "assessment", "student"),
     ("learning analytics", "feedback", "grading", "curriculum", "classroom",
      "knowledge tracing")),
    (("remote sensing", "satellite", "geospatial"),
     ("aerial", "land cover", "hyperspectral", "multispectral",
      "change detection", "gis", "earth observation", "crop")),
    (("climate", "weather", "environmental"),
     ("precipitation", "nowcasting", "downscaling", "air quality", "hydrology",
      "ocean", "wildfire", "renewable energy", "earth system")),
)

# Used only to *label* difficulty, never to exclude a paper.
MATH_ADVANCED = (
    "measure theory",
    "riemannian",
    "optimal transport",
    "category theory",
    "hilbert space",
    "manifold",
    "stochastic differential",
    "pac-bayes",
    "information geometry",
    "wasserstein",
    "concentration inequality",
    "lipschitz",
    "non-convex",
    "saddle point",
    "spectral",
    "topolog",
    "variational inference",
    "kernel method",
    "reproducing kernel",
    "fenchel",
    "eigenvalue",
    "tensor decomposition",
    "semi-definite",
)
MATH_MEDIUM = (
    "gradient",
    "convex",
    "bayesian",
    "posterior",
    "likelihood",
    "divergence",
    "attention",
    "transformer",
    "diffusion",
    "contrastive",
    "embedding",
    "regularization",
    "lagrangian",
    "jacobian",
    "hessian",
    "markov",
    "gaussian process",
    "state space",
    "kl divergence",
    "mutual information",
)

_TERM_CACHE = {}


def _count(markers, text):
    return sum(1 for marker in markers if marker in text)


def _variants(term):
    out = {term}
    if "-" in term:
        out.add(term.replace("-", " "))
    if " " in term:
        out.add(term.replace(" ", "-"))
    out.add(term[:-1] if term.endswith("s") else term + "s")
    return out


_PHRASE_CACHE = {}


def _contains_phrase(haystack, needle):
    if not needle:
        return False
    pattern = _PHRASE_CACHE.get(needle)
    if pattern is None:
        pattern = re.compile(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])")
        _PHRASE_CACHE[needle] = pattern
    return pattern.search(haystack) is not None


def _term_in(term, text):
    """Short acronyms need word boundaries; longer terms can be substrings."""
    if len(term) <= 4:
        return _contains_phrase(text, term)
    return term in text


def domain_terms(domain):
    """All evidence that counts as relevant, not just the curated keywords."""
    cached = _TERM_CACHE.get(domain.name)
    if cached is not None:
        return cached
    base = set(domain.keywords) | {q.lower() for q in domain.queries}
    expanded = set()
    for term in base:
        expanded.add(term)
        expanded |= _variants(term)
        for triggers, alternatives in SYNONYM_GROUPS:
            if any(_contains_phrase(term, trigger) for trigger in triggers):
                for alternative in alternatives:
                    expanded.add(alternative)
                    expanded |= _variants(alternative)
    _TERM_CACHE[domain.name] = expanded
    return expanded


def relevance_score(paper, domain):
    """Lexical relevance in [0, inf). Any single hit is enough to keep the paper."""
    title = (paper.title or "").lower()
    text = f"{paper.title} {paper.abstract}".lower()
    score = 0
    for term in domain_terms(domain):
        if _term_in(term, title):
            score += 3
        elif _term_in(term, text):
            score += 1
    return score


def classify_genre(paper):
    title = (paper.title or "").lower()
    text = f"{paper.title} {paper.abstract}".lower()
    scores = {}
    for genre, markers in GENRE_MARKERS.items():
        score = sum(text.count(marker) for marker in markers)
        score += 2 * sum(1 for marker in markers if marker in title)
        scores[genre] = score
    best = max(scores.values())
    if best <= 0:
        return "method"
    for genre in GENRE_ORDER:
        if scores.get(genre) == best:
            return genre
    return "method"


def annotate(paper):
    """Fill the readability fields. Cheap, abstract-only, no LLM."""
    text = f"{paper.title} {paper.abstract}".lower()

    paper.has_code = bool(CODE_MARKERS.search(f"{paper.title} {paper.abstract}"))
    url_match = CODE_URL_PATTERN.search(paper.abstract)
    paper.code_url = url_match.group(0).rstrip(".") if url_match else ""

    paper.genre = classify_genre(paper)

    advanced = [term for term in MATH_ADVANCED if term in text]
    medium = [term for term in MATH_MEDIUM if term in text]

    difficulty = 1
    if len(medium) >= 1:
        difficulty = 2
    if len(medium) >= 3:
        difficulty = 3
    if len(advanced) >= 1:
        difficulty = max(difficulty, 3)
    if len(advanced) >= 2:
        difficulty = 4
    if len(advanced) >= 3:
        difficulty = 5
    paper.difficulty = difficulty

    terms = []
    for term in advanced + medium:
        if term not in terms:
            terms.append(term)
    paper.math_terms = terms[:5]
    paper.is_survey = paper.genre == "survey"
    return paper


def is_theory_only(paper):
    text = f"{paper.title} {paper.abstract}".lower()
    return (
        _count(THEORY_MARKERS, text) >= THEORY_ONLY_MIN_HITS
        and _count(EMPIRICAL_MARKERS, text) == 0
    )


def _age_in_months(paper, now):
    if paper.published is None:
        return VENUE_WINDOW_MONTHS
    return max((now - paper.published).total_seconds() / (86400 * 30.44), 0.0)


def recency_score(paper, now):
    age = _age_in_months(paper, now)
    if age <= RECENCY_FULL_CREDIT_MONTHS:
        return 1.0
    span = max(VENUE_WINDOW_MONTHS - RECENCY_FULL_CREDIT_MONTHS, 1)
    return max(0.0, 1.0 - (age - RECENCY_FULL_CREDIT_MONTHS) / span)


def _median(values):
    ordered = sorted(values)
    if not ordered:
        return CITATION_WEIGHT * 0.5
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def score_paper(paper, domain, now=None, imputed_citation=None):
    now = now or datetime.now(timezone.utc)
    text = f"{paper.title} {paper.abstract}".lower()
    relevance = relevance_score(paper, domain)

    parts = {
        "venue": round(
            max(0.0, paper.venue_tier_score + venue_bonus(paper.venue_key)), 2
        ),
        "genre": round(
            GENRE_POINTS.get(paper.genre, 0.0) + genre_bonus(paper.genre), 2
        ),
        "dataset": DATASET_MENTION_POINTS if any(m in text for m in DATA_MARKERS) else 0.0,
        "theory": THEORY_ONLY_PENALTY if is_theory_only(paper) else 0.0,
        "relevance": round(min(relevance, RELEVANCE_CAP) * RELEVANCE_WEIGHT, 2),
        "recency": round(recency_score(paper, now) * RECENCY_WEIGHT, 2),
    }

    if paper.citations_known:
        citation_score = min(
            math.log10(paper.citations + 1) / CITATION_SATURATION_LOG10, 1.0
        )
        parts["citation"] = round(citation_score * CITATION_WEIGHT, 2)
        score = sum(parts.values())
    else:
        # Missing citation data is not evidence of zero impact. Final ranking
        # imputes the median observed citation term (see rank_papers); direct
        # calls with no imputation fall back to renormalising the score.
        parts["citation"] = None
        if imputed_citation is not None:
            score = sum(
                value for key, value in parts.items() if key != "citation"
            ) + imputed_citation
        else:
            positive = (
                parts["venue"]
                + max(parts["genre"], 0.0)
                + parts["dataset"]
                + parts["relevance"]
                + parts["recency"]
            )
            negative = min(parts["genre"], 0.0) + parts["theory"]
            score = positive * CITATION_MISSING_SCALE + negative

    paper.score_parts = parts
    paper.score = round(score, 2)
    return paper.score


def _merge(existing, incoming):
    """Keep the stronger record when the same paper arrives from two venues."""
    winner = existing
    if incoming.venue_tier and (not existing.venue_tier or incoming.venue_tier < existing.venue_tier):
        winner = incoming
    winner.citations = max(existing.citations, incoming.citations)
    winner.citations_known = existing.citations_known or incoming.citations_known
    winner.influential_citations = max(
        existing.influential_citations, incoming.influential_citations
    )
    winner.has_code = existing.has_code or incoming.has_code
    winner.code_url = existing.code_url or incoming.code_url
    return winner


def _venue_source(venue):
    if venue.openreview:
        return f"openreview:{venue.openreview}"
    if venue.openalex:
        return f"openalex:{venue.openalex}"
    if venue.openalex_search:
        return f"openalex-search:{venue.openalex_search}"
    if venue.s2:
        return "s2:" + ",".join(venue.s2)
    return "no source"


def discover_domain(domain, months=VENUE_WINDOW_MONTHS, diagnostics=None):
    """Pull every allowlisted venue for one domain and keep relevant papers."""
    collected = {}
    queries = domain.queries or [domain.name]
    skipped = []
    per_date = max(12, PER_VENUE_DATE // len(queries))
    per_cited = max(12, PER_VENUE_CITED // len(queries))
    s2_deadline = time.time() + S2_TOTAL_BUDGET_SECONDS

    for venue in domain.venues:
        if not venue.openalex and not venue.openalex_search and not venue.s2 and not venue.openreview:
            print(f"  [venue] {venue.label} has no source configured, skipping")
            continue
        if (
            venue.openalex_search
            and not venue.s2
            and not venue.openreview
            and not source_ready(venue)
        ):
            skipped.append(venue.label)
            continue

        found = []
        # OpenReview and Semantic Scholar are the slow sources; two queries each.
        limited_queries = queries[:2]
        for query in queries:
            if venue.openreview and query in limited_queries:
                found.extend(
                    discover_openreview(venue, query, months=months)
                )
            elif venue.openreview:
                continue
            elif venue.openalex or venue.openalex_search:
                found.extend(
                    discover_openalex(
                        venue,
                        query,
                        months=months,
                        per_page_date=per_date,
                        per_page_cited=per_cited,
                    )
                )
            elif venue.s2 and query in limited_queries:
                remaining = s2_deadline - time.time()
                if remaining <= 10:
                    print(f"  [s2] time budget spent, skipping {venue.label}")
                    break
                found.extend(
                    search_venue(
                        venue,
                        query,
                        months=months,
                        limit=per_cited + per_date,
                        deadline_seconds=min(S2_DEADLINE_SECONDS, remaining),
                    )
                )
                time.sleep(S2_REQUEST_SPACING_SECONDS)

        kept = 0
        for paper in found:
            annotate(paper)
            # Soft gate: any evidence from the expanded vocabulary keeps the paper.
            # It no longer hinges on one specific curated keyword.
            if relevance_score(paper, domain) <= 0:
                continue
            key = paper.dedupe_key
            if key in collected:
                collected[key] = _merge(collected[key], paper)
            else:
                collected[key] = paper
            kept += 1
        if kept == 0:
            detail = (
                f"0 relevant of {len(found)}"
                if found
                else "source returned 0 candidates"
            )
            message = (
                f"{venue.label} ({venue.key}) "
                f"[{_venue_source(venue)}]: {detail}"
            )
            print(f"  [venue] WARNING {message}")
            if diagnostics is not None and message not in diagnostics:
                diagnostics.append(message)
        else:
            print(f"  [venue] {venue.label}: {kept} relevant of {len(found)}")

    if skipped:
        print(
            f"  [venue] {len(skipped)} skipped (no OpenAlex id): "
            f"{', '.join(skipped[:8])}{'...' if len(skipped) > 8 else ''}\n"
            f"  [venue] run `python -m src.audit_venues` once to resolve them"
        )

    return list(collected.values())


def rank_papers(papers, domain, now=None):
    now = now or datetime.now(timezone.utc)
    # A missing citation count should be neutral, not a shortcut to the maximum.
    # Impute the median citation term observed in this candidate pool.
    known_citation_scores = [
        min(math.log10(paper.citations + 1) / CITATION_SATURATION_LOG10, 1.0)
        * CITATION_WEIGHT
        for paper in papers
        if paper.citations_known
    ]
    imputed_citation = _median(known_citation_scores)

    winners = {}
    for paper in papers:
        key = paper.dedupe_key
        score = score_paper(
            paper, domain, now, imputed_citation=imputed_citation
        )
        existing = winners.get(key)
        if existing is None or score > existing.score:
            winners[key] = paper
    ranked = sorted(
        winners.values(),
        key=lambda p: (
            p.score,
            p.published or datetime.min.replace(tzinfo=timezone.utc),
            p.citations,
        ),
        reverse=True,
    )
    return [(paper, paper.score, domain.name) for paper in ranked]


def format_ranking(ranked, limit=10):
    lines = []
    for index, (paper, score, _) in enumerate(ranked[:limit], 1):
        parts = " ".join(
            f"{k}={v}" for k, v in paper.score_parts.items() if v is not None
        )
        if not paper.citations_known:
            parts += " citation=n/a"
        citations = paper.citations if paper.citations_known else "n/a"
        lines.append(
            f"{index}. [{score:>5}] {paper.venue_label} {paper.year or ''} | "
            f"{paper.genre} | diff={paper.difficulty}/5 | cit={citations} | "
            f"code={'y' if paper.has_code else 'n'} | {paper.title[:70]}"
        )
        lines.append(f"     {parts}")
    return "\n".join(lines)
