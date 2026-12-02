"""Regression coverage for the 2 December 2026 full repository review (F52)."""
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'soskuska'))
from backup import PreparedBackup, create_backup
from preferences import DEFAULTS
from storage import Store

FIXTURES = Path(__file__).parent / 'fixtures'
CATALOGS = Path(__file__).resolve().parents[1] / 'soskuska' / 'i18n'


class StoreConcurrencyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'data.sqlite3'
        self.store = Store(self.path)
        self.addCleanup(self.store.close)

    def test_create_checks_relationships_inside_write_transaction(self):
        subject_id = self.store.create_subject('Math')
        original_subject = self.store.subject

        with closing(sqlite3.connect(self.path, timeout=0)) as other:
            def checked_subject(identity):
                try:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
                        other.execute('BEGIN IMMEDIATE')
                finally:
                    other.rollback()
                return original_subject(identity)

            with patch.object(self.store, 'subject', side_effect=checked_subject):
                with self.subTest(operation='topic'):
                    self.store.create_topic(subject_id, 'New topic')
                with self.subTest(operation='question'):
                    self.store.create_question(subject_id, 'What is a limit?', ['A', 'B', 'C', 'D'], 0)

    def test_current_schema_open_does_not_need_a_writer_lock(self):
        connect = sqlite3.connect
        self.store.db.execute('BEGIN IMMEDIATE')
        try:
            with patch('storage.sqlite3.connect', side_effect=lambda *a, **k: connect(*a, timeout=0, **k)):
                with closing(Store(self.path)) as second:
                    self.assertEqual(second.subjects(), [])
        finally:
            self.store.db.rollback()

    def test_tutor_history_sorts_by_instant_across_offsets(self):
        earlier = self.store.begin_tutor_turn(None, 'http://127.0.0.1:11434', 'm', 'Earlier', 'English')
        later = self.store.begin_tutor_turn(None, 'http://127.0.0.1:11434', 'm', 'Later', 'English')
        tied = self.store.begin_tutor_turn(None, 'http://127.0.0.1:11434', 'm', 'Same time', 'English')
        with self.store.db:
            self.store.db.executemany('UPDATE tutor_conversations SET updated_at=? WHERE id=?', (
                ('2026-01-02T03:00:00+05:00', earlier['id']),
                ('2026-01-01T23:00:00+00:00', later['id']),
                ('2026-01-01T20:00:00-03:00', tied['id']),
            ))
        self.assertEqual([row['id'] for row in self.store.tutor_conversations()],
                         [tied['id'], later['id'], earlier['id']])


class BackupReadSafetyTests(unittest.TestCase):
    """F52-08: a backup must not bring in values the app cannot read back."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.active = self.folder / 'active.sqlite3'
        self.copy = self.folder / 'backup.sqlite3'
        self.store = Store(self.active)
        self.addCleanup(self.store.close)
        s = self.store
        sid = s.create_subject('Algebra', 'Linear part', exam_date='2030-12-01')
        tid = s.create_topic(sid, 'Limits')
        s.create_question(sid, 'Question?', ['A', 'B', 'C', 'D'], 1, topic_id=tid, explanation='Because')
        s.add_session(75, sid, 'Algebra')
        attempt = s.start_practice(sid, 1)
        s.save_practice_answer(attempt, 0, 1)
        s.complete_practice(attempt)
        deck = s.create_deck(sid, 'Deck', 'Cards')
        card = s.create_flashcard(deck, 'Front', 'Back')
        s.rate_flashcard(card, 'Good', 0)
        s.save_preferences(dict(DEFAULTS, focus_minutes=25), expected_revision=0)
        create_backup(self.active, self.copy)

    def edited(self, label, *statements):
        """Return a copy of the backup with the statements applied; each must change a row."""
        path = self.folder / f'{label}.sqlite3'
        with closing(sqlite3.connect(self.copy)) as source, closing(sqlite3.connect(path)) as target:
            source.backup(target)
        with closing(sqlite3.connect(path)) as db, db:
            for sql in statements:
                self.assertGreaterEqual(db.execute(sql).rowcount, 1, sql)
        return path

    def prepare(self, path):
        prepared = PreparedBackup(path, self.active)
        prepared.close()

    def test_unmodified_backup_is_accepted(self):
        self.prepare(self.edited('same', "UPDATE subjects SET description=description"))

    def test_padded_exam_date_is_rejected(self):
        # date.fromisoformat('2030-12-01 ') raises when the Dashboard reads upcoming exams.
        for label, value in (('trailing', '2030-12-01 '), ('leading', ' 2030-12-01')):
            with self.subTest(label), self.assertRaisesRegex(ValueError, 'exam date'):
                self.prepare(self.edited(label, f"UPDATE subjects SET exam_date='{value}'"))

    def test_names_and_texts_with_extra_spaces_stay_accepted(self):
        # Decided on 2 December 2026: reject only what breaks reads. Padded names and texts
        # keep the name domain accepted since the focus-recovery review (22 November 2026).
        changes = {
            'subject-name': "UPDATE subjects SET name='  Algebra'",
            'subject-description': "UPDATE subjects SET description='Linear part '",
            'topic-name': "UPDATE topics SET name='Limits '",
            'question-prompt': "UPDATE questions SET prompt='Question?  '",
            'question-option': "UPDATE questions SET option_a=' A'",
            'question-explanation': "UPDATE questions SET explanation='Because '",
            'practice-item-prompt': "UPDATE practice_items SET prompt='Question?  '",
            'deck-name': "UPDATE decks SET name='Deck '",
            'deck-description': "UPDATE decks SET description=' Cards'",
            'card-front': "UPDATE flashcards SET front='Front '",
            'review-back': "UPDATE review_events SET back=' Back'",
        }
        for label, sql in changes.items():
            with self.subTest(label):
                self.prepare(self.edited(label, sql))

    def test_session_seconds_that_would_overflow_totals_are_rejected(self):
        path = self.edited('seconds', "INSERT INTO sessions(day,seconds) VALUES('2026-01-01',9223372036854775000)")
        with self.assertRaisesRegex(ValueError, 'study time'):
            self.prepare(path)

    def test_long_but_real_session_is_still_accepted(self):
        # Sessions predate the three-hour focus limit; old history may hold longer ones.
        self.prepare(self.edited('long', "INSERT INTO sessions(day,seconds) VALUES('2026-01-01',86400)"))

    def test_counters_at_the_integer_limit_are_rejected(self):
        # F52-19: the next save, rating or insert would overflow SQLite's 64-bit integer.
        top = 2**63 - 1
        changes = {
            'preferences-revision': (f"UPDATE preferences SET revision={top}", 'invalid preferences'),
            'card-revision': (f"UPDATE flashcards SET revision={top}", 'card counter'),
            'card-review-count': (f"UPDATE flashcards SET review_count={top}", 'card counter'),
            'id-sequence': (f"UPDATE sqlite_sequence SET seq={top} WHERE name='subjects'", 'ID sequence'),
        }
        for label, (sql, message) in changes.items():
            with self.subTest(label), self.assertRaisesRegex(ValueError, message):
                self.prepare(self.edited(label, sql))

    def test_every_new_refusal_message_is_translated(self):
        # The backup panel shows these through the UI catalog; a message without a key stays English.
        catalogs = {code: json.loads((CATALOGS / f'{code}.json').read_text(encoding='utf-8'))
                    for code in ('en', 'cs', 'sk', 'ru')}
        top = 2**63 - 1
        changes = {
            'exam-date': "UPDATE subjects SET exam_date='2030-12-01 '",
            'seconds': "INSERT INTO sessions(day,seconds) VALUES('2026-01-01',9223372036854775000)",
            'card-revision': f"UPDATE flashcards SET revision={top}",
            'preferences-revision': f"UPDATE preferences SET revision={top}",
            'id-sequence': f"UPDATE sqlite_sequence SET seq={top} WHERE name='subjects'",
        }
        for label, sql in changes.items():
            with self.subTest(label):
                with self.assertRaises(ValueError) as refused:
                    self.prepare(self.edited(f'message-{label}', sql))
                message = str(refused.exception)
                missing = [code for code, catalog in catalogs.items() if message not in catalog]
                self.assertEqual(missing, [], f'{message!r} has no key in {missing}')

    def test_a_large_revision_in_review_history_is_harmless_and_accepted(self):
        # History rows are never incremented, so a large copied revision breaks nothing.
        self.prepare(self.edited('history', f"UPDATE review_events SET card_revision={2**63 - 1}"))

    def test_large_but_usable_counters_are_still_accepted(self):
        changes = {
            'preferences-revision': "UPDATE preferences SET revision=1000000",
            'card-revision': "UPDATE flashcards SET revision=1000000",
            'id-sequence': "UPDATE sqlite_sequence SET seq=1000000 WHERE name='subjects'",
        }
        for label, sql in changes.items():
            with self.subTest(label):
                self.prepare(self.edited(label, sql))


class MigratedFixtureBackupTests(unittest.TestCase):
    """Data written by every earlier schema must still pass backup validation after migration."""

    def test_each_frozen_schema_validates_after_migration(self):
        for fixture in sorted(FIXTURES.glob('schema_v*.sql')):
            with self.subTest(fixture.name), tempfile.TemporaryDirectory() as folder:
                active = Path(folder) / 'old.sqlite3'
                with closing(sqlite3.connect(active)) as db:
                    db.executescript(fixture.read_text(encoding='utf-8'))
                Store(active).close()
                copy = Path(folder) / 'backup.sqlite3'
                create_backup(active, copy)
                PreparedBackup(copy, active).close()


if __name__ == '__main__':
    unittest.main()
