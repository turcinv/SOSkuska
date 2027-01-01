"""'What to study today': one read snapshot and the suggestion order."""
import hashlib
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'soskuska'))
from storage import Store
from study_today import mochi_tip, plan

NOW = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
TODAY = date(2026, 12, 1)


class StudyTodayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'study.sqlite3'
        self.store = Store(self.path)
        self.addCleanup(self.store.close)

    def snapshot(self):
        with patch('storage.utc_now', return_value=NOW):
            return self.store.study_today(today=TODAY)

    def add_cards(self, deck, count, *, due=True):
        with patch('storage.utc_now', return_value=NOW if due else NOW + timedelta(days=5)):
            for n in range(count):
                self.store.create_flashcard(deck, f'Front {deck}-{n}', 'Back')

    def test_empty_database_suggests_nothing(self):
        data = self.snapshot()
        self.assertEqual((data['due_decks'], data['last_test'], data['exam']), ([], None, None))
        self.assertEqual(plan(data), [])

    def test_due_decks_most_due_first_and_total(self):
        sid = self.store.create_subject('Biology')
        small, big, later = (self.store.create_deck(sid, name) for name in ('Small', 'Big', 'Later'))
        self.add_cards(small, 2)
        self.add_cards(big, 5)
        self.add_cards(later, 3, due=False)
        data = self.snapshot()
        self.assertEqual([d['name'] for d in data['due_decks']], ['Big', 'Small'])
        item = plan(data)[0]
        self.assertIn('before you flip', mochi_tip([item]))
        self.assertEqual((item['kind'], item['deck_id'], item['due'], item['total_due'], item['decks']),
                         ('cards', big, 5, 7, 2))

    def test_latest_test_counts_wrong_and_unanswered_and_skips_perfect_tests(self):
        sid = self.store.create_subject('Chemistry')
        for n in range(3):
            self.store.create_question(sid, f'Question {n}?', ['a', 'b', 'c', 'd'], 0)
        first = self.store.start_practice(sid, 3)
        for position in range(3):
            self.store.save_practice_answer(first, position, 0)
        self.store.complete_practice(first)
        self.assertEqual(self.snapshot()['last_test']['missed'], 0)
        self.assertEqual([i['kind'] for i in plan(self.snapshot())], [])
        second = self.store.start_practice(sid, 3)
        self.store.save_practice_answer(second, 0, 1)  # Wrong; two left unanswered.
        self.store.complete_practice(second)
        self.store.delete_subject(sid, self.store.subject_deletion_state(sid))  # History keeps its snapshot.
        item = plan(self.snapshot())[0]
        self.assertIn('in your own words', mochi_tip([item]))
        self.assertEqual((item['kind'], item['attempt_id'], item['missed'], item['total'], item['subject']),
                         ('mistakes', second, 3, 3, 'Chemistry'))

    def test_mistakes_are_suggested_for_seven_days_only(self):
        snapshot = dict(today='2026-12-10', due_decks=[], exam=None,
                        last_test=dict(id=1, subject_name='Art', question_count=2, missed=1,
                                       completed_at='2026-12-03T12:00:00+00:00'))
        self.assertEqual([i['kind'] for i in plan(snapshot)], ['mistakes'])
        snapshot['last_test']['completed_at'] = '2026-12-01T12:00:00+00:00'
        self.assertEqual(plan(snapshot), [])

    def test_nearest_exam_with_material_and_urgent_exam_first(self):
        far = self.store.create_subject('History', exam_date='2026-12-20')
        near = self.store.create_subject('Physics', exam_date='2026-12-03')
        self.store.create_subject('Past', exam_date='2026-11-30')
        self.store.create_question(near, 'Force?', ['ma', 'mv', 'm/a', 'a/m'], 0)
        deck = self.store.create_deck(near, 'Formulas')
        self.add_cards(deck, 2)
        self.add_cards(deck, 1, due=False)
        data = self.snapshot()
        self.assertEqual((data['exam']['id'], data['exam']['question_count'], data['exam']['card_count'],
                          data['exam']['due_count']), (near, 1, 3, 2))
        items = plan(data)
        self.assertEqual([i['kind'] for i in items], ['exam', 'cards'])  # Two days away: urgent.
        self.assertEqual(items[0]['days'], 2)
        self.store.update_subject(near, 'Physics', exam_date='')
        later = plan(self.snapshot())
        self.assertEqual([i['kind'] for i in later], ['cards', 'exam'])
        self.assertEqual((later[1]['subject_id'], later[1]['days']), (far, 19))

    def test_snapshot_reads_without_writing(self):
        self.store.create_subject('Read only', exam_date='2026-12-10')
        self.store.close()
        before = hashlib.sha256(self.path.read_bytes()).hexdigest()
        store = Store.open_existing(self.path, readonly=True)
        try:
            with patch('storage.utc_now', return_value=NOW):
                store.study_today(today=TODAY)
        finally:
            store.close()
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), before)


if __name__ == '__main__':
    unittest.main()
