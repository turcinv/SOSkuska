"""Subject management screen; widget work stays on Tk's main thread."""
from localization import tr
import sqlite3
from text_search import matches
import ui_kit
from panel_layout import wrap_labels

import customtkinter as ctk


class SubjectPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent", corner_radius=0)
        self.app = app
        self.editing_id = None
        self.editing_snapshot = None
        self.deleting_id = None
        self.deleting_state = None
        self.card_columns = 1
        self.subject_cards = []
        self.grid_columnconfigure(0, weight=1)
        header = ui_kit.page_header(app, self, tr(self.app, 'My Subjects'),
                                    tr(self.app, 'Your subjects, exam dates and focused study time.'))
        self.add_button = app.button(ui_kit.header_actions(app, header), tr(self.app, '+ New subject'), self.show_form, primary=True, width=140)
        self.add_button.pack(side="left")

        self.form = app.frame(self, card=True)
        self.form.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        self.form.grid_columnconfigure(0, weight=1)
        self.form_title = app.label(self.form, tr(self.app, 'New subject'), 18, bold=True)
        self.form_title.grid(row=0, column=0, sticky="w", padx=18, pady=(16, 12))
        app.label(self.form, tr(self.app, 'Subject name (required, up to 120 characters)'), 12, "secondary").grid(row=1, column=0, sticky="w", padx=18)
        self.name_entry = ui_kit.entry(app, self.form, placeholder=tr(self.app, 'e.g. Mathematics'))
        self.name_entry.grid(row=2, column=0, sticky="ew", padx=18, pady=(4, 12))
        app.label(self.form, tr(self.app, 'Description (optional)'), 12, "secondary").grid(row=3, column=0, sticky="w", padx=18)
        self.description_entry = ui_kit.textbox(app, self.form, 65)
        self.description_entry.grid(row=4, column=0, sticky="ew", padx=18, pady=(4, 12))
        app.label(self.form, tr(self.app, 'Exam date (optional, YYYY-MM-DD)'), 12, "secondary").grid(row=5, column=0, sticky="w", padx=18)
        self.exam_entry = ui_kit.entry(app, self.form, placeholder=tr(self.app, 'YYYY-MM-DD'))
        self.exam_entry.grid(row=6, column=0, sticky="ew", padx=18, pady=(4, 12))
        self.form_error = app.label(self.form, "", 12, "secondary", wraplength=600)
        self.form_error.grid(row=7, column=0, sticky="ew", padx=18)
        actions = app.frame(self.form)
        actions.grid(row=8, column=0, sticky="w", padx=18, pady=(4, 16))
        self.save_button = app.button(actions, tr(self.app, 'Save subject'), self.save_subject, primary=True, width=130)
        self.save_button.pack(side="left", padx=(0, 8))
        app.button(actions, tr(self.app, 'Cancel'), self.hide_form, width=85).pack(side="left")
        wrap_labels(self.form, app)
        self.form.grid_remove()

        self.delete_panel = app.frame(self, card=True)
        self.delete_panel.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        self.delete_panel.grid_columnconfigure(0, weight=1)
        self.delete_label = app.label(self.delete_panel, "", 14, wraplength=600)
        self.delete_label.grid(row=0, column=0, sticky="ew", padx=18, pady=14)
        actions = app.frame(self.delete_panel)
        actions.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 14))
        self.delete_button = ui_kit.danger_button(app, actions, tr(self.app, 'Delete subject'), self.confirm_delete, width=130)
        self.delete_button.pack(side="left", padx=(0, 8))
        app.button(actions, tr(self.app, 'Cancel'), self.cancel_delete, width=85).pack(side="left")
        wrap_labels(self.delete_panel, app)
        self.delete_panel.grid_remove()

        self.query = ctk.StringVar()
        search_panel = app.frame(self, card=True)
        search_panel.grid(row=3, column=0, sticky="ew", pady=(0,16))
        search_panel.grid_columnconfigure(0, weight=1)
        app.label(search_panel, tr(app, "Search subjects…"), 12, "secondary").grid(row=0,column=0,sticky="w",padx=18,pady=(12,4))
        self.search = ui_kit.search_entry(app, search_panel, self.query)
        self.search.grid(row=1, column=0, sticky="ew", padx=18, pady=(0,16))
        self.query.trace_add("write", lambda *_: self.render())
        self.status = app.label(self, "", 12, "secondary", wraplength=650)
        self.status.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        self.cards = app.frame(self)
        self.cards.grid(row=5, column=0, sticky="ew")
        self.bind("<Configure>", self._resize)
        self.render()

    def _resize(self, event):
        # Geometry only: resizing must not query SQLite or recreate editing state.
        columns = 2 if self.app.scroll.logical_pixels(event.width) >= 950 else 1
        if columns != self.card_columns:
            self.card_columns = columns
            self.layout_cards()

    def layout_cards(self):
        for col in range(2):
            self.cards.grid_columnconfigure(col, weight=1 if col < self.card_columns else 0,
                uniform="subject" if col < self.card_columns else "")
        for i, card in enumerate(self.subject_cards):
            card.grid(row=i // self.card_columns, column=i % self.card_columns, sticky="nsew",
                padx=(0,8) if self.card_columns == 2 and i % 2 == 0 else (8,0) if self.card_columns == 2 else 0,
                pady=(0,16))

    def show_form(self, subject_id=None):
        self.cancel_delete()
        subject = self.app.store.subject(subject_id) if subject_id is not None else None
        if subject_id is not None and subject is None:
            self.status.configure(text=tr(self.app, 'This subject no longer exists.'))
            return
        self.editing_id = subject_id
        self.editing_snapshot = dict(subject) if subject else None
        self.form_title.configure(text=tr(self.app, 'Edit subject') if subject else tr(self.app, 'New subject'))
        for entry, value in [(self.name_entry, subject["name"] if subject else ""),
                             (self.exam_entry, (subject["exam_date"] or "") if subject else "")]:
            entry.delete(0, "end")
            entry.insert(0, value)
        self.description_entry.delete("1.0", "end")
        self.description_entry.insert("1.0", subject["description"] if subject else "")
        self.form_error.configure(text="")
        self.form.grid()
        self.app.scroll._parent_canvas.yview_moveto(0)
        self.name_entry.focus_set()

    def hide_form(self):
        self.form.grid_remove()
        self.editing_id = None
        self.editing_snapshot = None

    def save_subject(self):
        fields = (self.name_entry.get(), self.description_entry.get("1.0", "end-1c"), self.exam_entry.get())
        try:
            if self.editing_id is None:
                self.app.store.create_subject(*fields)
            else:
                self.app.store.update_subject(self.editing_id, *fields, expected_state=self.editing_snapshot)
        except ValueError as exc:
            self.form_error.configure(text=tr(self.app, str(exc)))
            return
        except sqlite3.Error:
            self.form_error.configure(text=tr(self.app, 'Could not save the subject. Check disk space and try again.'))
            return
        self.hide_form()
        self.app.refresh_data()
        self.status.configure(text=tr(self.app, 'Subject saved on this device.'))

    def ask_delete(self, subject_id):
        if self.app.session_open and self.app.session_subject_id == subject_id:
            self.status.configure(text=tr(self.app, 'Finish the active focus session before deleting its subject.'))
            return
        state = self.app.store.subject_deletion_state(subject_id)
        if state is None:
            self.cancel_delete()
            self.render()
            return
        self.deleting_id = subject_id
        self.deleting_state = state
        name, topics, questions = state[:3]
        content_warning = tr(self.app,' This permanently deletes {v0} topics and {v1} questions.',v0=topics,v1=questions) if topics or questions else ""
        self.delete_label.configure(text=tr(self.app, 'Delete “{v0}”?{v1} Saved study time and session history will be kept. Practice results, unfinished tests, flashcard decks and review history will also be kept.', v0=name, v1=content_warning))
        self.delete_panel.grid()
        self.app.scroll._parent_canvas.yview_moveto(0)

    def cancel_delete(self):
        self.delete_panel.grid_remove()
        self.deleting_id = None
        self.deleting_state = None

    def confirm_delete(self):
        if self.deleting_id is None:
            return
        if self.app.session_open and self.app.session_subject_id == self.deleting_id:
            self.status.configure(text=tr(self.app, 'Finish the active focus session before deleting its subject.'))
            return
        try:
            if not self.app.store.delete_subject(self.deleting_id, self.deleting_state):
                self.ask_delete(self.deleting_id)
                self.status.configure(text=tr(self.app, 'This subject changed. Review the updated warning before deleting it.'))
                return
        except (ValueError, sqlite3.Error) as exc:
            self.status.configure(text=tr(self.app,tr(self.app, str(exc)) if isinstance(exc, ValueError) else tr(self.app, 'Could not delete the subject. Please try again.')))
            return
        if self.editing_id == self.deleting_id:
            self.hide_form()
        self.cancel_delete()
        self.app.refresh_data()
        self.status.configure(text=tr(self.app, 'Subject deleted. Previous study time is preserved.'))

    def render(self):
        for child in self.cards.winfo_children():
            child.destroy()
        self.subject_cards = []
        subjects = self.app.store.subjects()
        visible = [s for s in subjects if matches(self.query.get(), s["name"])]
        for col in range(2):
            self.cards.grid_columnconfigure(col, weight=1 if col < self.card_columns else 0, uniform="subject" if col < self.card_columns else "")
        if not visible:
            message = "No matching subjects. Try another name." if subjects else "No subjects yet. Create your first subject to start studying."
            empty = self.app.frame(self.cards, card=True)
            empty.grid(row=0,column=0,columnspan=2,sticky="ew")
            empty.grid_columnconfigure(0,weight=1)
            self.app.label(empty,tr(self.app,message),14,"secondary").grid(row=0,column=0,sticky="ew",padx=18,pady=20)
            wrap_labels(empty, self.app)
            return
        for i, subject in enumerate(visible):
            card = self.app.frame(self.cards, card=True)
            self.subject_cards.append(card)
            card.grid_columnconfigure(0, weight=1)
            title = self.app.label(card, subject["name"], 17, bold=True, wraplength=300)
            title.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 6))
            description = self.app.label(card, subject["description"] or tr(self.app,"No description yet."), 13, "secondary", wraplength=300)
            description.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
            exam = tr(self.app,'Exam: {v0}',v0=subject['exam_date']) if subject['exam_date'] else tr(self.app,'No exam date set')
            self.app.label(card, exam, 12, "secondary").grid(row=2, column=0, sticky="w", padx=18)
            self.app.label(card, tr(self.app, '{v0} topics · {v1} questions · {v2} min studied', v0=subject['topic_count'], v1=subject['question_count'], v2=subject['study_seconds'] // 60), 12, "secondary").grid(row=3, column=0, sticky="w", padx=18, pady=(4, 12))
            actions = self.app.frame(card)
            actions.grid(row=4, column=0, sticky="w", padx=18, pady=(0, 16))
            for index, (text, callback) in enumerate([("Questions", lambda sid=subject["id"]: self.app.open_question_bank(sid)),
                                   ("Study", lambda sid=subject["id"]: self.app.start_focus(sid)),
                                   ("Edit", lambda sid=subject["id"]: self.show_form(sid)),
                                   ("Delete", lambda sid=subject["id"]: self.ask_delete(sid))]):
                self.app.button(actions, tr(self.app,text), callback, width=100).grid(row=index//2,column=index%2,sticky="ew",padx=(0,8),pady=(0,8))
            wrap_labels(card, self.app)
        self.layout_cards()
