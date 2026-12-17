"""Export an explicitly selected, completed chat reply to a local flashcard."""
import customtkinter as ctk

from flashcard_draft import FlashcardDraft
from localization import tr
from panel_layout import wrap_labels
import ui_kit


class ChatFlashcards(ctk.CTkFrame):
    def __init__(self, tutor):
        app = tutor.app
        super().__init__(tutor.conversation, fg_color='transparent')
        self.app = app
        self.tutor = tutor
        self.conversation_id = None
        self.replies = {}
        self.saved_cards = {}
        self.draft = None
        self.choice = ctk.StringVar(master=self)
        self.grid_columnconfigure(0, weight=1)
        self.reply_label = app.label(self, tr(app, 'Reply for flashcard'), 12, 'secondary')
        self.reply_label.grid(row=0, column=0, sticky='ew')
        self.reply_menu = ui_kit.option_menu(
            app, self, self.choice, [], width=200, translate_values=False,
            command=lambda _: self.update_actions(),
        )
        self.reply_menu.grid(row=1, column=0, sticky='ew', pady=(4, 8))
        self.draft_button = app.button(self, tr(app, 'Save as flashcard'), self.open_draft)
        self.draft_button.grid(row=2, column=0, sticky='w')
        self.deck_button = app.button(self, tr(app, 'Open deck'), self.open_deck)
        self.deck_button.grid(row=2, column=0, sticky='w')
        self.notice = app.label(self, '', 13, 'secondary')
        self.notice.grid(row=3, column=0, sticky='ew', pady=(4, 0))
        wrap_labels(self, app, inset=0)

    def visible(self):
        return (not self.tutor.closed and self.app.current_page == 'AI Tutor'
                and not self.tutor.oral_active and not self.app.data_restoring
                and self.conversation_id is not None and self.conversation_id == self.tutor.conversation_id
                and bool(self.winfo_manager()))

    def sync(self):
        if self.conversation_id != self.tutor.conversation_id:
            self.conversation_id = self.tutor.conversation_id
            self.saved_cards.clear()
        replies = {}
        for index, turn in enumerate(self.tutor.turns, 1):
            if turn.get('id') is None or turn['status'] != 'completed' or not turn['answer'].strip():
                continue
            prompt = ' '.join(turn['prompt'].split())
            preview = prompt if len(prompt) <= 32 else prompt[:31] + '…'
            replies[tr(self.app, 'Reply {v0} · {v1}', v0=index, v1=preview)] = turn
        if replies != self.replies:
            self.replies = replies
            self.reply_menu.configure(values=list(replies))
            self.choice.set(next(reversed(replies), ''))
        if replies:
            self.grid()
        else:
            self.grid_remove()
        self.update_actions()

    def update_actions(self):
        turn = self.replies.get(self.choice.get())
        saved = self.saved_cards.get(turn['id']) if turn else None
        enabled = not (self.tutor.task or self.tutor.unsaved_reply or self.draft)
        self.reply_menu.configure(state='normal' if enabled else 'disabled')
        self.draft_button.configure(state='normal' if enabled else 'disabled')
        if saved is not None:
            self.draft_button.grid_remove()
            self.deck_button.grid()
            self.deck_button.configure(state='normal' if enabled else 'disabled')
            self.notice.configure(text=tr(self.app, 'Card saved in “{v0}”.', v0=saved[2]))
            self.notice.grid()
        else:
            self.deck_button.grid_remove()
            self.draft_button.grid()
            self.notice.configure(text='')
            self.notice.grid_remove()

    def open_draft(self):
        if not self.visible() or self.draft or self.tutor.task or self.tutor.unsaved_reply:
            return
        turn = self.replies.get(self.choice.get())
        if turn is None or turn['id'] in self.saved_cards:
            return
        self.tutor.pending_clear = False
        self.tutor.clear_button.configure(text=tr(self.app, 'New chat'))
        self.tutor.cancel_delete()
        self.tutor.cancel_recovery()
        self.draft = FlashcardDraft(
            self, self.app, turn['prompt'], turn['answer'],
            is_active=lambda draft: self.draft is draft and self.visible(),
            on_close=lambda saved_card=None: self.close_draft(turn['id'], saved_card),
        )
        self.draft.grid(row=4, column=0, sticky='ew', pady=(8, 0))
        self.draft.refresh()
        self.tutor.controls()
        self.app.scroll.reveal_if_outside(self.draft.deck_menu)

    def close_draft(self, turn_id, saved_card):
        draft = self.draft
        self.draft = None
        if saved_card is not None:
            self.saved_cards[turn_id] = saved_card
        draft.destroy()
        self.tutor.controls()
        self.app.scroll.reveal_if_outside(self.deck_button if saved_card else self.draft_button)

    def open_deck(self):
        if not self.visible() or self.draft or self.tutor.task or self.tutor.unsaved_reply:
            return
        turn = self.replies.get(self.choice.get())
        saved = self.saved_cards.get(turn['id']) if turn else None
        if saved is not None:
            self.app.open_saved_flashcard(saved, self.notice)
