"""Retrying a completed test's wrong and unanswered questions."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'soskuska'))
from backup import PreparedBackup, create_backup
from practice import MissingPracticeError
from storage import Store


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'study.sqlite3'
        self.store = Store(self.path)
        self.addCleanup(self.store.close)
        self.sid = self.store.create_subject('Geography')
        self.questions = [self.store.create_question(self.sid, f'Capital {n}?', ['right', 'w1', 'w2', 'w3'], 0,
                                                     explanation=f'Because {n}') for n in range(4)]

    def finished(self, answers, minutes=None):
        """A completed test answered position by position (None = unanswered)."""
        attempt = self.store.start_practice(self.sid, len(answers), minutes=minutes)
        for position, answer in enumerate(answers):
            if answer is not None:
                self.store.save_practice_answer(attempt, position, answer)
        self.store.complete_practice(attempt)
        return attempt

    def test_retry_copies_only_missed_snapshots_and_keeps_the_original(self):
        source = self.finished([0, 2, None, 0], minutes=10)
        before = self.store.practice_items(source)
        retry = self.store.start_practice_retry(source)
        attempt = self.store.practice_attempt(retry)
        self.assertEqual((attempt['status'], attempt['question_count'], attempt['time_limit_minutes'], attempt['difficulty']),
                         ('in_progress', 2, 10, None))
        self.assertEqual((attempt['subject_name'], attempt['topic_name']), ('Geography', f'Retry of test {source}'))
        started = datetime.fromisoformat(attempt['started_at'])
        self.assertEqual(datetime.fromisoformat(attempt['deadline_at']) - started, timedelta(minutes=10))
        self.assertGreaterEqual(started, datetime.fromisoformat(self.store.practice_attempt(source)['completed_at']))
        items = self.store.practice_items(retry)
        missed = {item['prompt'] for item in before if item['selected_option'] != item['correct_option']}
        self.assertEqual({item['prompt'] for item in items}, missed)
        self.assertEqual([item['position'] for item in items], [0, 1])
        self.assertTrue(all(item['selected_option'] is None for item in items))
        original = {item['prompt']: item for item in before}
        for item in items:
            for key in ('question_id', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_option', 'explanation', 'difficulty', 'topic_name'):
                self.assertEqual(item[key], original[item['prompt']][key], key)
        self.assertEqual(self.store.practice_items(source), before)
        self.assertEqual(self.store.practice_attempt(source)['status'], 'completed')

    def test_retry_survives_deleted_questions_and_subject(self):
        source = self.finished([1, 1, 0, 0])
        for question in self.questions:
            self.store.delete_question(question)
        self.store.delete_subject(self.sid, self.store.subject_deletion_state(self.sid))
        retry = self.store.start_practice_retry(source)
        attempt = self.store.practice_attempt(retry)
        self.assertEqual((attempt['subject_id'], attempt['subject_name'], attempt['question_count']), (None, 'Geography', 2))
        self.assertTrue(all(item['question_id'] is None for item in self.store.practice_items(retry)))
        self.store.save_practice_answer(retry, 0, 0)
        done = self.store.complete_practice(retry)
        self.assertEqual((done['correct'], done['question_count']), (1, 2))
        self.assertEqual(len(self.store.practice_history()), 2)  # Original and retry are both in history.

    def test_refusals_leave_no_attempt(self):
        perfect = self.finished([0, 0])
        with self.assertRaisesRegex(ValueError, 'no wrong or unanswered'):
            self.store.start_practice_retry(perfect)
        missed = self.finished([None])
        running = self.store.start_practice(self.sid, 1)
        with self.assertRaisesRegex(ValueError, 'current test'):
            self.store.start_practice_retry(missed)
        with self.assertRaisesRegex(ValueError, 'completed test'):
            self.store.start_practice_retry(running)
        with self.assertRaises(MissingPracticeError):
            self.store.start_practice_retry(running + 100)
        count = self.store.db.execute('SELECT COUNT(*) FROM practice_attempts').fetchone()[0]
        self.assertEqual(count, 3)

    def test_backup_with_a_retry_validates(self):
        source = self.finished([1, None, 0, 0])
        retry = self.store.start_practice_retry(source)
        self.store.save_practice_answer(retry, 0, 0)
        self.store.complete_practice(retry)
        copy = Path(self.temp.name) / 'backup.sqlite3'
        create_backup(self.path, copy)
        prepared = PreparedBackup(copy, self.path)
        prepared.close()


if __name__ == '__main__':
    unittest.main()
