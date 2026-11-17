"""Per-domain health, so a permanently empty domain cannot monopolise the schedule.

A domain that yields no candidates keeps its scheduling deficit, which normally makes
it the top pick again the next day. That is the wrong response to a domain whose
venues are unresolved or whose queries return nothing. Instead, an empty domain is
put on a cooldown that lengthens with each consecutive failure.
"""

import json
import os
from datetime import datetime, timedelta, timezone

from .config_loader import (
    EMPTY_DOMAIN_COOLDOWN_DAYS,
    EMPTY_DOMAIN_MAX_STREAK,
    HEALTH_PATH,
)


class Health:
    def __init__(self, path=None, cooldown_days=EMPTY_DOMAIN_COOLDOWN_DAYS):
        self.path = path or HEALTH_PATH
        self.cooldown_days = cooldown_days
        self.data = {}
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except (OSError, ValueError):
                self.data = {}

    def _entry(self, name):
        return self.data.setdefault(
            name, {"empty_streak": 0, "last_empty": None}
        )

    def cooldown_remaining(self, name, now=None):
        """Days left on cooldown. 0 means the domain is eligible."""
        now = now or datetime.now(timezone.utc)
        entry = self.data.get(name)
        if not entry or not entry.get("last_empty"):
            return 0.0
        try:
            last = datetime.fromisoformat(entry["last_empty"])
        except (TypeError, ValueError):
            return 0.0
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        streak = max(1, min(int(entry.get("empty_streak", 1)), EMPTY_DOMAIN_MAX_STREAK))
        until = last + timedelta(days=self.cooldown_days * streak)
        return max(0.0, (until - now).total_seconds() / 86400)

    def is_cooling(self, name, now=None):
        return self.cooldown_remaining(name, now) > 0

    def mark_empty(self, name, now=None):
        now = now or datetime.now(timezone.utc)
        entry = self._entry(name)
        entry["empty_streak"] = int(entry.get("empty_streak", 0)) + 1
        entry["last_empty"] = now.isoformat()
        return entry["empty_streak"]

    def mark_ok(self, name):
        self.data.pop(name, None)

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, sort_keys=True)
        except OSError as exc:
            print(f"could not save domain health: {exc}")

    def summary(self):
        cooling = []
        for name, entry in sorted(self.data.items()):
            remaining = self.cooldown_remaining(name)
            if remaining > 0:
                cooling.append(f"{name} ({remaining:.1f}d)")
        return ", ".join(cooling) if cooling else "none"
