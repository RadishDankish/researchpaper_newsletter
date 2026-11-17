import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config_loader import Domain, User
from src.health import Health
from src.main import MAX_DOMAIN_ATTEMPTS, domain_plan, ordered_domains


class FakeHistory:
    def __init__(self):
        self.data = {"sent": []}


def make_user(weights):
    return User(
        name="Test",
        email="t@example.com",
        focus="",
        domains=[
            Domain(name=name, weight=weight, queries=["q"], venues=[], keywords=[])
            for name, weight in weights
        ],
    )


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.health = Health(path=os.path.join(self.tmp, "health.json"))

    def test_deficits_track_weights(self):
        user = make_user([("A", 50), ("B", 30), ("C", 20)])
        history = FakeHistory()
        counts = {"A": 0, "B": 0, "C": 0}
        with redirect_stdout(io.StringIO()):
            for _ in range(300):
                chosen = ordered_domains(user, history)[0]
                counts[chosen.name] += 1
                history.data["sent"].append(
                    {"email": user.email, "domain": chosen.name}
                )
        for name, expected in (("A", 0.50), ("B", 0.30), ("C", 0.20)):
            actual = counts[name] / 300
            self.assertAlmostEqual(actual, expected, delta=0.02, msg=name)

    def test_multiple_papers_in_one_digest_count_as_one_send(self):
        user = make_user([("A", 80), ("B", 20)])
        history = FakeHistory()
        history.data["sent"] = [
            {
                "email": user.email,
                "domain": "A",
                "run_id": "one-digest",
                "paper_id": f"p{i}",
            }
            for i in range(8)
        ]
        ordered = ordered_domains(user, history)
        # A has one digest, not eight sends; it should still be ahead of B.
        self.assertEqual(ordered[0].name, "A")

    def test_empty_domain_is_cooling_and_streak_lengthens(self):
        now = datetime.now(timezone.utc)
        self.assertFalse(self.health.is_cooling("A", now))
        self.health.mark_empty("A", now)
        first = self.health.cooldown_remaining("A", now)
        self.assertGreater(first, 0)
        self.health.mark_empty("A", now)
        second = self.health.cooldown_remaining("A", now)
        self.assertGreater(second, first)

    def test_domain_plan_excludes_cooling(self):
        user = make_user([("A", 80), ("B", 10), ("C", 10)])
        history = FakeHistory()
        self.health.mark_empty("A")
        with redirect_stdout(io.StringIO()):
            plan = domain_plan(user, history, self.health)
        self.assertNotIn("A", [d.name for d in plan])

    def test_all_cooling_falls_back_to_full_list(self):
        user = make_user([("A", 50), ("B", 50)])
        history = FakeHistory()
        for name in ("A", "B"):
            self.health.mark_empty(name)
        with redirect_stdout(io.StringIO()):
            plan = domain_plan(user, history, self.health)
        self.assertEqual({d.name for d in plan}, {"A", "B"})

    def test_success_clears_cooldown(self):
        self.health.mark_empty("A")
        self.health.mark_ok("A")
        self.assertFalse(self.health.is_cooling("A"))

    def test_empty_domain_does_not_monopolise_attempts(self):
        """A domain that always returns nothing must not eat every run's attempts."""
        user = make_user([("Broken", 90), ("Good1", 5), ("Good2", 3), ("Good3", 2)])
        history = FakeHistory()
        attempts = {"Broken": 0, "Good1": 0, "Good2": 0, "Good3": 0}
        sends = 0

        with redirect_stdout(io.StringIO()):
            for _ in range(30):
                plan = domain_plan(user, history, self.health)
                for domain in plan[:MAX_DOMAIN_ATTEMPTS]:
                    attempts[domain.name] += 1
                    if domain.name == "Broken":
                        self.health.mark_empty(domain.name)
                        continue
                    self.health.mark_ok(domain.name)
                    history.data["sent"].append(
                        {"email": user.email, "domain": domain.name}
                    )
                    sends += 1
                    break

        # without a cooldown it would be attempted on all 30 days
        self.assertLess(attempts["Broken"], 15)
        self.assertGreater(attempts["Broken"], 0)
        self.assertEqual(sends, 30)


if __name__ == "__main__":
    unittest.main()

