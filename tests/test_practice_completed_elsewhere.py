"""A test submitted in another window reports its saved result instead of a generic error."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'soskuska'))
from practice import PracticeCompletedError
from storage import Store


class CompletedElsewhereTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'study.sqlite3'
        self.one, self.two = Store(path), Store(path)
        self.addCleanup(self.one.close)
        self.addCleanup(self.two.close)
        sid = self.one.create_subject('Biology')
        for n in range(2):
            self.one.create_question(sid, f'Question {n}?', ['a', 'b', 'c', 'd'], 0)
        self.attempt = self.one.start_practice(sid, 2)
        self.one.save_practice_answer(self.attempt, 0, 1)
        self.two.complete_practice(self.attempt)

    def assert_completed_error(self, call, *args, **kwargs):
        with self.assertRaises(PracticeCompletedError) as raised:
            call(*args, **kwargs)
        self.assertEqual(raised.exception.attempt_id, self.attempt)
        self.assertIn('another window', str(raised.exception))

    def test_answer_move_and_discard_report_the_completed_attempt(self):
        self.assert_completed_error(self.one.save_practice_answer, self.attempt, 1, 2)
        self.assert_completed_error(self.one.set_practice_position, self.attempt, 1)
        self.assert_completed_error(self.one.discard_practice, self.attempt,
                                    expected_answers=self.one.practice_answers(self.attempt))

    def test_saved_result_is_unchanged_and_submit_stays_idempotent(self):
        for call in (lambda: self.one.save_practice_answer(self.attempt, 1, 2),
                     lambda: self.one.discard_practice(self.attempt)):
            with self.assertRaises(PracticeCompletedError):
                call()
        self.assertEqual(self.one.practice_answers(self.attempt), (1, None))
        self.assertEqual(self.one.complete_practice(self.attempt)['status'], 'completed')

    def test_a_missing_attempt_is_not_reported_as_completed(self):
        with self.assertRaises(ValueError) as raised:
            self.one.save_practice_answer(self.attempt + 100, 0, 1)
        self.assertNotIsInstance(raised.exception, PracticeCompletedError)


if __name__ == '__main__':
    unittest.main()
