"""Small feedback endpoint for the 👍 / 👎 links.

Run it behind HTTPS (reverse proxy, tunnel, or a tiny VM):

    python -m src.feedback_server --host 0.0.0.0 --port 8787

Set FEEDBACK_URL to the public URL (for example https://digest.example.com/feedback)
and FEEDBACK_TOKEN to a random string. The GET page only asks for confirmation;
the vote is written on POST, so mail scanners that prefetch links cannot vote.
"""

import argparse
import html
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .config_loader import env
from .feedback import record_vote

PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title></head>
<body style="margin:0;background:#f4f4f7;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" style="padding:40px 0;"><tr><td align="center">
<table role="presentation" width="480" style="background:#fff;border-radius:10px;padding:28px 32px;
       box-shadow:0 1px 5px rgba(0,0,0,.08);"><tr><td>
<h2 style="margin:0 0 12px;font-size:20px;color:#111;">{title}</h2>
{body}
</td></tr></table></td></tr></table>
</body></html>"""


def _validate(params):
    vote = params.get("vote")
    if vote not in ("up", "down"):
        raise ValueError("vote must be up or down")
    if not (params.get("paper_id") or "").strip():
        raise ValueError("paper_id is required")
    expected = env("FEEDBACK_TOKEN")
    if expected and params.get("token") != expected:
        raise ValueError("invalid feedback token")


class FeedbackHandler(BaseHTTPRequestHandler):
    server_version = "ResearchDigestFeedback/1.0"

    def _send(self, status, title, body):
        page = PAGE.format(title=html.escape(title), body=body)
        encoded = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/", "/feedback"):
            self._send(404, "Not found", "<p>Unknown path.</p>")
            return
        params = {key: values[0] for key, values in parse_qs(parsed.query).items()}
        try:
            _validate(params)
        except ValueError as exc:
            self._send(400, "Feedback link is invalid", f"<p>{html.escape(str(exc))}</p>")
            return

        vote = params["vote"]
        icon = "👍" if vote == "up" else "👎"
        title = params.get("title") or params["paper_id"]
        hidden = "".join(
            f'<input type="hidden" name="{html.escape(key)}" '
            f'value="{html.escape(value)}">'
            for key, value in params.items()
        )
        body = (
            f"<p style=\"font-size:14px;color:#444;\">Record <b>{icon}</b> for:</p>"
            f"<p style=\"font-size:15px;color:#111;\"><b>{html.escape(title)}</b></p>"
            f"<form method=\"post\" action=\"/feedback\">{hidden}"
            f"<button type=\"submit\" style=\"font-size:16px;padding:10px 18px;border:0;"
            f"border-radius:6px;background:#1a1a2e;color:#fff;cursor:pointer;\">"
            f"Record {icon}</button></form>"
            "<p style=\"font-size:12px;color:#888;margin-top:18px;\">"
            "One click only. You can close this page afterwards.</p>"
        )
        self._send(200, "Confirm feedback", body)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/", "/feedback"):
            self._send(404, "Not found", "<p>Unknown path.</p>")
            return
        length = int(self.headers.get("Content-Length") or 0)
        payload = self.rfile.read(length).decode("utf-8") if length else ""
        params = {key: values[0] for key, values in parse_qs(payload).items()}
        try:
            _validate(params)
            entry, created = record_vote(params)
        except ValueError as exc:
            self._send(400, "Could not record feedback", f"<p>{html.escape(str(exc))}</p>")
            return
        except OSError as exc:
            self._send(500, "Could not save feedback", f"<p>{html.escape(str(exc))}</p>")
            return

        icon = "👍" if entry.get("vote") == "up" else "👎"
        state = "Recorded" if created else "Already recorded"
        body = (
            f"<p style=\"font-size:16px;color:#1e6b2e;\">{state} {icon}</p>"
            "<p style=\"font-size:13px;color:#555;\">Thanks — the next digest uses "
            "this to adjust domain, venue and genre weights.</p>"
        )
        self._send(200, "Feedback received", body)

    def log_message(self, fmt, *args):
        print(f"[feedback] {self.address_string()} {fmt % args}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.environ.get("FEEDBACK_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("FEEDBACK_PORT", "8787"))
    )
    args = parser.parse_args()
    if not env("FEEDBACK_TOKEN"):
        print("warning: FEEDBACK_TOKEN is not set; the endpoint is unauthenticated")
    server = ThreadingHTTPServer((args.host, args.port), FeedbackHandler)
    print(f"feedback endpoint listening on http://{args.host}:{args.port}/feedback")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
