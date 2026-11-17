import html
import os
import sys
import traceback
from collections import defaultdict
from datetime import datetime, timezone

from .analyzer import analyze_paper, fallback_breakdown
from .config_loader import CITATIONS_ENABLED, RUN_REPORT_PATH, env, load_users
from .discovery import discover_domain, format_ranking, rank_papers
from .emailer import render_digest_html, send_email
from .feedback import domain_multiplier
from .health import Health
from .selection import History, select_digest
from .sources import enrich_citations_by_title, fetch_citations, has_api_key

DRY_RUN = "--dry-run" in sys.argv
FORCE_DOMAIN = next(
    (arg.split("=", 1)[1] for arg in sys.argv if arg.startswith("--domain=")), None
)

DIGEST_PICKS = 3
DIGEST_RUNNERS = 5


def enrich_citations(papers, label, domain=None):
    try:
        enriched = fetch_citations(papers, enabled=CITATIONS_ENABLED)
        print(f"[{label}] citations enriched for {enriched}/{len(papers)} papers")
    except Exception as exc:
        print(f"[{label}] citation lookup failed, ranking without it: {exc}")

    if domain is not None and CITATIONS_ENABLED:
        try:
            # Citation-less papers may already look strong on the other terms.
            # Spend the title-match budget on the best of them, not on the tail.
            preliminary = rank_papers(papers, domain)
            targets = [
                paper
                for paper, _, _ in preliminary
                if paper.source == "openreview" and not paper.citations_known
            ][:30]
            if targets:
                matched = enrich_citations_by_title(targets)
                print(
                    f"[{label}] S2 title match enriched "
                    f"{matched}/{len(targets)} OpenReview papers"
                )
        except Exception as exc:
            print(f"[{label}] OpenReview title lookup failed: {exc}")
    return papers


MAX_DOMAIN_ATTEMPTS = 3


def _domain_weight(domain):
    return max(0.01, domain.weight * domain_multiplier(domain.name))


def ordered_domains(user, history):
    """Domains sorted by largest deficit against their target share.

    This is a smooth weighted round-robin: over time each domain is picked in
    proportion to its monitoring weight, without a fixed cycle. A failed day
    merely shifts the deficit, so the long-run split self-corrects. Feedback
    multipliers adjust the effective weight without editing users.yaml.
    """
    sent = [e for e in history.data.get("sent", []) if e.get("email") == user.email]
    run_keys = set()
    counts = defaultdict(set)
    for index, entry in enumerate(sent):
        run_key = (
            entry.get("run_id")
            or entry.get("sent_at")
            or entry.get("paper_id")
            or f"legacy-{index}"
        )
        run_keys.add(run_key)
        domain = entry.get("domain")
        if domain:
            counts[domain].add(run_key)
    total_weight = sum(_domain_weight(d) for d in user.domains) or 1.0
    planned = len(run_keys) + 1

    def deficit(domain):
        return _domain_weight(domain) / total_weight * planned - len(
            counts.get(domain.name, ())
        )

    return sorted(
        user.domains,
        key=lambda d: (deficit(d), _domain_weight(d)),
        reverse=True,
    )


def domain_plan(user, history, health, now=None):
    """Eligible domains by deficit, with cooling domains removed.

    A domain that keeps returning nothing would otherwise keep its deficit and win
    the race every day, burning one of the three attempts forever. Health puts it on
    a cooldown instead; if everything is cooling, the cooldown is ignored so the run
    still has a chance to produce something.
    """
    ordered = ordered_domains(user, history)
    if FORCE_DOMAIN:
        wanted = [d for d in ordered if FORCE_DOMAIN.lower() in d.name.lower()]
        if not wanted:
            raise RuntimeError(f"no domain matches --domain={FORCE_DOMAIN!r}")
        print(f"[{user.name}] forced domain: {wanted[0].name}")
        return wanted
    available = [d for d in ordered if not health.is_cooling(d.name, now)]
    if not available:
        print(f"[{user.name}] all domains cooling; ignoring cooldown for this run")
        return ordered
    cooling = len(ordered) - len(available)
    if cooling:
        print(f"[{user.name}] {cooling} domain(s) skipped on cooldown")
    return available


def _digest_lines(items):
    lines = []
    for index, (paper, score, _) in enumerate(items, 1):
        citations = paper.citations if paper.citations_known else "n/a"
        lines.append(
            f"  {index}. [{score}] {paper.venue_label} {paper.year or ''} | "
            f"{paper.genre} | cit={citations} | {paper.title[:90]}"
        )
    return lines


def pick_digest(user, history, health):
    plan = domain_plan(user, history, health)
    if not plan:
        raise RuntimeError(f"{user.name} has no domains configured")
    total_weight = sum(_domain_weight(d) for d in user.domains) or 1.0
    print(
        f"[{user.name}] domain this send: {plan[0].name} "
        f"(target {_domain_weight(plan[0]) / total_weight:.0%})"
    )

    papers = []
    tried = []
    diagnostics = []
    domain = plan[0]
    for domain in plan[:MAX_DOMAIN_ATTEMPTS]:
        print(f"[{user.name}] trying domain: {domain.name}")
        papers = discover_domain(domain, diagnostics=diagnostics)
        tried.append(f"{domain.name}={len(papers)}")
        print(f"[{user.name}] {len(papers)} candidates after the venue gate")
        if papers:
            health.mark_ok(domain.name)
            health.save()
            break
        streak = health.mark_empty(domain.name)
        health.save()
        remaining = health.cooldown_remaining(domain.name)
        print(
            f"[{user.name}] empty ({streak} in a row), cooling for {remaining:.1f}d; "
            "falling through"
        )

    if not papers:
        raise RuntimeError(
            f"No allowlisted papers found in the top {MAX_DOMAIN_ATTEMPTS} domains"
        )

    enrich_citations(papers, user.name, domain)
    ranked = rank_papers(papers, domain)
    picks, runners = select_digest(
        ranked,
        history.sent_keys(email=user.email),
        picks=DIGEST_PICKS,
        runners=DIGEST_RUNNERS,
    )
    if not picks:
        raise RuntimeError(f"All {len(papers)} candidates were already sent")
    if len(picks) < DIGEST_PICKS:
        print(
            f"[{user.name}] only {len(picks)} unseen pick(s) available in this domain"
        )

    report = [
        f"run: {datetime.now(timezone.utc).isoformat()}",
        f"user: {user.name}",
        f"domain: {domain.name}",
        f"venues configured: {len(domain.venues)} ({', '.join(v.label for v in domain.venues)})",
        f"candidates: {len(papers)}",
        f"domains tried: {', '.join(tried)}",
        f"empty venues: {', '.join(diagnostics) if diagnostics else 'none'}",
        f"cooling: {health.summary()}",
        f"semantic-scholar-key: {'yes' if has_api_key() else 'no'}",
        f"openalex-key: {'yes' if os.environ.get('OPENALEX_API_KEY') else 'no'}",
        f"digest picks: {len(picks)}",
        f"runners-up: {len(runners)}",
        "",
        format_ranking(ranked, limit=20),
        "",
        "deep picks:",
        *_digest_lines(picks),
        "",
        "runners-up:",
        *_digest_lines(runners),
    ]
    _write_report("\n".join(report))
    print(format_ranking(ranked, limit=5))
    print(
        "\n".join(
            [
                "Deep picks:",
                *_digest_lines(picks),
                "Runners-up:",
                *_digest_lines(runners),
            ]
        )
    )
    return picks, runners, domain.name


def _write_report(text):
    try:
        os.makedirs(os.path.dirname(RUN_REPORT_PATH), exist_ok=True)
        with open(RUN_REPORT_PATH, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    except OSError as exc:
        print(f"could not write run report: {exc}")


def _send_failure_alert(summary, details):
    if DRY_RUN:
        print(f"[dry-run] would send failure alert: {summary}")
        return
    recipient = env("ALERT_EMAIL") or env("GMAIL_ADDRESS")
    if not recipient:
        print(f"[alert] no ALERT_EMAIL or GMAIL_ADDRESS configured: {summary}")
        return
    body = (
        "<html><body style=\"font-family:Arial,sans-serif;color:#222;\">"
        "<h2>🚨 Research Digest failed</h2>"
        f"<p>{html.escape(summary)}</p>"
        "<pre style=\"white-space:pre-wrap;font-size:12px;background:#f7f7f7;"
        f"padding:12px;border-radius:6px;\">{html.escape(details[:6000])}</pre>"
        "</body></html>"
    )
    subject = f"🚨 Research Digest failed — {datetime.now(timezone.utc):%d %b %Y}"
    try:
        send_email(recipient, subject, body)
        print(f"[alert] failure notification sent to {recipient}")
    except Exception as exc:
        print(f"[alert] could not send failure notification: {exc}")


def process_user(user, history, health):
    picks, runners, domain_name = pick_digest(user, history, health)

    analyses = []
    for paper, score, _ in picks:
        print(
            f"[{user.name}] selected: {paper.title} "
            f"({paper.venue_label} {paper.year}, tier {paper.venue_tier}, "
            f"difficulty {paper.difficulty}/5, "
            f"citations={paper.citations if paper.citations_known else 'n/a'}, "
            f"score={score})"
        )
        try:
            breakdown, model = analyze_paper(paper, domain_name, user.focus)
            print(f"[{user.name}] analyzed with model: {model}")
        except Exception as exc:
            print(f"[{user.name}] AI analysis failed, using fallback: {exc}")
            breakdown = fallback_breakdown(paper)
        analyses.append((paper, breakdown))

    html_body = render_digest_html(analyses, domain_name, runners)

    if DRY_RUN:
        out_path = f"dry_run_{user.name}.html"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_body)
        print(f"[{user.name}] dry run: wrote preview to {out_path}")
        return

    preview_path = os.path.join(
        os.path.dirname(RUN_REPORT_PATH), f"preview_{user.name}.html"
    )
    try:
        with open(preview_path, "w", encoding="utf-8") as f:
            f.write(html_body)
    except OSError as exc:
        print(f"[{user.name}] could not write preview: {exc}")

    subject = (
        f"📄 Research Digest — {len(picks)} papers · "
        f"{datetime.now(timezone.utc):%d %b %Y}"
    )
    send_email(user.email, subject, html_body)
    # Record immediately: an unattended cron run must never re-send a paper
    # because a later step failed after the email went out.
    for paper, _, _ in picks:
        history.record(user.email, paper, domain_name, role="pick")
    for paper, _, _ in runners:
        history.record(user.email, paper, domain_name, role="runner-up")
    history.save()
    print(
        f"[{user.name}] digest sent to {user.email}: "
        f"{len(picks)} picks, {len(runners)} runners-up"
    )


def run():
    users = load_users()
    if not users:
        return 1, "No users configured in config/users.yaml", ""

    history = History()
    health = Health()
    failures = 0
    sent = 0
    errors = []

    for user in users:
        try:
            process_user(user, history, health)
            sent += 1
        except Exception:
            failures += 1
            errors.append(f"{user.name}:\n{traceback.format_exc()}")
            print(f"[{user.name}] FAILED:")
            traceback.print_exc()

    health.save()
    if health.data:
        print(f"Domain health: {health.summary()}")

    if failures and sent == 0:
        return 1, f"All {failures} user digest(s) failed", "\n\n".join(errors)
    return 0, f"failures={failures}", ""


def main():
    try:
        code, summary, details = run()
    except Exception:
        details = traceback.format_exc()
        print(details)
        _send_failure_alert("Unhandled crash before the digest was sent.", details)
        sys.exit(1)

    if code != 0:
        _send_failure_alert(summary, details or summary)
    print(f"Done at {datetime.now(timezone.utc).isoformat()} ({summary})")
    sys.exit(code)


if __name__ == "__main__":
    main()
