import html
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import markdown

from .config_loader import env
from .feedback import feedback_url

DIGEST_TEMPLATE = """<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f4f4f7;font-family:Arial,Helvetica,sans-serif;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f7;padding:24px 0;">
    <tr><td align="center">
      <table role="presentation" width="720" cellpadding="0" cellspacing="0"
             style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,0.08);">
        <tr>
          <td style="background:#1a1a2e;color:#ffffff;padding:20px 32px;">
            <h1 style="margin:0;font-size:20px;">📄 Research Digest</h1>
            <p style="margin:4px 0 0;font-size:13px;color:#a0a0c0;">{meta}</p>
          </td>
        </tr>
        <tr>
          <td style="padding:8px 32px 24px;">
            {cards}
            {runners}
          </td>
        </tr>
        <tr>
          <td style="background:#fafafa;border-top:1px solid #eee;padding:14px 32px;font-size:11px;color:#999;">
            Peer-reviewed venues only &middot; OpenAlex &middot; OpenReview &middot; Semantic Scholar
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

CARD_TEMPLATE = """<div style="border-top:1px solid #eee;padding:22px 0 6px;">
  <p style="margin:0 0 6px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#888;">Paper {index} of {count}</p>
  <h2 style="margin:0 0 6px;font-size:19px;line-height:1.35;color:#111;">
    <a href="{paper_url}" style="color:#111;text-decoration:none;">{title}</a>
  </h2>
  <p style="margin:0 0 10px;font-size:12px;color:#666;">{authors}</p>
  <p style="margin:0 0 16px;font-size:11px;line-height:2;">{badges}</p>
  <div style="font-size:14px;line-height:1.65;color:#333;">{body}</div>
  <p style="margin:18px 0 0;font-size:13px;">{links}</p>
  {feedback}
</div>"""

RUNNERS_TEMPLATE = """<div style="margin-top:18px;background:#fafafa;border:1px solid #eee;border-radius:8px;padding:16px 22px;">
  <h3 style="margin:0 0 10px;font-size:15px;color:#222;">Also worth a look</h3>
  <ul style="margin:0;padding-left:18px;font-size:13px;line-height:1.7;color:#444;">{items}</ul>
</div>"""

BADGE = (
    'display:inline-block;padding:2px 8px;margin-right:6px;border-radius:10px;'
    "background:{bg};color:{fg};font-size:11px;"
)


def _badge(text, bg="#eef1ff", fg="#3a4b9e"):
    return f'<span style="{BADGE.format(bg=bg, fg=fg)}">{html.escape(text)}</span>'


def _difficulty_badge(difficulty):
    if not difficulty:
        return ""
    if difficulty >= 4:
        colors = ("#fdecea", "#b3261e")
    elif difficulty == 3:
        colors = ("#fff4e5", "#a15c00")
    else:
        colors = ("#e8f5e9", "#1e6b2e")
    return _badge(f"Read difficulty {difficulty}/5", *colors)


def _badges(paper):
    badges = []
    if paper.venue_label:
        badges.append(
            _badge(
                f"{paper.venue_label} {paper.year or ''}".strip()
                + (f" · tier {paper.venue_tier}" if paper.venue_tier else ""),
                "#eef1ff",
                "#3a4b9e",
            )
        )
    if paper.genre:
        badges.append(_badge(paper.genre, "#f3e8ff", "#6b2fa0"))
    if paper.citations_known:
        badges.append(_badge(f"{paper.citations:,} citations", "#f1f1f5", "#555"))
    difficulty = _difficulty_badge(paper.difficulty)
    if difficulty:
        badges.append(difficulty)
    if paper.has_code:
        badges.append(_badge("Code available", "#e8f5e9", "#1e6b2e"))
    if paper.is_survey:
        badges.append(_badge("Survey / map of the field", "#fff4e5", "#a15c00"))
    return "".join(badges)


def _paper_links(paper):
    links = []
    if paper.url:
        links.append(
            f'<a href="{html.escape(paper.url)}" style="color:#4361ee;">Read the paper</a>'
        )
    if paper.pdf_url and paper.pdf_url != paper.url:
        links.append(
            f'<a href="{html.escape(paper.pdf_url)}" style="color:#4361ee;">PDF</a>'
        )
    if paper.code_url:
        links.append(
            f'<a href="{html.escape(paper.code_url)}" style="color:#4361ee;">Code</a>'
        )
    return " &middot; ".join(links)


def _feedback_row(paper, domain_name):
    up = feedback_url(paper, "up", domain_name)
    down = feedback_url(paper, "down", domain_name)
    if not up and not down:
        return ""
    links = []
    if up:
        links.append(
            f'<a href="{html.escape(up)}" style="color:#1e6b2e;text-decoration:none;">👍 Useful</a>'
        )
    if down:
        links.append(
            f'<a href="{html.escape(down)}" style="color:#b3261e;text-decoration:none;">👎 Not for me</a>'
        )
    return (
        '<p style="margin:12px 0 0;font-size:12px;color:#777;">Was this useful? '
        + " &nbsp; ".join(links)
        + "</p>"
    )


def _runners_html(runners, domain_name):
    if not runners:
        return ""
    items = []
    for paper, score, _ in runners:
        title = (
            f'<a href="{html.escape(paper.url)}" style="color:#222;">'
            f"{html.escape(paper.title)}</a>"
            if paper.url
            else html.escape(paper.title)
        )
        meta = " · ".join(
            part
            for part in (
                f"{paper.venue_label} {paper.year or ''}".strip(),
                paper.genre,
                f"score {score:.2f}",
            )
            if part
        )
        feedback = []
        up = feedback_url(paper, "up", domain_name)
        down = feedback_url(paper, "down", domain_name)
        if up:
            feedback.append(f'<a href="{html.escape(up)}" title="Useful">👍</a>')
        if down:
            feedback.append(f'<a href="{html.escape(down)}" title="Not for me">👎</a>')
        suffix = (
            f' <span style="font-size:11px;color:#888;">{" ".join(feedback)}</span>'
            if feedback
            else ""
        )
        items.append(
            f"<li>{title} <span style=\"color:#777;font-size:12px;\">— {html.escape(meta)}</span>{suffix}</li>"
        )
    return RUNNERS_TEMPLATE.format(items="".join(items))


def render_digest_html(picks, domain_name, runners=None):
    """Render the three deep analyses plus the one-line runners-up."""
    runners = runners or []
    cards = []
    for index, (paper, breakdown_md) in enumerate(picks, 1):
        body = markdown.markdown(breakdown_md, extensions=["extra", "sane_lists"])
        cards.append(
            CARD_TEMPLATE.format(
                index=index,
                count=len(picks),
                paper_url=html.escape(paper.url or "#"),
                title=html.escape(paper.title),
                authors=html.escape(
                    ", ".join(paper.authors[:6])
                    + (" et al." if len(paper.authors) > 6 else "")
                ),
                badges=_badges(paper),
                body=body,
                links=_paper_links(paper),
                feedback=_feedback_row(paper, domain_name),
            )
        )

    date = datetime.now(timezone.utc).strftime("%d %b %Y")
    meta = " &middot; ".join(
        part
        for part in (
            html.escape(domain_name),
            date,
            f"{len(picks)} deep picks" if picks else "",
        )
        if part
    )
    return DIGEST_TEMPLATE.format(
        meta=meta,
        cards="".join(cards),
        runners=_runners_html(runners, domain_name),
    )


def render_html(paper, breakdown_md, domain_name):
    """Backward-compatible single-paper renderer."""
    return render_digest_html([(paper, breakdown_md)], domain_name, [])


def send_email(to_address, subject, html_body):
    smtp_host = "smtp.gmail.com"
    smtp_port = 465
    from_addr = env("GMAIL_ADDRESS", required=True)
    password = env("GMAIL_APP_PASSWORD", required=True)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Research Digest <{from_addr}>"
    msg["To"] = to_address
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
        server.login(from_addr, password)
        server.sendmail(from_addr, [to_address], msg.as_string())
