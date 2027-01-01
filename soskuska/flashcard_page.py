"""Flashcard authoring and saved self-assessment reviews."""
from theme import COLORS as C
from localization import tr, duration_text
import sqlite3
import time
from functools import wraps
from math import cos, pi

import customtkinter as ctk
from study_time import display_time, is_due
from practice import utc_now
from repetition import RATINGS, next_review
from csv_import_panel import CsvImportPanel
from empty_states import EmptyState
from ai_generation_panel import NoteGenerationPanel
from panel_layout import wrap_labels
import ui_kit

ANSWER_HIGHLIGHT = ui_kit.highlight_steps(C['raised'])
FLIP_SECONDS = 0.22
FLIP_FRAME_MS = 16


def safe(method):
    @wraps(method)
    def call(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except (ValueError, sqlite3.Error) as exc:
            message = tr(self.app,str(exc)) if isinstance(exc,ValueError) else tr(self.app,'Could not access flashcard data. Please retry.')
            if self.review_refresh_pending:
                message += ' ' + tr(self.app,'Review saved. Refresh card to continue; do not rate it again.')
            if self.deck_refresh_pending is not None:
                message += ' ' + tr(self.app, 'Deck saved. Refresh deck to load saved content; do not save it again.')
            if self.card_refresh_pending:
                message += ' ' + tr(self.app, 'Card saved. Refresh deck to load saved content; do not save it again.')
            if self.view == "card_deleted":
                message += ' ' + tr(self.app, 'Card deleted. Refresh deck to load the updated list.')
            self.status.configure(text=message)
            form_notice = getattr(self, 'deck_form_notice', None)
            if self.view == 'deck_form' and form_notice is not None and form_notice.winfo_exists():
                form_notice.configure(text=message)
            notice = getattr(self,'review_notice',None)
            if self.view == 'review' and notice is not None and notice.winfo_exists():
                notice.configure(text=message)
                notice.grid()
            if self.view == 'topic_decks' and self.app.current_page == 'Flashcards':
                self.app.scroll.reveal_if_outside(self.status)
    return call


class FlashcardPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent", corner_radius=0)
        self.app = app
        self.view = "decks"
        self.deck_id = None
        self.deck_snapshot = None
        self.editing_deck = None
        self.editing_deck_snapshot = None
        self.form_topic = None
        self.topic_deck_scope = None
        self.deck_refresh_pending = None
        self.card_refresh_pending = False
        self.editing_card = None
        self.editing_revision = None
        self.pending_delete = None
        self.queue = []
        self.current_card = None
        self.revealed = False
        self.review_refresh_pending = False
        self.rated = {rating: 0 for rating in RATINGS}
        self.review_deck_name = ""
        self.answer_highlight = ui_kit.Highlight(app)
        self.flip_job = None
        self.flip_backdrop = None
        self.query = ctk.StringVar()
        self.grid_columnconfigure(0, weight=1)
        header = ui_kit.page_header(app, self, tr(self.app, 'Flashcards'),
                                    tr(self.app, 'Create cards, reveal the answer, then rate how well you recalled it.'),
                                    icon='Flashcards')
        self.status = header.status
        toolbar = ui_kit.header_actions(app, header)
        self.all_decks_button = app.button(toolbar, tr(self.app, 'All decks'),
                                          lambda: self.open_from_header(self.show_decks), width=110)
        self.all_decks_button.pack(side="left", padx=(0, 8))
        self.review_history_button = app.button(toolbar, tr(self.app, 'Review history'),
                                               lambda: self.open_from_header(self.show_history), width=140)
        self.review_history_button.pack(side="left", padx=(0, 8))
        app.button(toolbar, tr(self.app, 'Refresh'), self.refresh, width=90).pack(side="left")
        self.importer = CsvImportPanel(self, app, self, cards=True)
        self.importer.grid(row=3, column=0, sticky="ew", pady=(0,18));self.importer.grid_remove()
        self._generator = None  # Built on first use to keep startup light.
        self.body = app.frame(self)
        self.body.grid(row=5, column=0, sticky="ew")
        self.body.grid_columnconfigure(0, weight=1)

    @property
    def generator(self):
        if self._generator is None:
            self._generator = NoteGenerationPanel(self, self.app, self, cards=True)
            self._generator.grid(row=4, column=0, sticky="ew", pady=(0,18));self._generator.grid_remove()
        return self._generator

    def open_generator(self):
        self.generator.open()

    def has_unfinished_work(self):
        """A direct link to another deck may rebuild this page."""
        generator = self._generator
        importer = self.importer
        return (self.view in ("deck_form", "card_form", "review", "confirm")
                or (generator is not None and (generator.busy or generator.reading
                                               or generator.preview is not None or generator.replace_row.winfo_manager()))
                or importer.saving or importer.preview is not None
                or (importer.process is not None and importer.kind == 'parse'))

    def open_from_header(self, destination):
        if self.view in ("deck_form", "card_form"):
            self.status.configure(text=tr(self.app, 'Save or cancel the current draft first.'))
            return
        destination()

    def clear(self, view, *, preserve_import=False):
        if self.importer.saving:
            raise ValueError("Wait for the flashcard import to finish.")
        if not preserve_import:
            self.importer.cancel()
        if self._generator is not None and self._generator.target_id is not None:
            target = self.editing_deck if view == "deck_form" else self.deck_id
            same_deck = self._generator.target_id == target
            if not same_deck or view in ("decks", "topic_decks", "history"):
                self._generator.close(notify=True)
            elif view == "deck":
                self._generator.grid()
            else:
                self._generator.grid_remove()
        if view != "deck":
            self.deck_snapshot = None
        self.answer_highlight.cancel()
        self.cancel_flip()
        for child in self.body.winfo_children():
            child.destroy()
        self.view = view
        if view != 'deck_form':
            self.deck_refresh_pending = None
        # card_form() opens a new form; any other view means the saved card's deck loaded.
        self.card_refresh_pending = False
        self.pending_delete = None
        if view != "review":
            self.review_refresh_pending = False
            self.current_card = None
            self.revealed = False
        if self.app.current_page == "Flashcards":
            self.app.scroll.scroll_to_top()

    def destroy(self):
        self.cancel_flip()
        self.answer_highlight.cancel()
        super().destroy()

    def label(self, parent, text, row, size=14, bold=False):
        label = self.app.label(parent, text, size, bold=bold, wraplength=600, justify='left')
        label.grid(row=row, column=0, sticky="ew", padx=18, pady=(12, 10))
        parent.bind("<Configure>", lambda event, label=label: label.configure(wraplength=max(200, self.app.scroll.logical_pixels(event.width)-36)), add="+")
        return label

    @staticmethod
    def local_time(value):
        return display_time(value)

    def subject_text(self, deck):
        return deck["current_subject_name"] or tr(self.app,'{v0} (subject deleted)',v0=deck['subject_name'])

    @safe
    def load(self):
        if self.deck_refresh_pending is not None:
            self.retry_deck_refresh()
            return
        if self.card_refresh_pending:
            self.show_deck(self.deck_id)
            return
        if self.view in ("deck_form", "card_form"):
            if self.view == "deck_form" and self.editing_deck is None and self.form_topic is None:
                self.refresh_deck_subjects()
            return  # Navigation does not discard an unfinished authoring draft.
        if self.view == "review":
            self.show_review()
        elif self.view in ("deck", "confirm", "card_deleted") and self.deck_id is not None:
            self.show_deck(self.deck_id)
        elif self.view == "history":
            self.show_history()
        elif self.view == "topic_decks":
            self.show_topic_decks(*self.topic_deck_scope)
        else:
            self.show_decks()

    @safe
    def refresh(self):
        if self.deck_refresh_pending is not None:
            self.retry_deck_refresh()
            return
        if self.card_refresh_pending:
            self.show_deck(self.deck_id)
            return
        if self.view == "deck_form" and self.editing_deck is None and self.form_topic is None:
            self.refresh_deck_subjects()
            self.status.configure(text=tr(self.app, 'Subject list refreshed. Your draft is kept.'))
        elif self.view in ("deck_form", "card_form"):
            self.status.configure(text=tr(self.app, 'Save or cancel the current draft before refreshing.'))
        else:
            self.load()

    @safe
    def show_decks(self):
        self.render_decks(self.app.store.decks())

    @safe
    def show_topic_decks(self, subject_id, topic_id, *, from_cancel=False):
        try:
            topic, decks = self.app.store.topic_decks(subject_id, topic_id)
        except ValueError:
            if from_cancel:
                self.show_decks()
            raise
        self.render_decks(decks, topic=topic)

    def render_decks(self, decks, topic=None):
        self.clear("decks" if topic is None else "topic_decks")
        self.topic_deck_scope = None if topic is None else (topic["subject_id"], topic["id"])
        scope = self.topic_deck_scope
        self.queue = []
        self.current_card = None
        first_deck_row = 1
        if topic is not None:
            self.status.configure(text='')
            heading = self.app.frame(self.body, card=True)
            heading.grid(row=0, column=0, sticky="ew", pady=(0, 14))
            heading.grid_columnconfigure(0, weight=1)
            self.label(heading, tr(self.app, 'Decks linked to topic: {v0}', v0=topic["name"]), 0, 18, True)
            first_deck_row += 1
        # Studying due cards is the main action; + New deck leads only while there is nothing to study.
        self.new_deck_button = self.app.button(self.body, tr(self.app, '+ New deck'), lambda: self.deck_form(topic=topic),
                                               primary=not any(d["due_count"] for d in decks), width=140)
        self.new_deck_button.grid(row=first_deck_row - 1, column=0, sticky="w", pady=(0, 16))
        if not decks:
            message = ('No decks linked to this topic. Create one here or assign the topic in Edit deck.'
                       if topic is not None else 'No decks yet. Create a subject in My Subjects, then add your first deck.')
            EmptyState(self.app, self.body, message, scene="flashcards" if topic is None else None).grid(
                row=first_deck_row, column=0, sticky="ew")
        for row, deck in enumerate(decks, first_deck_row):
            card = self.app.frame(self.body, card=True)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            card.grid_columnconfigure(0, weight=1)
            self.label(card, deck["name"], 0, 18, True)
            self.label(card, tr(self.app, '{v0} · {v1} cards · {v2} due', v0=self.subject_text(deck), v1=deck['card_count'], v2=deck['due_count']), 1)
            actions = self.app.frame(card)
            actions.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 16))
            self.app.button(actions, tr(self.app, 'Open deck'),
                            lambda did=deck["id"]: self.open_deck(did, topic_scope=scope),
                            width=120).pack(side="left", padx=(0, 8))
            button = self.app.button(actions, tr(self.app, 'Study due'),
                                     lambda did=deck["id"]: self.start_review(did, topic_scope=scope),
                                     primary=bool(deck["due_count"]), width=120)
            button.pack(side="left")
            button.configure(state="normal" if deck["due_count"] else "disabled")

    def open_deck(self, deck_id, *, first_card_id=None, topic_scope=None):
        if topic_scope is not None:
            if self.topic_deck_list_is_active(topic_scope):
                self.show_deck(deck_id, topic_scope=topic_scope)
            return
        if first_card_id is None:
            self.query.set("")
        self.show_deck(deck_id, first_card_id=first_card_id)

    @safe
    def show_deck(self, deck_id, *, first_card_id=None, topic_scope=None):
        self._show_deck(deck_id, first_card_id=first_card_id, topic_scope=topic_scope)

    def refresh_csv_totals(self):
        self._show_deck(self.deck_id, preserve_import=True)

    def _show_deck(self, deck_id, *, preserve_import=False, first_card_id=None, topic_scope=None):
        query = self.query.get()
        search_draft = query
        if (preserve_import or first_card_id is not None) and self.view == "deck":
            search_draft = self.search.get()
        if topic_scope is not None:
            deck, cards = self.app.store.topic_deck_cards(deck_id, topic_scope)
            self.query.set("")
            search_draft = ""
        else:
            deck = self.app.store.deck(deck_id)
            if deck is None:
                if not preserve_import:
                    self.show_decks()
                raise ValueError("This deck no longer exists.")
            cards = self.app.store.flashcards(deck_id, "" if first_card_id is not None else query)
        due = deck["due_count"]  # Uncapped, like the deck list; review batches stay at 100.
        deleted_card = self.view == "card_deleted"
        self.deck_id = deck_id
        self.clear("deck", preserve_import=preserve_import)
        if deleted_card:
            self.status.configure(text=tr(self.app, 'Deleted. Saved review history was kept.'))
        if first_card_id is not None:
            # Reveal the card without applying the old filter or losing unsubmitted search text.
            self.query.set("")
            if search_draft == query:
                search_draft = ""
            # Keep the linked card visible even if it falls outside the first 100 rows.
            index = next((index for index, card in enumerate(cards) if card['id'] == first_card_id), None)
            if index is None:
                self.status.configure(text=tr(self.app, 'This card no longer exists in this deck.'))
            else:
                cards.insert(0, cards.pop(index))
                self.status.configure(text='')
        self.deck_snapshot = dict(deck)
        if self._generator is not None:
            self._generator.sync_target()
        self.queue = []
        self.current_card = None
        head = self.app.frame(self.body, card=True)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        head.grid_columnconfigure(0, weight=1)
        self.label(head, deck["name"], 0, 22, True)
        self.label(head, self.subject_text(deck), 1)
        if deck["topic_name"] is not None:
            self.label(head, tr(self.app, 'Topic: {v0}', v0=deck["topic_name"]), 2)
        if deck["description"]:
            self.label(head, deck["description"], 3)
        actions = self.app.frame(self.body)
        actions.grid(row=1, column=0, sticky="w", pady=(0, 16))
        self.new_card_button = self.app.button(actions, tr(self.app, '+ New card'), self.card_form,
                                                primary=not due, width=125)
        self.new_card_button.grid(row=0, column=0, padx=(0, 8), pady=(0, 8), sticky="w")
        self.study_button = self.app.button(actions, tr(self.app, 'Study due ({v0})', v0=due),
            lambda: self.start_review(deck_id), primary=bool(due), width=155)
        self.study_button.grid(row=0, column=1, padx=(0, 8), pady=(0, 8), sticky="w")
        self.study_button.configure(state="normal" if due else "disabled")
        self.csv_button = self.app.button(actions, tr(self.app, 'Import CSV'), self.importer.open, width=110)
        self.csv_button.grid(row=0, column=2, pady=(0, 8), sticky="w")
        self.app.button(actions, tr(self.app, 'Edit deck'), lambda: self.deck_form(deck_id), width=100).grid(
            row=1, column=0, padx=(0, 8), sticky="w")
        self.app.button(actions, tr(self.app, 'Delete deck'), lambda: self.ask_delete("deck", deck_id), width=115).grid(
            row=1, column=1, padx=(0, 8), sticky="w")
        self.generate_button = self.app.button(actions, tr(self.app, 'Generate with AI'), self.open_generator, width=150)
        self.generate_button.grid(row=1, column=2, sticky="w")
        search = self.app.frame(self.body)
        search.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        search.grid_columnconfigure(0, weight=1)
        self.search = ui_kit.search_entry(self.app, search, placeholder_text=tr(self.app, 'Search front or back…'))
        self.app.label(search, tr(self.app, 'Search front or back…'), 11, 'secondary').grid(row=0, column=0, sticky='w', pady=(0,4))
        self.search.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self.search.insert(0, search_draft)
        self.app.button(search, tr(self.app, 'Search'), self.search_cards, width=90).grid(row=1, column=1)
        summary = tr(self.app, '{v0} matching cards · showing up to 100. Narrow the search for more.', v0=len(cards)) if len(cards) > 100 else tr(self.app, '{v0} matching cards', v0=len(cards))
        if due > 100:
            summary += '\n' + tr(self.app, '{v0} cards due. Each study session reviews up to 100 of them.', v0=due)
        self.count_summary = self.app.label(self.body, summary, 13, "secondary", wraplength=650)
        self.count_summary.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        if not cards:
            empty_deck = not self.query.get().strip()
            message = ('No cards yet. Add your first flashcard.' if empty_deck
                       else 'No matching cards. Add a card or change the search.')
            EmptyState(self.app, self.body, message, scene="flashcards" if empty_deck else None).grid(
                row=4, column=0, sticky="ew")
        for row, item in enumerate(cards[:100], 4):
            card = self.app.frame(self.body, card=True)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            card.grid_columnconfigure(0, weight=1)
            self.label(card, item["front"][:240] + ("…" if len(item["front"]) > 240 else ""), 0, 16, True)
            self.label(card, item["back"][:240] + ("…" if len(item["back"]) > 240 else ""), 1)
            self.label(card, tr(self.app, 'Due {v0} · {v1} saved reviews', v0=self.local_time(item['due_at']), v1=item['review_count']), 2)
            actions = self.app.frame(card)
            actions.grid(row=3, column=0, sticky="w", padx=18, pady=(0, 14))
            self.app.button(actions, tr(self.app, 'Edit'), lambda cid=item["id"]: self.card_form(cid), width=85).pack(side="left", padx=(0, 8))
            self.app.button(actions, tr(self.app, 'Delete'), lambda cid=item["id"]: self.ask_delete("card", cid), width=85).pack(side="left")

    def search_cards(self):
        # Keep the query outside the recreated CTkEntry: its textvariable trace
        # would otherwise outlive a destroyed entry in CustomTkinter 5.2.2.
        self.query.set(self.search.get())
        self.show_deck(self.deck_id)

    @safe
    def deck_form(self, deck_id=None, *, topic=None):
        deck = self.app.store.deck(deck_id) if deck_id is not None else None
        if deck_id is not None and deck is None:
            raise ValueError("This deck no longer exists.")
        subjects = self.app.store.subjects()
        self.subject_ids = {f'Subject: {s["name"]}': s["id"] for s in subjects}
        topic_choices = {"No topic": None}
        if deck and deck["subject_id"] is not None:
            topic_choices.update({f'Topic: {item["name"]}': item["id"]
                                  for item in self.app.store.topics(deck["subject_id"])})
        self.editing_deck = deck_id
        self.editing_deck_snapshot = deck
        self.form_topic = topic
        self.clear("deck_form")
        self.deck_refresh_pending = None
        self.app.label(self.body, tr(self.app, 'Edit deck') if deck else tr(self.app, 'New deck'), 22, bold=True).grid(row=0, column=0, sticky="w", pady=(0, 16))
        self.app.label(self.body, tr(self.app, 'Name (1–120 characters; unique across decks)'), 13, "secondary").grid(row=1, column=0, sticky="w")
        self.name_entry = ui_kit.entry(self.app, self.body)
        self.name_entry.grid(row=2, column=0, sticky="ew", pady=(4, 14))
        self.name_entry.insert(0, deck["name"] if deck else "")
        self.subject_choice_id = next(iter(self.subject_ids.values()), None)
        self.subject_requires_choice = False
        self.subject = ctk.StringVar(value=next(iter(self.subject_ids), "Add a subject first"))
        if topic is not None:
            self.app.label(self.body, tr(self.app, 'Topic: {v0}', v0=topic["name"]), 13, "secondary").grid(
                row=3, column=0, sticky="w", pady=(0, 14))
        elif not deck:
            self.app.label(self.body, tr(self.app, 'Subject'), 13, "secondary").grid(row=3, column=0, sticky="w")
            self.subject_menu = ui_kit.option_menu(self.app, self.body, self.subject, list(self.subject_ids) or ["Add a subject first"], command=self.select_deck_subject, translate_values='named_choices')
            self.subject_menu.grid(row=4, column=0, sticky="ew", pady=(4, 14))
        elif deck["subject_id"] is not None:
            self.topic_choices = topic_choices
            selected = next((label for label, tid in topic_choices.items() if tid == deck["topic_id"]), None)
            # A topic can disappear between the two reads. Require a deliberate choice.
            self.deck_topic = ctk.StringVar(value=selected or "Choose a topic")
            self.app.label(self.body, tr(self.app, 'Topic (optional)'), 13, "secondary").grid(row=3, column=0, sticky="w")
            self.deck_topic_menu = ui_kit.option_menu(
                self.app, self.body, self.deck_topic, list(topic_choices), translate_values='named_choices')
            self.deck_topic_menu.grid(row=4, column=0, sticky="ew", pady=(4, 14))
        self.app.label(self.body, tr(self.app, 'Description (optional, up to 1,000 characters)'), 13, "secondary").grid(row=5, column=0, sticky="w")
        self.description = ui_kit.textbox(self.app, self.body, 90)
        self.description.grid(row=6, column=0, sticky="ew", pady=(4, 14))
        self.description.insert("1.0", deck["description"] if deck else "")
        footer = self.app.frame(self.body)
        footer.grid(row=7, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        actions = self.app.frame(footer)
        actions.grid(row=0, column=0, sticky="w")
        self.save_button = self.app.button(actions, tr(self.app, 'Save deck'), self.save_deck, primary=True, width=125)
        self.save_button.pack(side="left", padx=(0, 8))
        if topic is not None:
            cancel = lambda: self.show_topic_decks(topic["subject_id"], topic["id"], from_cancel=True)
        elif deck_id is None:
            cancel = self.show_decks
        else:
            cancel = lambda: self.show_deck(deck_id)
        self.app.button(actions, tr(self.app, 'Cancel'), cancel, width=85).pack(side="left")
        self.deck_form_notice = self.app.label(footer, "", 13, wraplength=500)
        self.deck_form_notice.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        wrap_labels(footer, self.app, inset=0)

    def select_deck_subject(self, label):
        self.subject_choice_id = self.subject_ids.get(label)
        self.subject_requires_choice = self.subject_choice_id is None
        self.subject.set(label)

    def refresh_deck_subjects(self):
        """Refresh choices without deriving identity from display/sentinel text."""
        subjects = self.app.store.subjects()  # Read first; failure keeps draft intact.
        subject_ids = {f'Subject: {item["name"]}': item["id"] for item in subjects}
        selected_id = self.subject_choice_id
        if selected_id is not None and selected_id not in subject_ids.values():
            # Keep this requirement across an empty list and later creations.
            self.subject_requires_choice = True
            selected_id = None
        if not subject_ids:
            selected = "Add a subject first"
        elif self.subject_requires_choice:
            selected = "Choose a subject"
        else:
            if selected_id is None:
                selected_id = next(iter(subject_ids.values()))
            selected = next(label for label, sid in subject_ids.items() if sid == selected_id)
        self.subject_menu.configure(values=list(subject_ids) or ["Add a subject first"])
        self.subject_ids = subject_ids
        self.subject_choice_id = selected_id
        self.subject.set(selected)

    def retry_deck_refresh(self):
        if self.deck_refresh_pending is not None:
            self.status.configure(text=tr(self.app, 'Deck saved on this device.'))
            self.show_deck(self.deck_refresh_pending)

    @safe
    def save_deck(self):
        if self.deck_refresh_pending is not None:
            self.retry_deck_refresh()
            return
        values = (self.name_entry.get(), self.description.get("1.0", "end-1c"))
        if self.editing_deck is None:
            if self.form_topic is None:
                self.refresh_deck_subjects()
                self.editing_deck = self.app.store.create_deck(self.subject_choice_id, *values)
            else:
                self.editing_deck = self.app.store.create_deck(
                    self.form_topic["subject_id"], *values, topic_id=self.form_topic["id"])
        elif self.editing_deck_snapshot["subject_id"] is not None:
            choice = self.deck_topic.get()
            if choice not in self.topic_choices:
                raise ValueError("Choose a topic belonging to this subject.")
            self.app.store.update_deck(self.editing_deck, *values, expected_state=self.editing_deck_snapshot,
                                       topic_id=self.topic_choices[choice])
        else:
            self.app.store.update_deck(self.editing_deck, *values, expected_state=self.editing_deck_snapshot)
        self.deck_refresh_pending = self.editing_deck
        self.save_button.configure(text=tr(self.app, 'Refresh deck'))
        self.name_entry.configure(state='disabled')
        self.description.configure(state='disabled')
        if self.editing_deck_snapshot is None and self.form_topic is None:
            self.subject_menu.configure(state='disabled')
        elif self.editing_deck_snapshot is not None and self.editing_deck_snapshot["subject_id"] is not None:
            self.deck_topic_menu.configure(state='disabled')
        self.status.configure(text=tr(self.app, 'Deck saved on this device.'))
        self.show_deck(self.editing_deck)

    @safe
    def card_form(self, card_id=None):
        card = self.app.store.flashcard(card_id) if card_id is not None else None
        if card_id is not None and (card is None or card["deck_id"] != self.deck_id):
            raise ValueError("This card no longer exists in this deck.")
        self.editing_card = card_id
        self.editing_revision = card["revision"] if card else None
        self.clear("card_form")
        self.app.label(self.body, tr(self.app, 'Edit card') if card else tr(self.app, 'New card'), 22, bold=True).grid(row=0, column=0, sticky="w", pady=(0, 14))
        self.app.label(self.body, tr(self.app, 'Front (1–2,000 characters)'), 13, "secondary").grid(row=1, column=0, sticky="w")
        self.front_entry = ui_kit.textbox(self.app, self.body, 120)
        self.front_entry.grid(row=2, column=0, sticky="ew", pady=(4, 14))
        self.front_entry.insert("1.0", card["front"] if card else "")
        self.app.label(self.body, tr(self.app, 'Back (1–4,000 characters)'), 13, "secondary").grid(row=3, column=0, sticky="w")
        self.back_entry = ui_kit.textbox(self.app, self.body, 150)
        self.back_entry.grid(row=4, column=0, sticky="ew", pady=(4, 14))
        self.back_entry.insert("1.0", card["back"] if card else "")
        self.app.label(self.body, tr(self.app, "Editing restarts this card's schedule. Past review records are kept."), 13, "secondary", wraplength=650).grid(row=5, column=0, sticky="ew", pady=(0, 14))
        actions = self.app.frame(self.body)
        actions.grid(row=6, column=0, sticky="w")
        self.save_button = self.app.button(actions, tr(self.app, 'Save card'), self.save_card, primary=True, width=125)
        self.save_button.pack(side="left", padx=(0, 8))
        self.app.button(actions, tr(self.app, 'Cancel'), lambda: self.show_deck(self.deck_id), width=85).pack(side="left")

    @safe
    def save_card(self):
        if self.card_refresh_pending:
            # The card is already saved: retry only the deck read, never a second update.
            self.status.configure(text=tr(self.app, 'Card saved on this device.'))
            self.show_deck(self.deck_id)
            return
        front, back = self.front_entry.get("1.0", "end-1c"), self.back_entry.get("1.0", "end-1c")
        if self.editing_card is None:
            self.editing_card = self.app.store.create_flashcard(self.deck_id, front, back)
            self.editing_revision = 0
        else:
            self.app.store.update_flashcard(self.editing_card, front, back, self.editing_revision)
            self.editing_revision += 1
        self.card_refresh_pending = True
        self.save_button.configure(text=tr(self.app, 'Refresh deck'))
        self.front_entry.configure(state='disabled')
        self.back_entry.configure(state='disabled')
        self.status.configure(text=tr(self.app, 'Card saved on this device.'))
        self.show_deck(self.deck_id)

    @safe
    def ask_delete(self, kind, record_id):
        if kind == "deck":
            state = self.app.store.deck_deletion_state(record_id)
            if state is None:
                raise ValueError("This deck no longer exists.")
            text = f'Delete “{state[0]}” and its {state[1]} cards? Review history will be kept.'
        else:
            card = self.app.store.flashcard(record_id)
            if card is None or card["deck_id"] != self.deck_id:
                raise ValueError("This card no longer exists in this deck.")
            state = card["revision"]
            text = f'Delete this card permanently? {card["front"][:160]} · Review history will be kept.'
        self.clear("confirm")
        self.pending_delete = (kind, record_id, state)
        self.app.label(self.body, tr(self.app,text), 16, wraplength=650).grid(row=0, column=0, sticky="ew", pady=(0, 18))
        actions = self.app.frame(self.body)
        actions.grid(row=1, column=0, sticky="w")
        self.confirm_button = ui_kit.danger_button(self.app, actions, tr(self.app, 'Confirm deletion'), self.confirm_delete, width=160)
        self.confirm_button.pack(side="left", padx=(0, 8))
        self.app.button(actions, tr(self.app, 'Cancel'), lambda: self.show_deck(self.deck_id) if self.deck_id is not None else self.show_decks(), width=85).pack(side="left")

    @safe
    def confirm_delete(self):
        if self.pending_delete is None:
            return
        kind, record_id, state = self.pending_delete
        deleted = self.app.store.delete_deck(record_id, state) if kind == "deck" else self.app.store.delete_flashcard(record_id, state)
        if not deleted:
            self.ask_delete(kind, record_id)
            self.status.configure(text=tr(self.app, 'The content changed. Review the updated warning before deleting.'))
            return
        self.pending_delete = None
        self.status.configure(text=tr(self.app, 'Deleted. Saved review history was kept.'))
        if kind == "deck":
            self.deck_id = None
            self.show_decks()
        else:
            self.clear("card_deleted")
            self.app.button(self.body, tr(self.app, 'Refresh deck'),
                            lambda: self.show_deck(self.deck_id), primary=True).grid(row=0, column=0, sticky="w")
            self.show_deck(self.deck_id)

    @safe
    def start_review(self, deck_id, *, topic_scope=None):
        if topic_scope is not None:
            if not self.topic_deck_list_is_active(topic_scope):
                return
            deck, cards = self.app.store.topic_deck_cards(deck_id, topic_scope, due_only=True)
        else:
            deck = self.app.store.deck(deck_id)
            if deck is None:
                raise ValueError("This deck no longer exists.")
            cards = self.app.store.due_flashcards(deck_id)
        self.deck_id = deck_id
        self.review_deck_name = deck["name"]
        self.queue = [card["id"] for card in cards]
        self.rated = {rating: 0 for rating in RATINGS}
        self.show_review()

    def topic_deck_list_is_active(self, scope):
        return (self.app.current_page == "Flashcards" and not self.app.data_restoring
                and self.view == "topic_decks" and self.topic_deck_scope == scope)

    @safe
    def show_review(self):
        card = None
        while self.queue:
            candidate = self.app.store.flashcard(self.queue[0])
            if candidate and candidate["deck_id"] == self.deck_id and is_due(candidate["due_at"], utc_now()):
                card = candidate
                break
            self.queue.pop(0)
        self.clear("review")
        self.review_refresh_pending = False
        self.current_card = card
        self.revealed = False
        header = self.app.frame(self.body, card=True)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        header.grid_columnconfigure(0, weight=1)
        self.label(header, self.review_deck_name, 0, 22, True)
        if card is None:
            done = sum(self.rated.values())
            self.label(header, tr(self.app, 'No more due cards in this batch. {v0} reviews saved.', v0=done), 1, 18)
            self.label(header, " · ".join(f"{tr(self.app,key)}: {value}" for key, value in self.rated.items()), 2, 13)
            self.app.button(header, tr(self.app, 'Back to deck'), lambda: self.show_deck(self.deck_id), primary=True, width=150).grid(
                row=3, column=0, sticky="w", padx=18, pady=(0,16))
            return
        self.label(header, tr(self.app, '{v0} cards left · {v1} reviews saved this batch',
                             v0=len(self.queue), v1=sum(self.rated.values())), 1, 13)
        panel = self.app.frame(self.body, card=True)
        panel.grid(row=1, column=0, sticky="ew", pady=(0,16))
        panel.grid_columnconfigure(0, weight=1)
        self.review_card_panel = panel
        self.prompt_label = self.app.label(panel, tr(self.app, 'Prompt'), 12, 'secondary')
        self.prompt_label.grid(row=0, column=0, sticky='w', padx=18, pady=(16,0))
        self.front_label = self.label(panel, card["front"], 1, 22, True)
        self.front_label.grid(pady=(8,22))
        self.answer_panel = self.app.frame(panel, card=True)
        self.answer_panel.configure(border_width=2, **ANSWER_HIGHLIGHT[-1])
        self.answer_panel.grid(row=2,column=0,sticky='ew',padx=18,pady=(0,18))
        self.answer_panel.grid_columnconfigure(0,weight=1)
        self.app.label(self.answer_panel,tr(self.app,'Answer'),12,'secondary').grid(
            row=0,column=0,sticky='w',padx=18,pady=(12,0))
        self.answer = self.label(self.answer_panel, "", 1, 17)
        self.answer_panel.grid_remove()
        self.review_footer = self.app.frame(self.body)
        self.review_footer.grid(row=2,column=0,sticky='ew',pady=(0,16))
        self.review_footer.grid_columnconfigure(0,weight=1)
        self.reveal_button = self.app.button(self.review_footer, tr(self.app, 'Reveal answer'),
                                              self.reveal, primary=True, width=165)
        self.reveal_button.grid(row=0,column=0,sticky='w')
        self.rating_actions = self.app.frame(self.review_footer)
        self.rating_actions.grid(row=0,column=0,sticky='ew')
        self.app.label(self.rating_actions,tr(self.app,'Rate your recall'),13,'secondary').grid(
            row=0,column=0,columnspan=4,sticky='w',pady=(0,8))
        self.rating_buttons = {}
        for rating in RATINGS:
            _due, _interval, label = next_review(card["interval_days"], rating, utc_now())
            button = self.app.button(self.rating_actions, tr(self.app, '{v0} · {v1}',
                v0=tr(self.app,rating), v1=duration_text(self.app,label)),
                lambda r=rating, cid=card["id"], rev=card["revision"]: self.rate(r, cid, rev), width=138)
            button.configure(state="disabled")
            self.rating_buttons[rating] = button
        self.rating_actions.bind('<Configure>', self.layout_ratings, add='+')
        self.layout_ratings()
        self.rating_actions.grid_remove()
        self.review_notice = self.app.label(self.review_footer,'',12,'hover',wraplength=650,justify='left')
        self.review_notice.grid(row=1,column=0,sticky='ew',pady=(8,0))
        self.review_notice.grid_remove()
        self.review_footer.bind('<Configure>',lambda event:self.review_notice.configure(
            wraplength=max(200,self.app.scroll.logical_pixels(event.width))),add='+')
        self.app.button(self.body, tr(self.app, 'Refresh card'), self.show_review, width=140).grid(
            row=3,column=0,sticky='w')
        self.status.configure(text=tr(self.app, 'Ratings are self-assessments, not test scores. Unrated cards remain due after closing.'))

    def layout_ratings(self, event=None):
        width = (self.app.scroll.logical_pixels(event.width) if event is not None
                 else self.app.scroll.viewport_width() - 56)
        columns = 4 if width >= 850 else 2
        for index in range(4):
            self.rating_actions.grid_columnconfigure(index,weight=1 if index < columns else 0,
                                                      uniform='rating' if index < columns else '')
        for index, rating in enumerate(RATINGS):
            self.rating_buttons[rating].grid(row=1+index//columns,column=index%columns,sticky='ew',
                padx=(0 if index%columns == 0 else 4, 0 if index%columns == columns-1 else 4),
                pady=(0,8))

    def reveal(self):
        if (self.app.current_page != "Flashcards" or self.view != "review" or self.current_card is None
                or self.revealed or self.flip_job is not None or self.app.data_restoring):
            return
        self.reveal_button.configure(state="disabled")
        self.flip_job = self.after_idle(self.start_flip)

    def start_flip(self):
        # A temporary face turns inside the original card bounds. The real text keeps its
        # wrapping, and the footer moves only when the full answer is laid out at the end.
        width = max(200, round(self.app.scroll.logical_pixels(self.review_card_panel.winfo_width())) - 36)
        self.flip_backdrop = ctk.CTkFrame(
            self.review_card_panel, fg_color=C["bg"], bg_color=C["bg"], corner_radius=0)
        self.flip_backdrop.place(relwidth=1, relheight=1)
        self.flip_surface = ctk.CTkFrame(
            self.flip_backdrop, fg_color=C["card"], corner_radius=16,
            border_width=1, border_color=C["outline"])
        self.flip_title = self.app.label(self.flip_surface, tr(self.app, "Prompt"), 12,
                                         "secondary", width=width)
        self.flip_title.place(x=18, y=self.app.scroll.logical_pixels(self.prompt_label.winfo_y()))
        self.flip_text = self.app.label(self.flip_surface, self.current_card["front"], 22,
                                        bold=True, width=width, wraplength=width, justify="left")
        self.flip_text.place(x=18, y=self.app.scroll.logical_pixels(self.front_label.winfo_y()))
        self.flip_showing_back = False
        self.draw_flip(time.monotonic())

    def draw_flip(self, started):
        self.flip_job = None
        progress = min(1.0, (time.monotonic() - started) / FLIP_SECONDS)
        if progress < 1.0:
            if progress >= 0.5 and not self.flip_showing_back:
                self.flip_showing_back = True
                self.flip_surface.configure(fg_color=C["raised"])
                self.flip_title.configure(text=tr(self.app, "Answer"))
                self.flip_text.configure(text=self.current_card["back"], font=self.answer.cget("font"))
            width = max(0.035, abs(cos(pi * progress)))
            self.flip_surface.place(relx=0.5, relwidth=width, relheight=1, anchor="n")
            self.flip_job = self.after(FLIP_FRAME_MS, self.draw_flip, started)
            return
        self.remove_flip_surface()
        self.revealed = True
        self.answer.configure(text=self.current_card["back"])
        self.answer_panel.grid()
        self.reveal_button.grid_remove()
        self.rating_actions.grid()
        for button in self.rating_buttons.values():
            button.configure(state="normal")
        self.answer_highlight.start(self.answer_panel, ANSWER_HIGHLIGHT)

    def remove_flip_surface(self):
        if self.flip_backdrop is not None:
            self.flip_backdrop.destroy()
            self.flip_backdrop = None

    def cancel_flip(self):
        if self.flip_job is None:
            return
        self.after_cancel(self.flip_job)
        self.flip_job = None
        self.remove_flip_surface()
        self.reveal_button.configure(state="normal")

    @safe
    def rate(self, rating, card_id, revision):
        if self.app.current_page != "Flashcards" or self.view != "review" or not self.revealed or self.current_card is None or (self.current_card["id"], self.current_card["revision"]) != (card_id, revision):
            return
        try:
            self.app.store.rate_flashcard(card_id, rating, revision)
        except ValueError as exc:
            self.current_card = None
            self.revealed = False
            self.show_review()
            self.status.configure(text=tr(self.app, str(exc)))
            return
        self.queue.pop(0)
        self.rated[rating] += 1
        self.current_card = None
        self.revealed = False
        self.review_refresh_pending = True
        for button in self.rating_buttons.values():
            button.configure(state='disabled')
        self.show_review()

    @safe
    def show_history(self):
        history = self.app.store.flashcard_history()
        self.clear("history")
        self.app.label(self.body, tr(self.app, 'Review history · latest 20'), 22, bold=True).grid(row=0, column=0, sticky="w", pady=(0, 16))
        if not history:
            EmptyState(self.app, self.body, 'No saved reviews yet.', scene="flashcards").grid(
                row=1, column=0, sticky="ew")
        for row, event in enumerate(history, 1):
            card = self.app.frame(self.body, card=True)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            card.grid_columnconfigure(0, weight=1)
            for index, text in enumerate([f'{event["deck_name"]} · {event["subject_name"]}',
                    tr(self.app,'{v0} · {v1} · {v2}',v0=tr(self.app,event['rating']),v1=self.local_time(event['reviewed_at']),v2=self.local_time(event['due_at'])), event["front"], event["back"]]):
                self.label(card, text, index, 14, index == 0)
