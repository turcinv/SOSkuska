"""Shared editor for flashcards copied from a chat or oral-exam reply."""
import sqlite3

import customtkinter as ctk

from csv_import import safe_text
from localization import tr
from panel_layout import wrap_labels
from repetition import card_fields
import ui_kit


class FlashcardDraft(ctk.CTkFrame):
    def __init__(self, parent, app, front, back, *, is_active, on_close):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.is_active = is_active
        self.on_close = on_close
        self.decks = {}
        self.grid_columnconfigure(0, weight=1)
        self.selected = ctk.StringVar(master=self)
        app.label(self, tr(app, 'Choose a deck'), 13, 'secondary').grid(row=0, column=0, sticky='ew')
        self.deck_menu = ui_kit.option_menu(app, self, self.selected, [], translate_values=False,
                                            empty_text='Choose a deck', command=lambda _: self.update_save())
        self.deck_menu.grid(row=1, column=0, sticky='ew', pady=(4, 8))
        app.button(self, tr(app, 'Refresh decks'), self.refresh).grid(row=2, column=0, sticky='w', pady=(0, 10))
        app.label(self, tr(app, 'Front (1–2,000 characters)'), 13, 'secondary').grid(row=3, column=0, sticky='ew')
        self.front = ui_kit.textbox(app, self, 82)
        self.front.grid(row=4, column=0, sticky='ew', pady=(4, 10))
        self.front.insert('1.0', front)
        app.label(self, tr(app, 'Back (1–4,000 characters)'), 13, 'secondary').grid(row=5, column=0, sticky='ew')
        self.back = ui_kit.textbox(app, self, 115)
        self.back.grid(row=6, column=0, sticky='ew', pady=(4, 10))
        self.back.insert('1.0', back)
        actions = app.frame(self)
        actions.grid(row=7, column=0, sticky='w')
        self.save_button = app.button(actions, tr(app, 'Save card'), self.save, primary=True)
        self.save_button.pack(side='left', padx=(0, 8))
        app.button(actions, tr(app, 'Cancel'), self.cancel).pack(side='left')
        self.status = app.label(self, '', 13, 'secondary')
        self.status.grid(row=8, column=0, sticky='ew', pady=(4, 10))
        wrap_labels(self, app, inset=0)

    def visible(self):
        return not self.app.data_restoring and self.is_active(self)

    def refresh(self):
        if not self.visible():
            return
        previous = self.selected.get()
        previous_id = self.decks.get(previous)
        try:
            self.decks = {deck['name']: deck['id'] for deck in self.app.store.decks()}
        except sqlite3.Error:
            self.status.configure(text=tr(self.app, 'Could not load decks. Your card draft is kept.'))
            self.update_save()
            return
        self.deck_menu.configure(values=list(self.decks), state='normal' if self.decks else 'disabled')
        if previous_id is None or self.decks.get(previous) != previous_id:
            self.selected.set('')
        if self.decks:
            try:
                # Show length problems without throwing away any of the source text.
                card_fields(self.front.get('1.0', 'end-1c'), self.back.get('1.0', 'end-1c'))
                notice = ''
            except ValueError as exc:
                notice = str(exc)
        else:
            notice = 'Create a deck in Flashcards, then return here and refresh the decks.'
        self.status.configure(text=tr(self.app, notice) if notice else '')
        self.update_save()

    def update_save(self):
        self.save_button.configure(state='normal' if self.selected.get() in self.decks else 'disabled')

    def save(self):
        if not self.visible():
            return
        name = self.selected.get()
        deck_id = self.decks.get(name)
        if deck_id is None:
            return
        try:
            front = safe_text(self.front.get('1.0', 'end-1c'))
            back = safe_text(self.back.get('1.0', 'end-1c'))
            card_id = self.app.store.create_flashcard(deck_id, front, back, expected_deck_name=name)
        except ValueError as exc:
            self.status.configure(text=tr(self.app, str(exc)))
        except sqlite3.Error:
            self.status.configure(text=tr(self.app, 'Could not save the card. Your draft is kept.'))
        else:
            self.on_close(saved_card=(deck_id, card_id, name))

    def cancel(self):
        if self.visible():
            self.on_close()
