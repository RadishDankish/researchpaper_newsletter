# 📄 Research Paper Digest Agent

Three papers a day from **peer-reviewed journals, conferences, or workshops**, selected to be
*applied and reproducible* rather than theoretical, plus five one-line runners-up. The domain
map, venue inventory, and monitoring weights come from
`complete_research_domain_master_list.md`.

Every deep analysis ends with something you could build: extend the dataset, redo the
evaluation, or apply the method to a new problem. 👍/👎 links feed those choices back into
the domain, venue, and genre weights.

## How it works

```
complete_research_domain_master_list.md
        │  tools/build_config.py
        ▼
config/venues.yaml + config/users.yaml
        │
        ▼
weighted domain choice ──► venue-gated discovery ──► rank ──► 3 deep + 5 headlines ──► email
                            OpenAlex + OpenReview + S2              (3 sections each)
        │
        └──► data/history.json (no repeats) · data/venue_ids.json (resolved ids)
                 ▲
                 └── data/feedback.json + feedback_weights.json (👍/👎)
```

## Domains and monitoring weights

24 domains from Part I of the master list, weighted from Part IV. The weights are combined
into one distribution (the two Part IV streams are each worth 50%) and renormalised.

| Domain | Weight | Venues |
|---|---|---|
| LLM Evaluation and Reliability | 20 | 22 |
| RAG and Retrieval | 18 | 15 |
| Agents and Tool Use | 18 | 13 |
| Bioinformatics and Computational Biology | 17 | 11 |
| Scientific ML and Dynamical Systems | 17 | 8 |
| Data-Centric AI | 15 | 17 |
| Medical AI and Healthcare | 15 | 12 |
| Efficient Inference and ML Systems | 12 | 11 |
| Multimodal and Document AI | 12 | 14 |
| Neuroscience and Neural Data | 12 | 7 |
| Time Series and Forecasting | 12 | 13 |
| Drug Discovery and Molecular ML | 10 | 8 |
| Remote Sensing and Geospatial AI | 7 | 8 |
| Climate and Environmental ML | 5 | 3 |
| Industrial AI and Engineering | 5 | 7 |
| Graph ML and Network Science | 4 | 9 |
| AI Security and Trustworthy AI | 4 | 10 |
| Recommender Systems | 3 | 7 |
| Speech and Audio ML | 3 | 5 |
| Robotics and Embodied AI | 3 | 6 |
| Software Engineering AI | 3 | 6 |
| Human-AI Interaction | 2 | 4 |
| Financial and Decision ML | 2 | 6 |
| AI for Education and Science | 2 | 6 |

**Scheduling is by deficit, not by cycle.** Each send picks the domain furthest behind its
target share, so the long-run split follows these weights and self-corrects after a failed
run. Verified over 400 simulated sends: every domain within 0.1% of target.

If a domain yields nothing usable (thin coverage, API trouble), the run falls through to the
next two domains instead of failing.

## Venues

**116 venues: 81 conferences, 33 journals, 2 workshops**, taken from Parts II and III of the
master list.

Venues are matched on **stable OpenAlex source ids**, never on display names — searching
OpenAlex sources for "Pattern Recognition" puts *CVPR* first.

### Three sources

| Venue family | Source | Why |
|---|---|---|
| Publisher proceedings, journals | OpenAlex | Best metadata, abstracts, citations |
| **ICLR, ICML, COLM, TMLR** | **OpenReview** | Native host; full abstracts, no rate limit |
| AISTATS, UAI, SDM, ECIR, MICCAI, FSE-adjacent, etc. | Semantic Scholar | Not in OpenAlex, or only as stale records |

OpenAlex is reliable for publisher proceedings but blind to **OpenReview** (ICLR, ICML, COLM,
TMLR), **PMLR** (AISTATS, UAI) and some **SIAM** proceedings (SDM).

**OpenReview caveat:** its *listing* endpoint (`/notes?content.venueid=…`) is behind a bot
challenge for anonymous callers and returns `403 ChallengeRequiredError`. Set
`OPENREVIEW_TOKEN` to use it; listings are paginated and cached per venue-year in
`data/openreview_cache/`. Without a token, discovery falls back to `/notes/search` with
offset pagination (up to 5,000 notes per query), so the local relevance gate sees far more
than the first 1,000 hits.

Acceptance is exact: a note is accepted when `content.venueid` equals the venue's group
(`ICML.cc/2025/Conference`, `TMLR`, …). The old *submitted / withdrawn / rejected / …*
venue-string blacklist remains only as a fallback for legacy notes with no `venueid`.
In the LLM-domain dry run, exact filtering left 7,846 ICML, 4,388 ICLR, 1,469 COLM and
2,571 TMLR accepted notes before the relevance gate.

Recency uses `pdate` (the proceedings date) when present. If a note has no `pdate`,
conferences fall back to their configured `pub_month` in `venues.yaml`; only TMLR, which
has no fixed month, uses the note creation date.

Known gaps, stated plainly:

- **ISMB, ECCB, COSYNE, CCN, AACL, ML4H, SIAM CSE/UQ/DS, ISPRS Annals/Archives, FSE and EDM**
  could not be wired to any of the three indexes and were removed rather than left as dead
  entries. `ECML-PKDD` resolves only as the literal alias `ECML PKDD`.
- **Workshops are mostly not indexed.** Only BlackboxNLP and MLCB survive.

### Venue ids

All 116 venues are wired:

| Source | Venues |
|---|---|
| OpenAlex id pinned in `venues.yaml` | 35 |
| OpenAlex id resolved into `data/venue_ids.json` | 56 |
| Semantic Scholar alias | 21 |
| OpenReview group | 4 |
| **Unresolved** | **0** |

`data/venue_ids.json` is committed, so resolutions are stable and auditable. The audit tool
is still there for adding new venues:

```bash
python -m src.audit_venues            # resolve + verify recent works
python -m src.audit_venues --limit 20 # try a batch first
```

It accepts a candidate only if the name matches closely (token F1, not character similarity),
it has at least 5 works in the last two years, and it is not on the known-confusion blocklist.
Anything ambiguous is printed for a manual pin:

```yaml
  miccai:
    openalex: S123456789
```

Three-letter acronyms are deliberately not used as Semantic Scholar aliases: `venue=EDM`
returned 1,073 electrical-engineering papers instead of Educational Data Mining.

## Paper genre

Every candidate is classified from its abstract into **dataset / evaluation / application /
method / theory / survey**, and genre feeds the score. This targets what a student can
actually produce.

## Ranking

```
score = venue tier          T1 3.0 / T2 2.4 / T3 2.0
      + genre points        dataset 1.4 · evaluation 1.2 · application 1.0
                            method 0.6 · survey −0.6 · theory −1.0
      + dataset mention     0.4   ("dataset", "benchmark", "corpus", …)
      + theory-only penalty −0.8  (2+ proof markers and no empirical markers)
      + relevance × 0.4     capped at 4 hits
      + recency × 1.5       full credit ≤9 months, decays to 0 at 24 months
      + citations × 1.5
```

The three applied signals are separate, readable terms — there is no composite
"actionability" score. Code releases and author counts are still detected and shown in the
email, but they no longer affect ranking.

Citation data is treated as missing, not zero. OpenReview papers without a DOI/arXiv id get
a title lookup through Semantic Scholar's match endpoint; the final ranking imputes the
median citation term observed in the candidate pool for anything still unresolved.

Feedback adds a bounded venue bonus and genre bonus to this score, and a domain multiplier
to the scheduler. The base values above remain the defaults.

Tier weights are close together on purpose: a reproducible workshop paper should be able to
beat an unreproducible flagship paper.

## Relevance, not a keyword gate

A paper is kept if **any** term matches — curated keywords, the domain's query strings,
morphological variants (singular/plural, hyphen/space), or one of **31 concept groups** in
`src/discovery.py`.

Each group has whole-phrase triggers and expands to domain vocabulary, so a paper can match
without using the exact curated wording:

| Trigger | Also counts as |
|---|---|
| `llm`, `language model` | foundation model, gpt, transformer, instruction tuning, in-context learning |
| `quantization`, `pruning` | int8, fp8, low-bit, sparsity, kv cache, speculative decoding, throughput |
| `speech`, `audio` | acoustic, spoken, whisper, speaker, diarization |
| `tabular` | table, column, gradient boosting, categorical |
| `retrieval`, `rag` | dense/sparse/hybrid retrieval, reranking, embedding search, grounding |
| `medical`, `clinical` | radiology, pathology, retinal, fundus, ecg, cohort, screening |

Expansion produces **29–129 terms per domain** (average 61). Triggers are matched as whole
phrases, so `graph neural` cannot pull in neuroscience terms, and acronyms of four characters
or fewer require word boundaries — `rag` does not match inside "storage". Missing one specific
keyword never drops a paper; only zero evidence across the whole expanded vocabulary does.

## What the email contains

The daily digest has three deep analyses and five one-line runners-up:

1. **In Plain Terms**
2. **Where the Gap Is** — ends with a reminder that the gap needs a manual novelty check
3. **Why It Matters & Future Uses** — what it enables, who should care, the uses it opens up

Each deep pick and each runner-up has 👍/👎 links. Your `focus` from `users.yaml` is passed
in. The model is forbidden from inventing numbers or releases.

## Feedback loop

Votes can be captured two ways; choose either:

**Write endpoint.** Run the bundled small server behind HTTPS:

```bash
python -m src.feedback_server --host 0.0.0.0 --port 8787
```

Set `FEEDBACK_URL` to its public URL and `FEEDBACK_TOKEN` to a random string. The email link
opens a confirmation page; the vote is written on POST, so mail scanners that prefetch links
cannot vote. Votes go to `data/feedback.json`.

**GitHub issue fallback.** If `FEEDBACK_URL` is unset, links open a prefilled GitHub issue.
`.github/workflows/feedback.yml` parses the hidden payload, records the vote, commits
`data/feedback.json` + `data/feedback_weights.json`, and closes the issue. In Actions this
works automatically because `GITHUB_REPOSITORY` is set.

Every vote updates three learned adjustments in `data/feedback_weights.json`:

| Dimension | Effect |
|---|---|
| Domain | multiplies the scheduler's domain weight |
| Venue | adds a bounded bonus to the venue tier score |
| Genre | adds a bounded bonus to the genre score |

The prior is five votes and every adjustment is clamped, so one click nudges the weights
rather than rewriting them. Missing feedback means no adjustment (the defaults stay in
`config/users.yaml`).

## Setup

### 1. Local

```powershell
pip install -r requirements.txt
copy .env.example .env
python -m src.audit_venues      # once, to resolve venue ids
python -m src.main --dry-run
python -m src.main
```

### 2. Keys

- **OpenRouter** — https://openrouter.ai/keys
- **Gmail app password** — https://myaccount.google.com/apppasswords
- **OPENALEX_API_KEY** — *effectively required.* Keyless requests share a daily budget with
  everyone on your IP. Free key:
  ```bash
  curl -X POST https://api.openalex.org/api-keys -H "Content-Type: application/json" \
       -d '{"email":"you@example.com"}'
  ```
- **SEMANTIC_SCHOLAR_API_KEY** — *required in practice.* Five venues depend on S2 and it
  rate-limits hard without a key.
- **OPENREVIEW_TOKEN** — *recommended.* Enables the exact `content.venueid` listing and its
  per-venue-year cache. Without it, discovery uses paginated public search.
- **ALERT_EMAIL** — optional; failure alerts go here (falls back to `GMAIL_ADDRESS`).
- **FEEDBACK_URL / FEEDBACK_TOKEN** — optional; point at `src.feedback_server`.
- **FEEDBACK_GITHUB_REPO** — optional; issue-link fallback (`owner/repo`). Actions sets it
  automatically.

### 3. GitHub Actions

Secrets: `OPENROUTER_API_KEY`, `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, `OPENALEX_API_KEY`,
`SEMANTIC_SCHOLAR_API_KEY`, `OPENREVIEW_TOKEN`, `ALERT_EMAIL`, `FEEDBACK_URL`,
`FEEDBACK_TOKEN` (optional: `OPENROUTER_MODEL_1/2/3`). Runs daily at 03:00 UTC.

## Cron behaviour

- History saved immediately after each send — a late failure can't cause a duplicate.
  Entries store the same DOI-or-title key used for in-run dedupe; older entries are also
  matched by `paper_id` and their normalised title. All papers in one digest share a
  `run_id`, so the scheduler counts one digest, not eight paper records.
- **Empty domains go on cooldown.** A domain that returns nothing would otherwise keep its
  scheduling deficit and be picked first every day, burning one of the three attempts
  forever. Instead its cooldown is 3 days × consecutive failures (max 12), stored in
  `data/domain_health.json`. If every domain is cooling, the cooldown is ignored for that run.
- Every venue that yields zero candidates prints one `[venue] WARNING` line with its key
  and source, so dead pins like COLING are visible without reading the whole discovery log.
- **Failure alert.** If the run crashes before sending, or every user's digest fails, a short
  error email goes to `ALERT_EMAIL` (or `GMAIL_ADDRESS`). It includes the traceback.
- `timeout-minutes: 20`, `concurrency` group, `git pull --rebase` before push.
- 180-second total S2 budget per domain, so five S2 venues can't stall the run.
- `data/last_run.txt` now records the top ranking plus the deep picks and runners-up.
- `data/last_run.txt`, `data/preview_<name>.html` and `dry_run_*.html` are uploaded as
  30-day artifacts.

## Tests

```bash
python -m unittest discover -s tests -v
```

62 tests covering the weighted schedule, one-digest-per-run accounting, cooldown behaviour,
the repeated-empty-domain scenario, history/dedupe keys, OpenReview dates and acceptance,
citation imputation, digest selection/rendering, feedback maths and links, failure alerts,
and each ranking term (genre bonus, dataset mention, theory-only penalty, relevance via
synonyms/query terms). Vocabulary tests guard against cross-domain leakage (`graph neural`
must not pull in `eeg`, `rag` must not match "storage").

## Customizing

- **`config/venues.yaml` is hand-curated.** Add a venue by giving it a `label`, `full`,
  `kind`, `tier`, and exactly one source (`openalex`, `s2`, or `openalex_search`), then list
  it in a domain's `venues:` in `config/users.yaml`.
- `tools/build_config.py` still holds the original master-list tables, but it is guarded
  with `--force` because it would overwrite the curated venue file.
- **Weights** are the `weight` field of each domain in `config/users.yaml`. Runtime feedback
  multiplies them via `data/feedback_weights.json`; edit the base weights there, not the
  learned file.
- **Ranking** lives at the top of `src/discovery.py`; tier weights in `src/config_loader.py`.
  Feedback adds bounded venue and genre bonuses on top of those values.

## Notes

- Only the **abstract** is sent to the LLM (no PDF), so runs stay fast and free.
- Free OpenRouter models rate-limit; the agent falls back across three models and still sends
  the abstract if all fail.
- Legacy arXiv / HF / bioRxiv modules remain in `src/sources/` but are not wired in. They are
  the place to add a preprint radar if you want one, since preprints are otherwise excluded.
