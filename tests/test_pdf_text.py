"""PDF text for the notes editor: extraction, limits, errors and the isolated helper."""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'soskuska'))
sys.path.insert(0, str(ROOT / 'tests'))
import pdf_text
from pdf_fixture import encrypt_pdf, make_pdf
from pdf_text import PdfTextError, cut, extract_text, normalize
from worker_command import worker_command
from worker_job import WorkerJob


class PdfTextTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)

    def write(self, data, name='notes.pdf'):
        path = Path(self.folder.name) / name
        path.write_bytes(data)
        return path

    def test_text_of_every_page_is_joined_and_tidied(self):
        path = self.write(make_pdf(['Queues  are   FIFO (first in).\nStacks are LIFO.', '', 'Café costs 1,5 EUR.']))
        result = extract_text(path)
        self.assertEqual(result['text'], 'Queues are FIFO (first in).\nStacks are LIFO.\n\nCafé costs 1,5 EUR.')
        self.assertEqual((result['pages'], result['read_pages'], result['truncated'], result['stopped']), (3, 3, False, None))

    def test_normalize_keeps_lines_and_drops_controls(self):
        self.assertEqual(normalize('a\u00a0\tb\r\n\r\n\r\n\x07c\u200b \fd'), 'a b\n\nc\nd')
        # Lone surrogates from broken font maps would make Tk refuse the whole text.
        self.assertEqual(normalize('a\ud800b'), 'a\ufffdb')

    def test_long_text_is_cut_at_a_word_and_flagged(self):
        pages = [' '.join(['word%d' % n for n in range(400)]) for _ in range(10)]
        result = extract_text(self.write(make_pdf(pages)))
        self.assertTrue(result['truncated']); self.assertEqual(result['stopped'], 'characters')
        self.assertLessEqual(len(result['text']), pdf_text.MAX_NOTES)
        self.assertRegex(result['text'], r'word\d+$')  # Never half a word.
        self.assertLess(result['read_pages'], 10)  # Stops reading once the limit is reached.
        self.assertEqual(cut('aaa bbb', 5), 'aaa')

    def test_extraction_stops_inside_page_and_keeps_extracted_text(self):
        path = self.write(make_pdf(['first page']))

        reached_end = []

        def extract(*, visitor_text=lambda *_: None, visitor_operand_before=None):
            try:  # As in pypdf's nested form handler.
                visitor_text('first page ', None, None, None, None)
                visitor_text('word ' * 20_000, None, None, None, None)
            except Exception:
                pass
            reached_end.append(True)
            return 'first page ' + 'word ' * 20_000

        page = SimpleNamespace(extract_text=extract)
        reader = SimpleNamespace(is_encrypted=False, pages=[page])
        with patch.object(pdf_text, 'PdfReader', return_value=reader):
            result = extract_text(path, limit=30)

        self.assertEqual(reached_end, [])
        self.assertEqual(result['stopped'], 'characters')
        self.assertEqual(result['read_pages'], 1)
        self.assertEqual(result['text'], 'first page word word word')

    def test_xobject_budget_keeps_text_before_partial_page(self):
        path = self.write(make_pdf(['first page']))

        def extract(*, visitor_text=lambda *_: None, visitor_operand_before=lambda *_: None):
            visitor_text('Introduction', None, None, None, None)
            for _ in range(3):
                visitor_operand_before(b'Do', [], None, None)
            return 'Introduction and appendix'

        page = SimpleNamespace(extract_text=extract)
        reader = SimpleNamespace(is_encrypted=False, pages=[page])
        with patch.object(pdf_text, 'PdfReader', return_value=reader), patch.object(pdf_text, 'MAX_PAGE_XOBJECTS', 2):
            result = extract_text(path)

        self.assertEqual(result['stopped'], 'complexity')
        self.assertEqual(result['text'], 'Introduction')

    def test_pypdf_keeps_text_when_stopped_inside_a_form(self):
        text = 'These are ordinary notes from the first study session.'
        path = self.write(make_pdf([text, 'Another page'], use_form=True))
        self.assertEqual(extract_text(path)['text'], text + '\n\nAnother page')
        with patch.object(pdf_text, 'MIN_PAGE_TEXT_BUDGET', 8):
            result = extract_text(path, limit=8)
        self.assertEqual((result['text'], result['read_pages'], result['stopped']),
                         ('These', 1, 'characters'))

    def test_pages_beyond_the_page_limit_are_not_read(self):
        with patch.object(pdf_text, 'MAX_PAGES', 2):
            result = extract_text(self.write(make_pdf(['one', 'two', 'three'])))
        self.assertEqual((result['text'], result['read_pages'], result['stopped']), ('one\n\ntwo', 2, 'pages'))

    def test_slow_pdf_returns_the_pages_read_before_the_time_limit(self):
        # A deadline already in the past: Windows' monotonic clock ticks only every ~15 ms,
        # so time_limit=0 could still read every page of a tiny PDF.
        result = extract_text(self.write(make_pdf(['one', 'two', 'three'])), time_limit=-1)
        self.assertEqual((result['text'], result['read_pages'], result['pages'], result['stopped']), ('one', 1, 3, 'pages'))

    def test_any_parser_failure_becomes_the_damaged_message(self):
        path = self.write(make_pdf(['text']))
        for error in (ZeroDivisionError('float division by zero'), OverflowError('big'), MemoryError()):
            with self.subTest(type(error).__name__), patch.object(pdf_text, 'PdfReader', side_effect=error):
                with self.assertRaisesRegex(PdfTextError, '^The PDF could not be read. It may be damaged.$'):
                    extract_text(path)

    def test_clear_errors_for_files_that_have_no_usable_text(self):
        cases = {
            'password': (encrypt_pdf(make_pdf(['secret notes']), 'secret'), 'protected with a password'),
            'scanned': (make_pdf(['', '']), 'No text found'),
            'empty': (make_pdf([]), 'no pages'),
            'damaged': (b'%PDF-1.4\n' + b'\x00garbage' * 50, 'may be damaged'),
            'text': (b'just some notes', 'not a PDF'),
        }
        for name, (data, message) in cases.items():
            with self.subTest(name), self.assertRaises(PdfTextError) as caught:
                extract_text(self.write(data, name + '.pdf'))
            self.assertIn(message, str(caught.exception))
        with self.assertRaisesRegex(PdfTextError, '^The PDF could not be opened.$'):
            extract_text(Path(self.folder.name) / 'missing.pdf')

    def test_owner_only_encryption_is_readable(self):
        path = self.write(encrypt_pdf(make_pdf(['Open notes']), ''))
        self.assertEqual(extract_text(path)['text'], 'Open notes')

    def test_size_limit_is_checked_before_parsing(self):
        path = self.write(make_pdf(['tiny']))
        with patch.object(pdf_text, 'MAX_BYTES', 10), patch.object(pdf_text, 'PdfReader') as reader:
            with self.assertRaisesRegex(PdfTextError, '20 MiB'):
                extract_text(path)
        reader.assert_not_called()


class PdfHelperTests(unittest.TestCase):
    def run_job(self, command, timeout=20):
        job = WorkerJob(command, timeout=timeout)
        deadline = time.monotonic() + 30
        while (result := job.poll()) is None:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        return result

    def test_helper_returns_text_and_invalid_states_as_json(self):
        with tempfile.TemporaryDirectory() as folder:
            good = Path(folder) / 'Poznámky ž.pdf'; good.write_bytes(make_pdf(['Hello notes']))
            bad = Path(folder) / 'scan.pdf'; bad.write_bytes(make_pdf(['']))
            with patch.object(sys, 'frozen', False, create=True):
                self.assertEqual(self.run_job(worker_command('pdf', 'text', good)),
                                 {'state': 'done', 'value': {'text': 'Hello notes', 'pages': 1, 'read_pages': 1, 'truncated': False, 'stopped': None}})
                result = self.run_job(worker_command('pdf', 'text', bad))
            self.assertEqual(result['state'], 'invalid'); self.assertIn('No text found', result['value'])
            entry = subprocess.run([sys.executable, str(ROOT / 'soskuska/worker_entry.py'), 'pdf', 'text', str(good)],
                                   capture_output=True, check=True, timeout=20)
            self.assertEqual(json.loads(entry.stdout)['value']['text'], 'Hello notes')

    def test_pdf_helper_stays_headless(self):
        code = "import sys, pdf_text_worker; assert 'tkinter' not in sys.modules and 'customtkinter' not in sys.modules"
        subprocess.run([sys.executable, '-c', code], cwd=ROOT / 'soskuska', check=True, timeout=20)

    def test_job_is_killed_after_its_timeout_and_reports_unknown(self):
        job = WorkerJob([sys.executable, '-c', 'import time; time.sleep(30)'], timeout=0.2)
        deadline = time.monotonic() + 10
        while (result := job.poll()) is None:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        self.assertEqual(result, {'state': 'unknown'})

    def test_killed_job_is_reaped_without_waiting(self):
        job = WorkerJob([sys.executable, '-c', 'import time; time.sleep(30)'])
        self.assertFalse(job.reaped())
        job.kill()
        deadline = time.monotonic() + 10
        while not job.reaped():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        self.assertTrue(job.output.closed)

    def test_launch_failure_closes_the_output_file(self):
        with patch('worker_job.tempfile.TemporaryFile') as temporary, self.assertRaises(OSError):
            WorkerJob([str(ROOT / 'missing-helper-binary')])
        temporary.return_value.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
