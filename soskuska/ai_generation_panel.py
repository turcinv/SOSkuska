"""Draft flashcards/questions from pasted notes with the optional Ollama server.

Tk-owned panel. The network request runs in a TutorTask worker that never
touches Tk or SQLite; results are reviewed here and saved on the Tk thread by
the existing atomic Store.import_* methods, which recheck the target and
duplicates under the write lock. Text from a PDF is read by an isolated helper
process (pdf_text_worker.py) and only fills the notes editor; nothing is sent.
"""
import queue
import re
import sqlite3
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from csv_import import ImportValidationError
from localization import tr
from note_generation import (COUNTS, DEFAULT_COUNT, MAX_REPLY, OPTIONS, TOTAL_TIMEOUT,
                             generation_messages, item_message, parse_generated, response_schema)
from ollama_client import OllamaClient, OllamaError, endpoint_url
from panel_layout import wrap_labels, responsive_actions
from theme import COLORS as C
from tutor import TutorTask
from worker_command import worker_command
from worker_job import WorkerJob
import ui_kit


def generation_client(endpoint):
    return OllamaClient(endpoint, total_timeout=TOTAL_TIMEOUT)


def generation_busy(app):
    """True while either note-generation panel has an Ollama request running."""
    pages = (getattr(app, 'flashcard_page', None), getattr(app, 'question_bank', None))
    # Inspect only panels that exist; never build one just to ask.
    return any(getattr(getattr(page, '_generator', None), 'busy', False) for page in pages)


def shutdown_generators(app):
    for page in (getattr(app, 'flashcard_page', None), getattr(app, 'question_bank', None)):
        panel = getattr(page, '_generator', None)
        if panel is not None:
            panel.shutdown()


def refresh_generator_destinations(app):
    """After AI settings change, show existing panels' new server/model at once."""
    for page in (getattr(app, 'flashcard_page', None), getattr(app, 'question_bank', None)):
        panel = getattr(page, '_generator', None)
        if panel is not None and not panel.closed:
            panel.describe_server()


class NoteGenerationPanel(ctk.CTkFrame):
    def __init__(self, parent, app, host, *, cards=False, client_factory=generation_client):
        super().__init__(parent, fg_color=C['card'], corner_radius=16, border_width=1, border_color=C['outline'])
        self.app = app; self.host = host; self.cards = cards; self.client_factory = client_factory
        self.kind = 'cards' if cards else 'questions'
        self.noun = 'flashcards' if cards else 'questions'
        self.task = None; self.buffer = []; self.received = 0
        self.stopping = False
        self.preview = None; self.choices = []; self.target = None; self.request = None
        self.poll_id = None; self.closed = False
        self.pdf_job = None; self.pdf_name = ''; self.pdf_poll_id = None; self.abandoned = []
        self.shown_destination = None  # (address, model) the server label last displayed.
        self.grid_columnconfigure(0, weight=1)
        body = app.frame(self); body.grid(row=0, column=0, sticky='ew', padx=18, pady=16)
        body.grid_columnconfigure(0, weight=1)
        self.heading = app.label(body, tr(app, 'Generate {v0} with AI', v0=tr(app, self.noun)), 20, bold=True)
        self.heading.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        self.status = app.label(body, '', 12, 'secondary')
        self.status.grid(row=1, column=0, sticky='ew', pady=(0, 6))
        self.server_label = app.label(body, '', 12, 'secondary')
        self.server_label.grid(row=2, column=0, sticky='ew', pady=(0, 10))
        notes_row = app.frame(body); notes_row.grid(row=3, column=0, sticky='ew', pady=(0, 4))
        notes_row.grid_columnconfigure(0, weight=1)
        app.label(notes_row, tr(app, 'Notes (up to 12,000 characters)'), 12, 'secondary').grid(row=0, column=0, sticky='w')
        self.pdf_button = app.button(notes_row, tr(app, 'Load text from PDF…'), self.load_pdf, width=170)
        self.pdf_button.grid(row=0, column=1, sticky='e')
        # Inline confirmation before a PDF replaces notes already in the editor.
        self.replace_row = app.frame(notes_row); self.replace_row.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(6, 0))
        self.replace_row.grid_columnconfigure(0, weight=1)
        self.replace_label = app.label(self.replace_row, tr(app, 'Loading a PDF replaces the notes in the box below.'), 12, 'warning')
        self.replace_label.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        replace_actions = app.frame(self.replace_row); replace_actions.grid(row=1, column=0, sticky='w')
        self.replace_button = app.button(replace_actions, tr(app, 'Replace notes'), self.choose_pdf, width=140)
        self.replace_button.pack(side='left', padx=(0, 8))
        self.keep_button = app.button(replace_actions, tr(app, 'Keep notes'), self.keep_notes, width=120)
        self.keep_button.pack(side='left')
        self.replace_row.grid_remove()
        self.notes = ui_kit.textbox(app, body, 150)
        self.notes.grid(row=4, column=0, sticky='ew', pady=(0, 10))
        count_row = app.frame(body); count_row.grid(row=5, column=0, sticky='w', pady=(0, 10))
        app.label(count_row, tr(app, 'Number of items'), 12, 'secondary').pack(side='left', padx=(0, 10))
        self.count = ctk.StringVar(master=self, value=str(DEFAULT_COUNT))
        self.count_menu = ui_kit.option_menu(app, count_row, self.count, [str(n) for n in COUNTS],
            translate_values=False, width=90)
        self.count_menu.pack(side='left')
        actions = app.frame(body); actions.grid(row=6, column=0, sticky='ew', pady=(0, 10))
        self.generate_button = app.button(actions, tr(app, 'Generate'), self.generate, primary=True, width=120)
        self.stop_button = app.button(actions, tr(app, 'Stop'), self.stop, width=90)
        self.close_button = app.button(actions, tr(app, 'Close'), self.close, width=90)
        responsive_actions(actions, app, (self.generate_button, self.stop_button, self.close_button))
        self.errors = ui_kit.textbox(app, body, 80, state='disabled')
        self.errors.grid(row=7, column=0, sticky='ew', pady=(0, 10)); self.errors.grid_remove()
        self.results = app.frame(body); self.results.grid(row=8, column=0, sticky='ew')
        self.results.grid_columnconfigure(0, weight=1)
        save = app.frame(body); save.grid(row=9, column=0, sticky='w', pady=(4, 0))
        self.save_button = app.button(save, tr(app, 'Save selected'), self.save, primary=True, width=150)
        self.save_button.pack(side='left', padx=(0, 8))
        self.discard_button = app.button(save, tr(app, 'Discard results'), self.discard, width=150)
        self.discard_button.pack(side='left')
        wrap_labels(body, app)
        self.controls()

    # ------------------------------------------------------------------ state
    @property
    def busy(self):
        return self.task is not None

    @property
    def reading(self):
        return self.pdf_job is not None

    @property
    def target_id(self):
        return self.target['id'] if self.target else None

    def host_snapshot(self):
        snapshot = self.host.deck_snapshot if self.cards else self.host.subject_snapshot
        current = self.host.deck_id if self.cards else self.host.subject_id
        return dict(snapshot) if snapshot is not None and snapshot['id'] == current else None

    def settings(self):
        prefs = self.app.preferences
        return prefs['ollama_endpoint'], prefs['ollama_model'].strip(), prefs['answer_language']

    def controls(self):
        busy = self.busy
        rows = self.preview['rows'] if self.preview else []
        selected = sum(var.get() for var in self.choices)
        reading = self.reading
        self.generate_button.configure(state='disabled' if busy or reading else 'normal')
        self.stop_button.configure(state='normal' if busy or reading else 'disabled')
        self.pdf_button.configure(state='disabled' if busy or reading else 'normal')
        self.notes.configure(state='disabled' if reading else 'normal')
        self.count_menu.configure(state='disabled' if busy else 'normal')
        self.save_button.configure(text=tr(self.app, 'Save {v0} selected', v0=selected),
                                   state='normal' if rows and selected and not busy else 'disabled')
        self.discard_button.configure(state='normal' if rows and not busy else 'disabled')
        # One main action at a time: Generate until there are drafts, then Save selected.
        ui_kit.set_emphasis(self.app, self.generate_button, not rows)
        ui_kit.set_emphasis(self.app, self.save_button, bool(rows))

    def show_errors(self, lines):
        self.errors.configure(state='normal'); self.errors.delete('1.0', 'end')
        self.errors.insert('1.0', '\n'.join(self.translate_issue(line) for line in lines))
        self.errors.configure(state='disabled')
        self.errors.grid() if lines else self.errors.grid_remove()

    def translate_issue(self, line):
        line = item_message(line)
        match = re.fullmatch(r'Item (\d+): (.*)', line, re.S)
        if not match:
            return tr(self.app, line)
        detail = match[2]
        duplicate = re.fullmatch(r'Duplicate of item (\d+) (\(.*\)\.)', detail)
        same = re.fullmatch(r'Same question as item (\d+)\.', detail)
        if duplicate:
            detail = tr(self.app, 'Duplicate of item {v0} ' + duplicate[2], v0=duplicate[1])
        elif same:
            detail = tr(self.app, 'Same question as item {v0}.', v0=same[1])
        else:
            detail = tr(self.app, detail)
        return tr(self.app, 'Item {v0}: {v1}', v0=match[1], v1=detail)

    def destination(self):
        """(address, model) exactly as a request would use and the label shows them."""
        endpoint, model, _ = self.settings()
        try:
            endpoint = endpoint_url(endpoint)  # Show exactly the address a request would use.
        except OllamaError:
            pass
        return endpoint, model

    def describe_server(self):
        endpoint, model = self.shown_destination = self.destination()
        if not model:
            self.server_label.configure(text=tr(self.app,
                'No preferred AI model is saved. Choose and save one in Settings, or copy your {v0} selection there with {v1} and {v2}.',
                v0=tr(self.app, 'AI Tutor'), v1=tr(self.app, 'Use Tutor choices'), v2=tr(self.app, 'Save settings')))
        else:
            self.server_label.configure(text=tr(self.app, 'Server: {v0} · Model: {v1}', v0=endpoint, v1=model))

    # --------------------------------------------------------------- actions
    def open(self):
        snapshot = self.host_snapshot()
        if snapshot is None:
            self.host.status.configure(text=tr(self.app, 'This deck no longer exists.' if self.cards else 'This subject no longer exists.'))
            return
        if self.target_id != snapshot['id']:
            self.reset_results()
        self.target = {'id': snapshot['id'], 'name': snapshot['name']}
        if self.request is not None and self.request['target']['id'] == snapshot['id']:
            # Explicit reopen confirms the current name for drafts made for this target.
            self.request['target'] = dict(self.target)
        self.heading.configure(text=tr(self.app, 'Generate {v0} for {v1}', v0=tr(self.app, self.noun), v1=snapshot['name']))
        if not self.busy and self.preview is None:
            self.status.configure(text=tr(self.app, 'Paste your notes. They are sent only to the server below when you press Generate. Review every draft; nothing is saved until Save selected.'))
        self.describe_server(); self.controls(); self.grid()
        self.app.scroll.scroll_to_widget(self)

    def generate(self):
        if self.busy or self.reading:
            return
        snapshot = self.host_snapshot()
        if snapshot is None or self.target_id != snapshot['id']:
            self.status.configure(text=tr(self.app, 'Reopen the deck before generating.' if self.cards else 'Reload the question bank before generating.'))
            return
        self.target = {'id': snapshot['id'], 'name': snapshot['name']}
        if self.destination() != self.shown_destination:
            # Notes may only go to the server and model the panel displayed before this click.
            self.describe_server()
            self.status.configure(text=tr(self.app, 'The AI server or model changed since this panel was shown. Nothing was sent. Check the server below, then press Generate again.'))
            return
        endpoint, model, language = self.settings()
        if not model:
            self.status.configure(text=tr(self.app, 'Save a preferred AI model in Settings before generating.'))
            return
        try:
            endpoint = endpoint_url(endpoint)
            count = int(self.count.get())
            messages = generation_messages(self.kind, self.notes.get('1.0', 'end-1c'), count, language)
            task = TutorTask('chat', endpoint, model=model, messages=messages, client_factory=self.client_factory,
                             chat_options={'response_format': response_schema(self.kind, count),
                                           'options': dict(OPTIONS), 'max_reply': MAX_REPLY})
        except (ValueError, OllamaError) as exc:
            self.status.configure(text=tr(self.app, str(exc)))
            return
        # A new request always invalidates the previous drafts first.
        self.reset_results()
        self.buffer = []; self.received = 0
        self.request = {'count': count, 'target': dict(self.target), 'endpoint': endpoint, 'model': model,
                        'notes': self.notes.get('1.0', 'end-1c'), 'language': language}
        self.task = task
        self.stopping = False
        try:
            task.start()
        except RuntimeError:
            # No worker exists, so nothing was sent: leave the busy state at once.
            self.task = None
            self.request = None
            self.status.configure(text=tr(self.app, 'Could not start the request.'))
            self.controls()
            return
        self.status.configure(text=tr(self.app, 'Generating with {v0}… Your notes were sent to {v1}. You can Stop or use other pages; leaving this deck or subject discards the drafts.', v0=model, v1=endpoint))
        self.controls()
        self.schedule_poll()

    def stop(self):
        if self.reading:
            self.cancel_pdf()
            self.status.configure(text=tr(self.app, 'Reading the PDF was stopped. Your notes are unchanged.'))
        elif self.task is not None:
            self.stopping = True
            self.task.cancel()
            self.status.configure(text=tr(self.app, 'Stopping…'))

    # ------------------------------------------------------------------- PDF
    def load_pdf(self):
        """Fill the notes editor from a PDF's text layer; nothing is sent."""
        if self.busy or self.reading:
            return
        if self.notes.get('1.0', 'end-1c').strip():
            self.replace_row.grid()  # Ask first: the PDF text replaces what is in the box.
            return
        self.choose_pdf()

    def keep_notes(self):
        self.replace_row.grid_remove()

    def choose_pdf(self):
        self.replace_row.grid_remove()
        if self.busy or self.reading:
            return
        selected = filedialog.askopenfilename(parent=self.app, title=tr(self.app, 'Choose a PDF with your notes'),
                                              filetypes=[(tr(self.app, 'PDF file'), '*.pdf'), (tr(self.app, 'All files'), '*')])
        # The dialog is modal but the app may have closed or started work meanwhile.
        if not selected or self.closed or self.busy or self.reading or not self.winfo_exists():
            return
        try:
            # An absolute path never starts with '-', which argparse would read as an option.
            self.pdf_job = WorkerJob(worker_command('pdf', 'text', Path(selected).resolve()))
        except OSError as exc:
            self.status.configure(text=tr(self.app, 'Could not read the PDF: {v0}', v0=exc))
            return
        self.pdf_name = Path(selected).name
        self.status.configure(text=tr(self.app, 'Reading text from {v0}… Nothing is sent anywhere.', v0=self.pdf_name))
        self.controls()
        if self.pdf_poll_id is None:  # A loop may still be reaping a stopped helper.
            self.pdf_poll_id = self.after(50, self.poll_pdf)

    def poll_pdf(self):
        self.pdf_poll_id = None
        self.abandoned = [job for job in self.abandoned if not job.reaped()]
        job = self.pdf_job
        if job is not None:
            result = job.poll()
            if result is not None:
                self.pdf_job = None
                self.finish_pdf(result)
        if not self.closed and (self.pdf_job is not None or self.abandoned):
            self.pdf_poll_id = self.after(50, self.poll_pdf)

    def finish_pdf(self, result):
        state = result.get('state'); value = result.get('value')
        self.controls()  # Re-enable the editor before writing into it.
        text = value.get('text') if state == 'done' and isinstance(value, dict) else None
        if isinstance(text, str) and text and not re.search(r'[\ud800-\udfff]', text):
            before = self.notes.get('1.0', 'end-1c')
            try:
                self.notes.delete('1.0', 'end'); self.notes.insert('1.0', text)
            except Exception:
                # Never leave the user with neither the old notes nor the PDF text.
                self.notes.delete('1.0', 'end'); self.notes.insert('1.0', before)
                self.status.configure(text=tr(self.app, 'Could not read the PDF: {v0}', v0=tr(self.app, 'The PDF could not be read. It may be damaged.')))
                return
            message = tr(self.app, 'Loaded text from {v0} ({v1} pages). Check and edit the notes; nothing is sent until you press Generate.',
                         v0=self.pdf_name, v1=value.get('read_pages', 0))
            if value.get('stopped') == 'characters':
                message += ' ' + tr(self.app, 'Only the first 12,000 characters were kept; remove what you do not need or load a shorter PDF.')
            elif value.get('stopped') == 'complexity':
                message += ' ' + tr(self.app, 'Reading stopped at a page that was too complex. Text read so far was kept.')
            elif value.get('stopped'):
                message += ' ' + tr(self.app, 'Only the first {v0} of {v1} pages were read; load a shorter PDF if you need the rest.',
                                    v0=value.get('read_pages', 0), v1=value.get('pages', 0))
            self.status.configure(text=message)
        elif state == 'done':
            self.status.configure(text=tr(self.app, 'Could not read the PDF: {v0}', v0=tr(self.app, 'The PDF could not be read. It may be damaged.')))
        elif state == 'invalid':
            self.status.configure(text=tr(self.app, 'Could not read the PDF: {v0}', v0=tr(self.app, str(value))))
        elif state == 'error':
            self.status.configure(text=tr(self.app, 'Could not read the PDF: {v0}', v0=str(value)))
        else:
            self.status.configure(text=tr(self.app, 'Reading the PDF took too long or stopped unexpectedly. Your notes are unchanged.'))

    def cancel_pdf(self):
        self.replace_row.grid_remove()
        if self.pdf_job is not None:
            self.pdf_job.kill()
            self.abandoned.append(self.pdf_job); self.pdf_job = None  # A late result can never fill the editor.
            if self.pdf_poll_id is None and not self.closed:
                self.pdf_poll_id = self.after(50, self.poll_pdf)
        self.controls()

    def close(self, *, notify=False):
        """Hide the panel, cancel a running request and discard drafts; keep the notes."""
        discarded = self.busy or self.preview is not None
        self.cancel_task()
        self.cancel_pdf()
        self.reset_results()
        self.target = None
        self.request = None  # Do not keep a copy of the notes once drafts are gone.
        self.grid_remove()
        if notify and discarded:
            self.host.status.configure(text=tr(self.app, 'AI generation was closed; its unsaved drafts were discarded. Your notes are kept.'))
        return discarded

    def sync_target(self):
        """Follow a rename of the same deck/subject once the host displays it."""
        snapshot = self.host_snapshot()
        if self.target is None or snapshot is None or snapshot['id'] != self.target['id']:
            return
        if snapshot['name'] != self.target['name']:
            self.target['name'] = snapshot['name']
            if self.request is not None and self.request['target']['id'] == snapshot['id']:
                self.request['target']['name'] = snapshot['name']
            self.heading.configure(text=tr(self.app, 'Generate {v0} for {v1}', v0=tr(self.app, self.noun), v1=snapshot['name']))

    def shutdown(self):
        self.closed = True
        self.cancel_task()
        for job in ([self.pdf_job] if self.pdf_job is not None else []) + self.abandoned:
            job.close()
        self.pdf_job = None; self.abandoned = []
        if self.pdf_poll_id is not None:
            self.after_cancel(self.pdf_poll_id); self.pdf_poll_id = None

    def cancel_task(self):
        if self.task is not None:
            self.task.cancel()
            self.task = None  # Late events from the abandoned worker are ignored.
        if self.poll_id is not None:
            self.after_cancel(self.poll_id); self.poll_id = None
        self.controls()

    def discard(self):
        if self.busy:
            return
        self.reset_results()
        self.request = None
        self.status.configure(text=tr(self.app, 'Generated drafts discarded. Your notes are kept.'))

    def reset_results(self):
        self.preview = None; self.choices = []
        for child in self.results.winfo_children():
            child.destroy()
        self.show_errors([])
        self.controls()

    # --------------------------------------------------------------- results
    def schedule_poll(self):
        if not self.closed:
            self.poll_id = self.after(50, self.poll)

    def poll(self):
        self.poll_id = None
        task = self.task
        if task is None:
            return
        terminal = None
        try:
            while True:
                event, value = task.events.get_nowait()
                if event == 'text':
                    self.buffer.append(value); self.received += len(value)
                else:
                    terminal = (event, value); break
        except queue.Empty:
            pass
        if terminal is None:
            if not self.stopping:
                self.status.configure(text=tr(self.app, 'Generating… {v0} characters received.', v0=self.received))
            self.schedule_poll()
            return
        self.task = None
        event, value = terminal
        try:
            if self.stopping or event == 'stopped':
                self.status.configure(text=tr(self.app, 'Generation stopped. Nothing was saved; your notes are kept.'))
            elif event == 'done':
                self.finish(''.join(self.buffer))
            else:
                self.status.configure(text=tr(self.app, 'Generation failed: {v0}', v0=tr(self.app, value)))
        finally:
            # Controls always leave the busy state, even if parsing fails unexpectedly.
            self.buffer = []
            self.stopping = False
            self.controls()

    def finish(self, text):
        # Word-support checks compare words with the notes, so only for same-language
        # drafts; numbers and answer length are checked in every language.
        try:
            preview = parse_generated(self.kind, text, self.request['count'], self.request['notes'],
                                      same_language=self.request.get('language') == 'Automatic')
        except (ValueError, RecursionError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'The model did not return valid JSON. Try again or choose another model.'
            self.status.configure(text=tr(self.app, message))
            return
        self.preview = preview
        self.render_results()
        self.show_errors(preview['errors'])
        self.status.configure(text=tr(self.app, '{v0} drafts ready to review; {v1} skipped. Untick anything wrong, then Save selected. AI drafts can contain mistakes.',
                                      v0=len(preview['rows']), v1=preview['total'] - len(preview['rows'])))

    def render_results(self):
        for child in self.results.winfo_children():
            child.destroy()
        self.choices = []
        for index, row in enumerate(self.preview['rows']):
            item = row['record'] - 1
            frame = ctk.CTkFrame(self.results, fg_color=C['raised'], corner_radius=12)
            frame.grid(row=index, column=0, sticky='ew', pady=(0, 8))
            frame.grid_columnconfigure(1, weight=1)
            warnings = row.get('warnings', [])
            var = ctk.BooleanVar(master=self, value=not warnings)  # Any warning: unticked until checked.
            check = ctk.CTkCheckBox(frame, text='', variable=var, width=24, checkbox_width=18, checkbox_height=18,
                fg_color=C['primary'], hover_color=C['primary_hover'], border_color=C['border'],
                checkmark_color=C['on_primary'], text_color=C['text'], command=self.controls)
            check.grid(row=0, column=0, sticky='n', padx=(12, 6), pady=12)
            fields = row['fields']
            if self.cards:
                title, detail = fields[0], fields[1]
            else:
                title = fields[0]
                lines = [('✓ ' if i == fields[5] else '   ') + f'{letter}. {value}' for i, (letter, value) in enumerate(zip('ABCD', fields[1:5]))]
                meta = tr(self.app, 'Difficulty: {v0}', v0=tr(self.app, fields[6]))
                if row['topic']:
                    meta += ' · ' + tr(self.app, 'Topic: {v0}', v0=row['topic'])
                detail = '\n'.join([*lines, meta] + ([tr(self.app, 'Explanation: {v0}', v0=fields[7])] if fields[7] else []))
            heading = self.app.label(frame, tr(self.app, 'Item {v0}: {v1}', v0=item, v1=title), 13, bold=True, wraplength=600, justify='left')
            heading.grid(row=0, column=1, sticky='ew', padx=(0, 14), pady=(12, 2))
            body = self.app.label(frame, detail, 12, 'secondary', wraplength=600, justify='left')
            body.grid(row=1, column=1, sticky='ew', padx=(0, 14), pady=(0, 12))
            labels = [heading, body]
            if warnings:
                body.grid_configure(pady=(0, 4))
                messages = {
                    'weak_support': tr(self.app, '⚠ The answer was not clearly found in your notes, so this draft is unticked. Check it before saving.'),
                    'two_questions': tr(self.app, '⚠ This asks two things at once. Untick it, or save it and split it later in the deck or question bank.'),
                    'long_answer': tr(self.app, '⚠ The answer is long; one item should test one short fact. Untick it, or save it and shorten it later.'),
                    'missing_numbers': tr(self.app, '⚠ Numbers not found in your notes: {v0}. Check them before saving.',
                                          v0=', '.join(row.get('missing_numbers', []))),
                }
                warning = self.app.label(frame, '\n'.join(messages[code] for code in warnings),
                                         12, 'warning', wraplength=600, justify='left')
                warning.grid(row=2, column=1, sticky='ew', padx=(0, 14), pady=(0, 12))
                labels.append(warning)
            frame.bind('<Configure>', lambda event, labels=tuple(labels): [label.configure(
                wraplength=max(200, self.app.scroll.logical_pixels(event.width) - 70)) for label in labels], add='+')
            self.choices.append(var)
        self.controls()

    def save(self):
        if self.busy or not self.preview:
            return
        rows = [row for row, var in zip(self.preview['rows'], self.choices) if var.get()]
        if not rows:
            return
        target = self.request['target']
        try:
            if self.cards:
                result = self.app.store.import_flashcards(target['id'], rows, expected_deck_name=target['name'])
                message = tr(self.app, 'Saved {v0} AI-drafted flashcards to {v1}. New cards are due now.', v0=result['cards'], v1=result['deck'])
            else:
                result = self.app.store.import_questions(target['id'], rows, expected_subject_name=target['name'])
                message = tr(self.app, 'Saved {v0} AI-drafted questions to {v1} and created {v2} topics.', v0=result['questions'], v1=result['subject'], v2=result['topics'])
        except ImportValidationError as exc:
            self.show_errors(exc.errors)
            self.status.configure(text=tr(self.app, 'Nothing was saved. Untick the listed items or reopen the target, then Save selected again.'))
            return
        except (sqlite3.Error, ValueError):
            self.status.configure(text=tr(self.app, 'Nothing was saved. Your drafts are kept; retry Save selected.'))
            return
        # Consume the saved batch before any refresh read; a retry must never write again.
        self.reset_results()
        self.status.configure(text=message)
        try:
            (self.host.refresh_csv_totals() if self.cards else self.host.refresh())
            self.app.refresh_data()
        except (sqlite3.Error, ValueError):
            self.status.configure(text=message + ' ' + tr(self.app, 'Could not refresh the list. Use Refresh; do not save again.'))

    def destroy(self):
        self.shutdown()
        super().destroy()
