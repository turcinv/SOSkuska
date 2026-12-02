"""Read the text layer of a PDF for the notes editor (no Tk, no SQLite, no OCR).

Runs inside the isolated pdf helper process (pdf_text_worker.py), so a damaged
or hostile file can only stall or crash that process. The helper's watchdog
returns what was read before its hard deadline, and the panel kills it after
its own timeout.
"""
import re
import stat
import time
from pathlib import Path

import pypdf
from note_generation import MAX_NOTES
from pypdf import PdfReader
from pypdf.errors import DependencyError, FileNotDecryptedError, LimitReachedError

MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 500
TIME_LIMIT = 40  # Seconds between pages; the helper's watchdog stops at HARD_LIMIT.
HARD_LIMIT = 45  # The panel kills the helper at 60 s.
# A small file can decompress to gigabytes (2.75 GB peak for a 128 KB page, review
# of 2 December 2026). A page whose content decodes past this limit is skipped, not
# the whole PDF: dense plots can reach a few MB, text pages far less.
STREAM_LIMIT = 8_000_000
MAX_PAGE_XOBJECTS = 512
MIN_PAGE_TEXT_BUDGET = 64_000  # Leave room for whitespace removed by normalize().
LIMITS = dict(zlib_maximum_output_length=STREAM_LIMIT, array_based_stream_maximum_output_length=STREAM_LIMIT,
              lzw_maximum_output_length=STREAM_LIMIT, run_length_maximum_output_length=STREAM_LIMIT,
              brotli_maximum_output_length=STREAM_LIMIT)  # Decoded output only; raw image streams stay readable.

SURROGATES = re.compile('[\ud800-\udfff]')
CONTROL = re.compile('[\x00-\x08\x0b-\x1f\x7f​﻿]')
SPACES = re.compile('[ \t  -  　]+')
BLANK_LINES = re.compile(r'\n{3,}')

NO_TEXT = 'No text found in this PDF. Scanned pages are images; SOSkúška does not read text from images.'
NO_TEXT_READ = 'No text found in the pages read before the page or time limit. Split the PDF or copy the part you need.'
TOO_LARGE = 'The PDF pages are too large to read. Copy the text you need instead.'
TOO_SLOW = 'Reading the PDF took too long or stopped unexpectedly. Your notes are unchanged.'


class PdfTextError(ValueError):
    """A message the panel shows as is (after translation)."""


class _PageLimit(BaseException):
    """Unwind nested forms, where pypdf catches ordinary exceptions."""


def normalize(text):
    """Tidy extracted text: one space between words, at most one blank line."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\f', '\n')
    text = CONTROL.sub('', text)
    # pypdf can decode broken font maps to lone surrogates, which Tk cannot display.
    text = SURROGATES.sub('�', text)
    lines = [SPACES.sub(' ', line).strip() for line in text.split('\n')]
    return BLANK_LINES.sub('\n\n', '\n'.join(lines)).strip()


def cut(text, limit):
    """Cut at a word boundary at or before limit characters."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    space = max(head.rfind(' '), head.rfind('\n'))
    return (head[:space] if space > limit - 200 else head).rstrip()


def assemble(progress, limit=MAX_NOTES):
    """Build the result from the pages read so far, or raise PdfTextError.

    progress: {'parts': [page texts], 'read': pages read, 'count': pages in the PDF or None
    while it is still being opened, 'skipped': pages over the size limit}.
    The helper's watchdog uses it too, for a PDF that is still being read.
    """
    parts = list(progress['parts']); read = progress['read']; count = progress['count']
    text = '\n\n'.join(parts)
    if not text:
        if count is None:
            raise PdfTextError(TOO_SLOW)  # The watchdog fired while the PDF was still opening.
        if count == 0:
            raise PdfTextError('The PDF has no pages.')
        if progress.get('skipped') or progress.get('stopped') == 'complexity':
            raise PdfTextError(TOO_LARGE)
        raise PdfTextError(NO_TEXT_READ if read < count else NO_TEXT)
    kept = cut(text, limit)
    stopped = progress.get('stopped')
    if len(kept) < len(text):
        stopped = 'characters'
    elif stopped is None and read < count:
        stopped = 'pages'
    return {'text': kept, 'pages': count, 'read_pages': read, 'truncated': stopped is not None, 'stopped': stopped}


def extract_text(path, limit=MAX_NOTES, *, time_limit=TIME_LIMIT, progress=None):
    """Return {'text', 'pages', 'read_pages', 'truncated', 'stopped'} or raise PdfTextError.

    'stopped' says why text was left out: 'characters', 'pages' (page or time
    limit), 'complexity' (too much extraction work on one page) or None.
    progress, if given, is filled page by page so a watchdog can return a partial result.
    """
    progress = progress if progress is not None else {}
    progress.update(parts=[], read=0, count=None, skipped=0, stopped=None)
    path = Path(path)
    try:
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise PdfTextError('This file is not a PDF.')  # A FIFO or device would block open().
        with path.open('rb') as source:
            head = source.read(1024)
    except OSError as exc:
        raise PdfTextError('The PDF could not be opened.') from exc
    if info.st_size > MAX_BYTES:
        raise PdfTextError('The PDF is larger than 20 MiB. Split it or copy the part you need.')
    if b'%PDF-' not in head:
        raise PdfTextError('This file is not a PDF.')
    try:
        with pypdf.apply_configuration(**LIMITS):  # This call only; other pypdf users are unaffected.
            return _read(path, limit, time_limit, progress)
    except PdfTextError:
        raise
    except (FileNotDecryptedError, DependencyError) as exc:
        raise PdfTextError('This PDF is encrypted. Save an unprotected copy, then load it again.') from exc
    except Exception as exc:
        # pypdf raises many types on damaged files (also zlib, struct, arithmetic and
        # its own limit errors); none of them may reach the user as raw text.
        raise PdfTextError('The PDF could not be read. It may be damaged.') from exc


def _read_page(page, remaining):
    chunks = []
    budget = max(MIN_PAGE_TEXT_BUDGET, 4 * (remaining + 1))
    xobjects = 0

    def collect(text, *_):
        nonlocal budget
        if not text:
            return
        chunks.append(text[:budget])
        budget -= len(text)
        if budget < 0:
            raise _PageLimit

    def count_xobjects(operator, *_):
        nonlocal xobjects
        if operator == b'Do':
            xobjects += 1
            if xobjects > MAX_PAGE_XOBJECTS:
                raise _PageLimit

    try:
        text = page.extract_text(visitor_text=collect, visitor_operand_before=count_xobjects)
    except _PageLimit:
        return normalize(''.join(chunks)), 'complexity'
    return normalize(text or ''), None


def _read(path, limit, time_limit, progress):
    reader = PdfReader(path, strict=False)
    if reader.is_encrypted:
        try:
            opened = reader.decrypt('')
        except (DependencyError, NotImplementedError) as exc:
            # AES needs an optional crypto package that SOSkúška does not ship.
            raise PdfTextError('This PDF is encrypted. Save an unprotected copy, then load it again.') from exc
        if not opened:
            raise PdfTextError('This PDF is protected with a password. Save an unprotected copy, then load it again.')
    progress['count'] = len(reader.pages)
    length = 0; deadline = time.monotonic() + time_limit
    for page in reader.pages[:MAX_PAGES]:
        if length > limit or (progress['read'] and time.monotonic() > deadline):
            break
        try:
            text, stopped = _read_page(page, limit - length)
        except LimitReachedError:
            text, stopped = '', None
            progress['skipped'] += 1  # One oversized page; keep the others.
        if text:
            progress['parts'].append(text); length += len(text) + 2
        progress['read'] += 1
        if stopped:
            progress['stopped'] = stopped
            break
    return assemble(progress, limit)
