"""Read the text layer of a PDF for the notes editor (no Tk, no SQLite, no OCR).

Runs inside the isolated pdf helper process (pdf_text_worker.py), so a damaged
or hostile file can only stall or crash that process, which the panel kills
after its timeout.
"""
import re
import time
from pathlib import Path

from note_generation import MAX_NOTES
from pypdf import PdfReader
from pypdf.errors import DependencyError, FileNotDecryptedError

MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 500
TIME_LIMIT = 40  # Seconds; the panel kills the helper at 60, so return what was read before that.

SURROGATES = re.compile(r'[\ud800-\udfff]')
CONTROL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f​﻿]')
SPACES = re.compile(r'[ \t  -  　]+')
BLANK_LINES = re.compile(r'\n{3,}')


class PdfTextError(ValueError):
    """A message the panel shows as is (after translation)."""


def normalize(text):
    """Tidy extracted text: one space between words, at most one blank line."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\f', '\n')
    text = CONTROL.sub('', text)
    # pypdf can decode broken font maps to lone surrogates, which Tk cannot display.
    text = SURROGATES.sub('\ufffd', text)
    lines = [SPACES.sub(' ', line).strip() for line in text.split('\n')]
    return BLANK_LINES.sub('\n\n', '\n'.join(lines)).strip()


def cut(text, limit):
    """Cut at a word boundary at or before limit characters."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    space = max(head.rfind(' '), head.rfind('\n'))
    return (head[:space] if space > limit - 200 else head).rstrip()


def extract_text(path, limit=MAX_NOTES, *, time_limit=TIME_LIMIT):
    """Return {'text', 'pages', 'read_pages', 'truncated', 'stopped'} or raise PdfTextError.

    'stopped' says why text was left out: 'characters', 'pages' (page or time limit) or None.
    """
    path = Path(path)
    try:
        size = path.stat().st_size
        with path.open('rb') as source:
            head = source.read(1024)
    except OSError as exc:
        raise PdfTextError('The PDF could not be opened.') from exc
    if size > MAX_BYTES:
        raise PdfTextError('The PDF is larger than 20 MiB. Split it or copy the part you need.')
    if b'%PDF-' not in head:
        raise PdfTextError('This file is not a PDF.')
    try:
        reader = PdfReader(path, strict=False)
        if reader.is_encrypted:
            try:
                opened = reader.decrypt('')
            except (DependencyError, NotImplementedError) as exc:
                raise PdfTextError('This PDF is encrypted. Save an unprotected copy, then load it again.') from exc
            if not opened:
                raise PdfTextError('This PDF is protected with a password. Save an unprotected copy, then load it again.')
        count = len(reader.pages)
        parts = []; length = 0; read = 0; deadline = time.monotonic() + time_limit
        for page in reader.pages[:MAX_PAGES]:
            if length > limit or (read and time.monotonic() > deadline):
                break
            text = normalize(page.extract_text() or '')
            read += 1
            if text:
                parts.append(text); length += len(text) + 2
    except PdfTextError:
        raise
    except (FileNotDecryptedError, DependencyError) as exc:
        raise PdfTextError('This PDF is encrypted. Save an unprotected copy, then load it again.') from exc
    except Exception as exc:
        # pypdf raises many types on damaged files (also zlib, struct and arithmetic
        # errors); none of them may reach the user as raw text.
        raise PdfTextError('The PDF could not be read. It may be damaged.') from exc
    text = '\n\n'.join(parts)
    if not text:
        if count == 0:
            raise PdfTextError('The PDF has no pages.')
        raise PdfTextError('No text found in this PDF. Scanned pages are images; SOSkúška does not read text from images.')
    kept = cut(text, limit)
    stopped = 'characters' if len(kept) < len(text) else 'pages' if read < count else None
    return {'text': kept, 'pages': count, 'read_pages': read, 'truncated': stopped is not None, 'stopped': stopped}
