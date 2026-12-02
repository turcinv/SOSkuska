"""GUI check: Load text from PDF fills the AI drafting notes and sends nothing.

Disposable database; PDFs are built in test code; no model or network is used.
"""
import argparse
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

from app import Dashboard
from storage import Store
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from pdf_fixture import encrypt_pdf, make_pdf

import worker_command as worker_module


def inside(widget, container):
    left, right = widget.winfo_rootx(), widget.winfo_rootx() + widget.winfo_width()
    assert container.winfo_rootx() <= left < right <= container.winfo_rootx() + container.winfo_width(), widget


def check(path, language):
    folder = Path(path).parent
    good = folder / 'Poznámky z přednášky.pdf'; good.write_bytes(make_pdf(['Queues are FIFO.\nStacks are LIFO.', 'Page two: 1,5 kg.']))
    locked = folder / 'locked.pdf'; locked.write_bytes(encrypt_pdf(make_pdf(['secret']), 'secret'))
    scanned = folder / 'scan.pdf'; scanned.write_bytes(make_pdf(['', '']))
    long = folder / 'long.pdf'; long.write_bytes(make_pdf([' '.join(['word%d' % n for n in range(400)])] * 10))
    setup = Store(path)
    try:
        setup.save_preferences(dict(setup.preferences(), ui_language=language), expected_revision=setup.preferences()['revision'])
        deck = setup.create_deck(setup.create_subject('Computer Science'), 'Structures')
    finally:
        setup.close()
    app = Dashboard(path)
    t = app.translator.text
    flash = app.flashcard_page
    gen = flash.generator
    errors = []
    chosen = []

    def guarded(callback):
        def run():
            try:
                callback()
            except Exception as exc:
                errors.append(repr(exc)); traceback.print_exc(); app.destroy()
        return run

    def wait_for(predicate, callback, seconds=20):
        deadline = time.monotonic() + seconds
        def poll():
            assert time.monotonic() < deadline, f'Timed out before {callback.__name__}'
            if predicate():
                callback()
            else:
                app.after(50, guarded(poll))
        app.after(50, guarded(poll))

    def pick(file):
        chosen.append(file)
        return patch('ai_generation_panel.filedialog.askopenfilename', return_value=str(file))

    def notes():
        return gen.notes.get('1.0', 'end-1c')

    def editable():
        # CTkTextbox has no cget('state'); a disabled Tk text ignores inserts.
        before = notes(); gen.notes.insert('end', '#'); changed = notes() != before
        if changed:
            gen.notes.delete('end-2c', 'end-1c')
        assert notes() == before
        return changed

    def start():
        app.geometry('1024x700'); app.navigate('Flashcards'); flash.open_deck(deck); app.update_idletasks()
        flash.generate_button.invoke(); app.update_idletasks()
        assert gen.winfo_ismapped()
        inside(gen.pdf_button, gen)
        assert not gen.replace_row.winfo_ismapped()
        with pick(good):
            gen.pdf_button.invoke()
        assert gen.reading and not editable()
        assert gen.generate_button.cget('state') == 'disabled' and gen.stop_button.cget('state') == 'normal'
        assert gen.status.cget('text') == t('Reading text from {v0}… Nothing is sent anywhere.', v0=good.name)
        app.navigate('Dashboard')  # Reading continues while another page is shown.
        wait_for(lambda: not gen.reading, loaded)

    def loaded():
        assert notes() == 'Queues are FIFO.\nStacks are LIFO.\n\nPage two: 1,5 kg.', notes()
        assert editable() and gen.generate_button.cget('state') == 'normal'
        assert gen.task is None and gen.preview is None  # Nothing was generated or sent.
        assert gen.status.cget('text') == t('Loaded text from {v0} ({v1} pages). Check and edit the notes; nothing is sent until you press Generate.', v0=good.name, v1=2)
        app.navigate('Flashcards'); flash.open_deck(deck); flash.generate_button.invoke(); app.update_idletasks()
        assert notes().startswith('Queues are FIFO.')
        # Notes in the box: ask first; Keep notes opens no dialog and changes nothing.
        with patch('ai_generation_panel.filedialog.askopenfilename') as dialog:
            gen.pdf_button.invoke(); app.update_idletasks()
            assert gen.replace_row.winfo_ismapped() and not gen.reading
            assert gen.replace_label.cget('text') == t('Loading a PDF replaces the notes in the box below.')
            inside(gen.replace_button, gen); inside(gen.keep_button, gen)
            gen.keep_button.invoke(); app.update_idletasks()
            dialog.assert_not_called()
        assert not gen.replace_row.winfo_ismapped() and notes().startswith('Queues are FIFO.')
        gen.pdf_button.invoke()
        with pick(locked):
            gen.replace_button.invoke()
        wait_for(lambda: not gen.reading, refused)

    def refused():
        message = t('This PDF is protected with a password. Save an unprotected copy, then load it again.')
        assert gen.status.cget('text') == t('Could not read the PDF: {v0}', v0=message), gen.status.cget('text')
        assert notes().startswith('Queues are FIFO.')  # A failed read never touches the notes.
        gen.notes.delete('1.0', 'end')
        with pick(scanned):
            gen.pdf_button.invoke()
        wait_for(lambda: not gen.reading, no_text)

    def no_text():
        message = t('No text found in this PDF. Scanned pages are images; SOSkúška does not read text from images.')
        assert gen.status.cget('text') == t('Could not read the PDF: {v0}', v0=message), gen.status.cget('text')
        assert notes() == ''
        with pick(long):
            gen.pdf_button.invoke()
        wait_for(lambda: not gen.reading, truncated)

    def truncated():
        assert 0 < len(notes()) <= 12000
        assert gen.status.cget('text').endswith(t('Only the first 12,000 characters were kept; remove what you do not need or load a shorter PDF.'))
        # Stop: a stopped helper that still finishes with a valid result never fills the editor.
        late = [sys.executable, '-c', 'import json, time; time.sleep(0.5); print(json.dumps({"state": "done", '
                '"value": {"text": "LATE", "pages": 1, "read_pages": 1, "truncated": False, "stopped": None}}))']
        gen.notes.delete('1.0', 'end')
        with pick(good), patch('ai_generation_panel.worker_command', return_value=late), patch('worker_job.WorkerJob.kill') as kill:
            gen.pdf_button.invoke()
            assert gen.reading
            gen.stop_button.invoke()  # kill() is a no-op here, so the helper really writes its result.
            kill.assert_called_once()
        assert not gen.reading and gen.abandoned and editable()
        assert gen.status.cget('text') == t('Reading the PDF was stopped. Your notes are unchanged.')
        assert notes() == ''
        wait_for(lambda: not gen.abandoned, reaped)

    def reaped():
        assert notes() == ''  # The stopped helper's "LATE" result was discarded.
        # Close during a read cancels it too; the notes stay editable and unchanged.
        slow = [sys.executable, '-c', 'import time; time.sleep(30)']
        with pick(good), patch('ai_generation_panel.worker_command', return_value=slow):
            gen.pdf_button.invoke()
        assert gen.reading
        gen.close_button.invoke(); app.update_idletasks()
        assert not gen.reading and not gen.winfo_ismapped() and notes() == ''
        # App close while reading kills the helper without waiting for it.
        flash.generate_button.invoke()
        with pick(good), patch('ai_generation_panel.worker_command', return_value=slow):
            gen.pdf_button.invoke()
        job = gen.pdf_job
        app.close()
        assert job.process.poll() is not None or job.process.wait(timeout=5) is not None

    assert worker_module.WORKERS['pdf'] == 'pdf_text_worker.py'
    app.after(300, guarded(start))
    app.mainloop()
    assert not errors, errors
    assert len(chosen) >= 5
    print(f'PASS: Load text from PDF ({language})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--language')
    parser.add_argument('--data', type=Path)
    args = parser.parse_args()
    if args.language:
        check(args.data, args.language)
    else:
        with tempfile.TemporaryDirectory() as folder:
            for language in ('English', 'Czech'):
                subprocess.run([sys.executable, '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
                                '--language', language, '--data', str(Path(folder) / f'{language}.sqlite3')],
                               check=True, timeout=50)
        print('PASS: Load text from PDF into AI drafting notes, refusals, truncation, Stop and close')
