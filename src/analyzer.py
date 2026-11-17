import time

import requests

from .config_loader import env

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

PROMPT_TEMPLATE = """You are explaining a peer-reviewed paper to an undergraduate computer-science student.

READER: {focus}
This reader builds applied systems. He is NOT looking for theory, proofs, or new
optimisation bounds. He is looking for things he can actually produce: datasets,
benchmarks, evaluations, and applications of existing methods to new problems.

Read the abstract and respond in Markdown with EXACTLY these three sections, in this
order, with these headings:

## In Plain Terms
What the paper does and how, in 3-4 sentences, assuming a CS undergraduate.

## Where the Gap Is
The opening this leaves for applied work, based ONLY on what the abstract states or
clearly implies. Prefer gaps of the form "not evaluated on X", "no dataset for Y",
"only tested in one setting". End the section with one line making clear this is a
machine-suggested gap that needs a manual novelty check.

## Why It Matters & Future Uses
Why this is worth knowing about, what it enables next, who should care, and the
concrete uses it opens up.

Rules:
- Never invent numbers, results, dataset sizes, or claims not in the abstract.
- Do not restate the abstract verbatim.
- Be concrete. No filler like "this is an important area".
- Keep the whole response under 300 words.

PAPER: {title}
VENUE: {venue} (tier {tier}, {year}) - {citations} citations
DOMAIN: {domain}
PAPER TYPE (detected): {genre}
DIFFICULTY LABEL: {difficulty}/5
CODE RELEASED: {code}
SURVEY: {survey}

ABSTRACT:
{abstract}
"""


def _models():
    return [
        model
        for model in (
            env("OPENROUTER_MODEL_1", "nvidia/nemotron-3-ultra-550b-a55b:free"),
            env("OPENROUTER_MODEL_2", "nvidia/nemotron-3-super-120b-a12b:free"),
            env("OPENROUTER_MODEL_3"),
        )
        if model
    ]


def _call_model(model, prompt):
    api_key = env("OPENROUTER_API_KEY", required=True)
    resp = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a precise research assistant."},
                {"role": "user", "content": prompt},
            ],
            "reasoning": {"enabled": True},
            "temperature": 0.3,
        },
        timeout=180,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"].get("content") or ""


def analyze_paper(paper, domain_name="", focus=""):
    prompt = PROMPT_TEMPLATE.format(
        title=paper.title,
        abstract=paper.abstract,
        venue=paper.venue_label or "unknown venue",
        tier=paper.venue_tier or "?",
        year=paper.year or "?",
        citations=paper.citations if paper.citations_known else "unknown",
        domain=domain_name or "computer science",
        genre=paper.genre or "method",
        difficulty=paper.difficulty or "?",
        code="yes" if paper.has_code else "no code link found in the abstract",
        survey="yes" if paper.is_survey else "no",
        focus=focus or "Undergraduate CS student interested in applied machine learning.",
    )
    last_error = None
    models = _models()
    for index, model in enumerate(models):
        try:
            breakdown = _call_model(model, prompt)
            if breakdown and len(breakdown.strip()) > 150:
                return breakdown, model
            last_error = RuntimeError(f"{model} returned suspiciously short output")
        except Exception as exc:
            last_error = exc
            if index < len(models) - 1:
                time.sleep(5)
    raise RuntimeError(f"All OpenRouter models failed: {last_error}")


def fallback_breakdown(paper):
    authors = ", ".join(paper.authors[:6])
    venue = f"{paper.venue_label} {paper.year or ''}".strip()
    return (
        "## In Plain Terms\nAutomatic AI analysis failed today, so here is the raw abstract.\n\n"
        f"{paper.abstract}\n\n"
        "## Where the Gap Is\nUnavailable today.\n\n"
        "## Why It Matters & Future Uses\n"
        f"{venue} · {authors}\n"
        f"Read the full paper: {paper.url}"
    )
