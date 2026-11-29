# -*- coding: utf-8 -*-
"""Tests for the drafting rules, the Saudi weekend and the per-day cap."""
import json
import sys
import tempfile
import unittest
from argparse import Namespace
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from generate import drafts  # noqa: E402
from schedule import queue_emails as qe  # noqa: E402
from schedule.scheduler import is_valid_day  # noqa: E402


def prof(**changes):
    base = {"id": "H0001", "name": "Ada Lovelace", "title": "", "email": "a@uni.edu", "university": "U",
            "track": "ai_chem", "env_domain": "AI for Materials Discovery", "secondary": "", "paper": "",
            "topics": "", "confidence": "high", "flags": ""}
    return {**base, **changes}


class ProjectTests(unittest.TestCase):
    def test_quantum_chemistry_gets_the_nonadiabatic_project(self):
        self.assertEqual(drafts.project_for(prof(env_domain="ML for Quantum Chemistry / DFT")), "nonadiabatic")

    def test_excited_state_paper_gets_the_nonadiabatic_project(self):
        self.assertEqual(drafts.project_for(prof(paper="Excited-state dynamics of dyes")), "nonadiabatic")

    def test_quantum_project_names_the_quantum_side_of_the_professor(self):
        r = prof(secondary="ML for Quantum Chemistry / DFT")
        self.assertEqual(drafts.research_area(r), "machine learning for quantum chemistry")

    def test_unrelated_chemistry_only_expresses_interest(self):
        text = drafts.body(prof(env_domain="Drug Discovery & Medicinal Chemistry AI"))
        self.assertIn("I do not have project experience in machine learning for drug discovery yet", text)

    def test_ml_professor_gets_keyword_spotting(self):
        self.assertEqual(drafts.project_for(prof(track="pure_ml", env_domain="machine learning")), "keyword_spotting")

    def test_data_mining_professor_gets_the_data_audit(self):
        self.assertEqual(drafts.project_for(prof(track="pure_ml", env_domain="data mining and machine learning")),
                         "data_audit")

    def test_other_ml_field_gets_interest_without_chemistry_claim(self):
        text = drafts.body(prof(track="pure_ml", env_domain="human-computer interaction"))
        self.assertNotIn("brings together the two things", text)

    def test_no_unfilled_placeholders_for_any_project(self):
        for key in drafts.PROJECTS:
            self.assertNotIn("{", drafts.PROJECTS[key].format(area="x"))

    def test_surname_drops_suffix_and_keeps_particles(self):
        self.assertEqual(drafts.surname("John Smith Jr.")[0], "Smith")
        self.assertEqual(drafts.surname("O. Anatole von Lilienfeld")[0], "von Lilienfeld")


class WeekendTests(unittest.TestCase):
    def test_saudi_weekend_is_friday_and_saturday(self):
        self.assertFalse(is_valid_day(date(2026, 12, 4), "SA"))
        self.assertTrue(is_valid_day(date(2026, 12, 6), "SA"))

    def test_sunday_is_not_a_working_day_elsewhere(self):
        self.assertFalse(is_valid_day(date(2026, 12, 6), "IN"))


class PerDayTests(unittest.TestCase):
    def test_list_order_fills_one_day_before_the_next(self):
        tmp = Path(tempfile.mkdtemp())
        saved = (qe.DATA, qe.REVIEW, qe.QUEUE, qe.EVENTS)
        self.addCleanup(lambda: [setattr(qe, k, v) for k, v in zip(("DATA", "REVIEW", "QUEUE", "EVENTS"), saved)])
        qe.DATA, qe.REVIEW, qe.QUEUE, qe.EVENTS = tmp, tmp / "review", tmp / "queue.json", tmp / "events.jsonl"
        qe.REVIEW.mkdir()
        rows = [prof(id=f"H{i:04d}", email=f"p{i}@uni.edu", country="DE", timezone="Europe/Berlin", sendable=True)
                for i in range(1, 8)]
        (tmp / "professors.json").write_text(json.dumps(rows))
        for r in rows:
            (qe.REVIEW / f"{r['id']}.md").write_text(drafts.draft_text(r))
        qe.cmd_queue(Namespace(limit=None, ids="", dry_run=False, per_day=3))
        queue = json.loads(qe.QUEUE.read_text())
        self.assertEqual(sorted(Counter(q["send_local"][:10] for q in queue).values()), [1, 3, 3])
        days = [q["send_local"][:10] for q in sorted(queue, key=lambda q: q["id"])]
        self.assertEqual(days, sorted(days))


if __name__ == "__main__":
    unittest.main()
