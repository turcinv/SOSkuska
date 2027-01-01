"""Statistics date boundaries, weighting, retention and consistent read snapshots."""
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "soskuska"))
from storage import SCHEMA_VERSION, Store
from study_statistics import duration

TODAY = date(2026, 11, 17)


def local_noon(day):
    return datetime.combine(day, time(12)).astimezone(timezone.utc)


class StatisticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "stats.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(self.store.close)
        self.sid = self.store.create_subject("Математика")
        self.did = self.store.create_deck(self.sid, "Algebra")
        for i in range(5):
            self.store.create_question(self.sid, f"Question {i}?", ["yes", "no", "maybe", "never"], 0)

    def focus(self, day, seconds=60, sid=None, name="Математика"):
        with self.store.db:
            self.store.db.execute("INSERT INTO sessions(day,seconds,subject_id,subject_name) VALUES (?,?,?,?)",
                                  (day.isoformat(), seconds, sid or self.sid, name))

    def practice(self, day, count=1, correct=1, answered=None, *, topic="all"):
        now = local_noon(day)
        answered = count if answered is None else answered
        with patch("storage.utc_now", return_value=now):
            aid = self.store.start_practice(self.sid, count, topic=topic)
            for index in range(answered):
                self.store.save_practice_answer(aid, index, 0 if index < correct else 1)
            self.store.complete_practice(aid)
        return aid

    def review(self, day, rating="Good"):
        with patch("storage.utc_now", return_value=local_noon(day)):
            cid = self.store.create_flashcard(self.did, "Front?", "Back")
            self.store.rate_flashcard(cid, rating, 0)
        return cid

    def report(self, period="Last 7 days"):
        return self.store.statistics(period, today=TODAY)

    def test_practice_suggestion_ranks_by_accuracy_then_missed_count(self):
        self.assertIsNone(self.store.weakest_practice_topic(today=TODAY))
        low = self.store.create_topic(self.sid, "Limits")
        mixed = self.store.create_topic(self.sid, "Derivatives")
        for topic in (low, mixed):
            for n in range(3):
                self.store.create_question(self.sid, f"Topic {topic}, question {n}?",
                                           ["yes", "no", "maybe", "never"], 0, topic_id=topic)

        self.practice(TODAY, count=1, correct=0, answered=0, topic=low)
        self.practice(TODAY, count=3, correct=1, topic=mixed)
        self.practice(TODAY - timedelta(days=30), count=3, correct=3, topic=low)
        self.practice(TODAY + timedelta(days=1), count=3, correct=3, topic=low)
        suggestion = self.store.weakest_practice_topic(today=TODAY)
        self.assertEqual((suggestion["topic_id"], suggestion["correct"], suggestion["questions"]),
                         (low, 0, 1))

        # An equal accuracy with more missed questions wins. The current subject
        # name is shown even though earlier tests retain the saved name.
        self.practice(TODAY - timedelta(days=29), count=2, correct=1, topic=low)
        self.practice(TODAY, count=3, correct=1, topic=mixed)
        self.store.update_subject(self.sid, "Mathematics")
        suggestion = self.store.weakest_practice_topic(today=TODAY)
        self.assertEqual((suggestion["topic_id"], suggestion["subject_name"],
                          suggestion["correct"], suggestion["questions"]),
                         (mixed, "Mathematics", 2, 6))

    def test_practice_suggestion_skips_stale_topics_and_unfinished_tests(self):
        topic = self.store.create_topic(self.sid, "Limits")
        question = self.store.create_question(self.sid, "What is a limit?",
                                              ["yes", "no", "maybe", "never"], 0, topic_id=topic)
        self.practice(TODAY, correct=0, topic=topic)
        self.store.update_topic(topic, "Renamed limits")
        self.assertIsNone(self.store.weakest_practice_topic(today=TODAY))
        self.store.delete_topic(topic)
        replacement = self.store.create_topic(self.sid, "Limits")
        self.store.create_question(self.sid, "What does this approach?",
                                   ["yes", "no", "maybe", "never"], 0, topic_id=replacement)
        self.assertIsNone(self.store.weakest_practice_topic(today=TODAY))
        attempt = self.store.start_practice(self.sid, 1, topic=replacement)
        self.store.save_practice_answer(attempt, 0, 1)
        self.assertIsNone(self.store.weakest_practice_topic(today=TODAY))
        self.assertIsNone(self.store.question(question)["topic_id"])

    def test_empty_is_zero_without_invented_accuracy_or_activity(self):
        report = self.report()
        self.assertEqual(report["focus_seconds"], 0)
        self.assertEqual(report["sessions"], 0)
        self.assertEqual(report["practice_completed"], 0)
        self.assertIsNone(report["practice_accuracy"])
        self.assertEqual(report["reviews"], 0)
        self.assertEqual(report["focus_by_subject"], [])
        self.assertEqual(report["practice_by_subject"], [])
        self.assertEqual(report["practice_by_topic"], [])
        self.assertEqual(len(report["daily"]), 7)
        self.assertTrue(all(row["seconds"] == row["practice"] == row["reviews"] == 0 for row in report["daily"]))

    def test_seven_day_range_includes_today_and_six_days_ago(self):
        for days, seconds in [(0, 10), (6, 20), (7, 40), (-1, 80)]:
            self.focus(TODAY - timedelta(days=days), seconds)
            self.practice(TODAY - timedelta(days=days))
            self.review(TODAY - timedelta(days=days))
        report = self.report()
        self.assertEqual(report["focus_seconds"], 30)
        self.assertEqual(report["focus_days"], 2)
        self.assertEqual(report["practice_completed"], 2)
        self.assertEqual(report["reviews"], 2)
        self.assertEqual(report["daily"][0]["day"], "2026-11-11")
        self.assertEqual(report["daily"][-1]["day"], "2026-11-17")

    def test_thirty_day_and_all_time_ranges_with_chart_limit(self):
        for days in [0, 29, 30, 400]:
            self.focus(TODAY - timedelta(days=days))
        self.assertEqual(self.report("Last 30 days")["sessions"], 2)
        report = self.report("All time")
        self.assertEqual(report["sessions"], 4)
        self.assertEqual(report["focus_seconds"], 240)
        self.assertEqual(sum(row["seconds"] for row in report["daily"]), 120)
        self.assertEqual(len(report["daily"]), 30)
        self.assertIsNone(report["start_day"])

    def test_accuracy_weights_questions_not_attempt_percentages(self):
        self.practice(TODAY, 1, 1)
        self.practice(TODAY, 4, 0, answered=2)
        report = self.report()
        self.assertEqual(report["practice_completed"], 2)
        self.assertEqual(report["practice_questions"], 5)
        self.assertEqual(report["practice_answered"], 3)
        self.assertEqual(report["practice_correct"], 1)
        self.assertEqual(report["practice_accuracy"], 20)
        row, = report["practice_by_subject"]
        self.assertEqual((row["subject_id"], row["attempts"], row["correct"], row["questions"]),
                         (self.sid, 2, 1, 5))

    def test_subject_results_use_live_identity_and_keep_deleted_names_separate(self):
        self.practice(TODAY, correct=0)
        self.store.update_subject(self.sid, "Renamed")
        self.practice(TODAY - timedelta(days=8))
        rows = self.report("All time")["practice_by_subject"]
        self.assertEqual(rows, [dict(subject_id=self.sid, name="Renamed", attempts=2, questions=2, correct=1)])
        self.store.delete_subject(self.sid)
        self.sid = self.store.create_subject("Математика")
        self.store.create_question(self.sid, "New question?", ["yes", "no", "maybe", "never"], 0)
        self.practice(TODAY)
        report = self.report()
        rows = {row["subject_id"]: row for row in report["practice_by_subject"]}
        self.assertEqual(set(rows), {None, self.sid})
        self.assertEqual((rows[None]["name"], rows[None]["correct"]), ("Математика", 0))
        self.assertEqual((rows[self.sid]["name"], rows[self.sid]["correct"]), ("Математика", 1))
        self.assertEqual(report["daily"][-1]["practice"], 2)

    def test_in_progress_and_discarded_attempts_are_not_results(self):
        aid = self.store.start_practice(self.sid, 1)
        self.store.save_practice_answer(aid, 0, 0)
        self.assertEqual(self.report()["practice_completed"], 0)
        # A stale timestamp on a locally edited row must not override its in-progress status.
        with self.store.db:
            self.store.db.execute("UPDATE practice_attempts SET completed_at=? WHERE id=?",
                                  (local_noon(TODAY).isoformat(), aid))
        self.assertEqual(self.report()["practice_completed"], 0)
        self.store.discard_practice(aid)
        self.assertEqual(self.report()["practice_completed"], 0)

    def test_each_rating_counted_without_inventing_focus_or_accuracy(self):
        for rating in ["Again", "Again", "Hard", "Good", "Easy"]:
            self.review(TODAY, rating)
        report = self.report()
        self.assertEqual(report["rating_counts"], {"Again": 2, "Hard": 1, "Good": 1, "Easy": 1})
        self.assertEqual(report["reviews"], 5)
        self.assertEqual(report["focus_seconds"], 0)
        self.assertIsNone(report["practice_accuracy"])

    def test_full_history_is_counted_beyond_ui_history_limit(self):
        for _ in range(23):
            self.review(TODAY)
            self.practice(TODAY)
        self.assertEqual(len(self.store.flashcard_history()), 20)
        self.assertEqual(len(self.store.practice_history()), 20)
        self.assertEqual(self.report()["reviews"], 23)
        self.assertEqual(self.report()["practice_completed"], 23)

    def test_deleting_sources_keeps_historical_totals(self):
        self.focus(TODAY, 75)
        self.practice(TODAY)
        cid = self.review(TODAY)
        self.store.delete_flashcard(cid, 1)
        self.store.delete_deck(self.did)
        self.store.delete_subject(self.sid)
        report = self.report()
        self.assertEqual((report["focus_seconds"], report["practice_correct"], report["reviews"]), (75, 1, 1))
        self.assertIsNone(report["focus_by_subject"][0]["subject_id"])
        self.assertEqual(report["focus_by_subject"][0]["name"], "Математика")

    def test_focus_subjects_use_live_identity_and_keep_legacy_unassigned(self):
        self.focus(TODAY)
        self.store.update_subject(self.sid, "Renamed")
        self.focus(TODAY, name="Renamed")
        with self.store.db:
            self.store.db.execute("INSERT INTO sessions(day,seconds) VALUES (?,?)", (TODAY.isoformat(), 10))
        rows = self.report()["focus_by_subject"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["name"], "Renamed")
        self.assertEqual(rows[0]["seconds"], 120)
        self.assertIsNone(rows[1]["name"])
        self.assertEqual(sum(row["seconds"] for row in rows), 130)

    def test_zero_length_sessions_are_not_active_days(self):
        self.focus(TODAY, 0)
        self.assertEqual(self.report()["sessions"], 0)
        self.assertEqual(self.report()["focus_days"], 0)

    def test_utc_events_use_local_calendar_day(self):
        # Choose a UTC instant near midnight; derive the expected local date so
        # this exercises the system time zone on Linux, Windows and macOS.
        instant = datetime(2026, 11, 17, 0, 15, tzinfo=timezone.utc)
        expected = instant.astimezone().date()
        with patch("storage.utc_now", return_value=instant):
            cid = self.store.create_flashcard(self.did, "F", "B")
            self.store.rate_flashcard(cid, "Good", 0)
        report = self.report("Last 30 days")
        matching = [row for row in report["daily"] if row["reviews"]]
        self.assertEqual([row["day"] for row in matching], [expected.isoformat()])

    def test_practice_bucket_uses_completion_not_start(self):
        aid = self.practice(TODAY)
        with self.store.db:
            self.store.db.execute("UPDATE practice_attempts SET started_at=? WHERE id=?",
                                  (local_noon(TODAY - timedelta(days=60)).isoformat(), aid))
        self.assertEqual(self.report()["practice_completed"], 1)

    def test_topic_counts_and_latest_missed_result_follow_selected_period(self):
        self.practice(TODAY - timedelta(days=8), 1, 0)
        skipped = self.practice(TODAY - timedelta(days=1), 2, 0, answered=0)
        self.practice(TODAY - timedelta(days=2), 1, 0)  # Higher ID, earlier completion.
        self.practice(TODAY, 1, 1)
        self.practice(TODAY + timedelta(days=1), 1, 0)
        self.store.start_practice(self.sid, 1)
        row, = self.report()["practice_by_topic"]
        self.assertEqual((row["topic_name"], row["correct"], row["wrong"], row["unanswered"]),
                         (None, 1, 1, 2))
        self.assertEqual(row["review_attempt_id"], skipped)
        all_time, = self.report("All time")["practice_by_topic"]
        self.assertEqual(all_time["wrong"], 2)

    def test_topic_map_uses_item_snapshots_and_separates_recreated_subject(self):
        subject = self.store.create_subject("Data structures")
        stack = self.store.create_topic(subject, "Stack")
        queue = self.store.create_topic(subject, "Queue")
        for topic in (stack, queue):
            self.store.create_question(subject, f"Question {topic}?", ["yes", "no", "maybe", "never"], 0,
                                       topic_id=topic)
        with patch("storage.utc_now", return_value=local_noon(TODAY)):
            attempt = self.store.start_practice(subject, 2)
            for item in self.store.practice_items(attempt):
                self.store.save_practice_answer(attempt, item["position"], int(item["topic_name"] == "Stack"))
            self.store.complete_practice(attempt)
        current = {row["topic_name"]: row for row in self.report()["practice_by_topic"]}
        self.assertEqual(current["Stack"]["practice_topic_id"], stack)
        self.assertEqual(current["Queue"]["practice_topic_id"], queue)
        question = next(row for row in self.store.questions(subject) if row["topic_id"] == queue)
        self.store.delete_question(question["id"])
        empty_topic = next(row for row in self.report()["practice_by_topic"] if row["topic_name"] == "Queue")
        self.assertEqual(empty_topic["bank_topic_id"], queue)
        self.assertIsNone(empty_topic["practice_topic_id"])
        self.store.update_topic(stack, "Renamed stack")
        renamed = {row["topic_name"]: row for row in self.report()["practice_by_topic"]}
        self.assertIsNone(renamed["Stack"]["practice_topic_id"])
        self.assertIsNone(renamed["Stack"]["bank_topic_id"])
        self.store.delete_subject(subject)
        replacement = self.store.create_subject("Data structures")
        replacement_topic = self.store.create_topic(replacement, "Stack")
        self.store.create_question(replacement, "New question?", ["yes", "no", "maybe", "never"], 0,
                                   topic_id=replacement_topic)
        with patch("storage.utc_now", return_value=local_noon(TODAY)):
            new_attempt = self.store.start_practice(replacement, 1)
            self.store.save_practice_answer(new_attempt, 0, 0)
            self.store.complete_practice(new_attempt)
        rows = {(row["subject_id"], row["topic_name"]): row for row in self.report()["practice_by_topic"]}
        self.assertEqual(set(rows), {(None, "Stack"), (None, "Queue"), (replacement, "Stack")})
        self.assertEqual(rows[None, "Stack"]["review_attempt_id"], attempt)
        self.assertIsNone(rows[None, "Stack"]["practice_topic_id"])
        self.assertIsNone(rows[None, "Stack"]["bank_topic_id"])
        self.assertEqual(rows[None, "Queue"]["correct"], 1)
        self.assertIsNone(rows[replacement, "Stack"]["review_attempt_id"])
        self.assertEqual(rows[replacement, "Stack"]["practice_topic_id"], replacement_topic)

    def test_report_is_read_only_and_schema_unchanged(self):
        self.review(TODAY)
        changes = self.store.db.total_changes
        for period in ["Last 7 days", "Last 30 days", "All time"]:
            self.report(period)
        self.assertEqual(changes, self.store.db.total_changes)
        self.assertEqual(self.store.db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION)
        self.assertFalse(self.store.db.in_transaction)
        with self.assertRaises(ValueError):
            self.report("Last 8 days")

    def test_snapshot_is_consistent_during_concurrent_write(self):
        self.store.db.execute("PRAGMA journal_mode=WAL")
        self.focus(TODAY)
        other = Store(self.path)
        self.addCleanup(other.close)
        fired = []
        def trace(sql):
            if "SELECT study_local_day(a.completed_at" in sql and not fired:
                fired.append(True)
                with other.db:
                    other.db.execute("INSERT INTO sessions(day,seconds) VALUES (?,?)", (TODAY.isoformat(), 90))
                with patch("storage.utc_now", return_value=local_noon(TODAY)):
                    added_attempt = other.start_practice(self.sid, 1)
                    other.complete_practice(added_attempt)
        self.store.db.set_trace_callback(trace)
        try:
            report = self.report()
        finally:
            self.store.db.set_trace_callback(None)
        self.assertTrue(fired)
        self.assertEqual(report["focus_seconds"], 60)
        self.assertEqual(sum(row["seconds"] for row in report["focus_by_subject"]), 60)
        self.assertEqual(report["practice_by_topic"], [])
        self.assertEqual(report["practice_by_subject"], [])
        self.assertFalse(report["has_practice_history"])
        latest = self.report()
        self.assertEqual(latest["focus_seconds"], 150)
        self.assertTrue(latest["has_practice_history"])
        self.assertEqual(latest["practice_by_topic"][0]["unanswered"], 1)

    def test_query_failure_rolls_back_read_transaction_and_can_retry(self):
        self.store.db.set_authorizer(lambda action, *_: sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_READ else sqlite3.SQLITE_OK)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                self.report()
        finally:
            self.store.db.set_authorizer(None)
        self.assertFalse(self.store.db.in_transaction)
        self.assertEqual(self.report()["sessions"], 0)

    def test_duration_keeps_seconds(self):
        self.assertEqual(duration(5), "0m 5s")
        self.assertEqual(duration(3665), "1h 1m 5s")


if __name__ == "__main__":
    unittest.main()
