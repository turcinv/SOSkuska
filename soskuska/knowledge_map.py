"""Topic results and review shortcuts for the Statistics screen."""
import customtkinter as ctk

from localization import tr
from panel_layout import wrap_labels
from theme import COLORS as C

PAGE_SIZE = 12


class KnowledgeMap(ctk.CTkFrame):
    def __init__(self, statistics):
        super().__init__(statistics, fg_color='transparent', corner_radius=0)
        self.statistics = statistics
        self.app = app = statistics.app
        self.rows = ()
        self.page = 0
        self.grid_columnconfigure(0, weight=1)
        header = app.frame(self, card=True)
        header.grid(row=0, column=0, sticky='ew', pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        app.label(header, tr(app, 'Knowledge map'), 22, bold=True).grid(
            row=0, column=0, sticky='ew', padx=18, pady=(14, 4))
        app.label(header, tr(app, 'Topics from completed practice tests in the selected period.'),
                  13, 'secondary').grid(row=1, column=0, sticky='ew', padx=18, pady=(0, 14))
        wrap_labels(header, app)
        self.cards = app.frame(self)
        self.cards.grid(row=1, column=0, sticky='ew')
        self.cards.grid_columnconfigure(0, weight=1)
        self.pager = app.frame(self)
        self.pager.grid(row=2, column=0, sticky='ew')
        self.pager.grid_columnconfigure(0, weight=1)
        self.page_label = app.label(self.pager, '', 13, 'secondary')
        self.page_label.grid(row=0, column=0, sticky='ew', pady=(0, 8))
        actions = app.frame(self.pager)
        actions.grid(row=1, column=0, sticky='w')
        self.previous = app.button(actions, tr(app, 'Previous'), lambda: self.change_page(-1))
        self.previous.pack(side='left', padx=(0, 8))
        self.next = app.button(actions, tr(app, 'Next'), lambda: self.change_page(1))
        self.next.pack(side='left')

    def visible(self):
        return (self.statistics.map_visible and self.app.current_page == 'Statistics'
                and not self.app.data_restoring)

    def update_report(self, rows, *, reset=False):
        self.rows = tuple(rows)
        last_page = max(0, (len(self.rows) - 1) // PAGE_SIZE)
        self.page = 0 if reset else min(self.page, last_page)
        self.render()

    def change_page(self, delta):
        if self.visible() and 0 <= self.page + delta <= (len(self.rows) - 1) // PAGE_SIZE:
            self.page += delta
            self.render()
            self.app.scroll.scroll_to_top()

    def render(self):
        for child in self.cards.winfo_children():
            child.destroy()
        if not self.rows:
            self.app.label(self.cards, tr(self.app, 'Complete a practice test to see topic results here.'),
                           14, 'secondary').grid(row=0, column=0, sticky='ew', pady=(8, 12))
            self.pager.grid_remove()
            return
        start = self.page * PAGE_SIZE
        for index, row in enumerate(self.rows[start:start + PAGE_SIZE]):
            self.topic_card(index, row)
        pages = (len(self.rows) + PAGE_SIZE - 1) // PAGE_SIZE
        self.page_label.configure(text=tr(self.app, 'Page {v0} / {v1} · {v2} topic results',
                                          v0=self.page + 1, v1=pages, v2=len(self.rows)))
        self.previous.configure(state='normal' if self.page else 'disabled')
        self.next.configure(state='normal' if self.page + 1 < pages else 'disabled')
        if pages > 1:
            self.pager.grid()
        else:
            self.pager.grid_remove()

    def topic_card(self, index, row):
        app = self.app
        card = app.frame(self.cards, card=True)
        card.grid(row=index, column=0, sticky='ew', pady=(0, 10))
        card.grid_columnconfigure(0, weight=1)
        topic = tr(app, 'No topic') if row['topic_name'] is None else tr(app, 'Topic: {v0}', v0=row['topic_name'])
        app.label(card, topic, 17, bold=True).grid(row=0, column=0, sticky='ew', padx=18, pady=(12, 2))
        subject = tr(app, 'Subject: {v0}', v0=row['subject_name'])
        if row['subject_id'] is None:
            subject += tr(app, ' (subject deleted / unavailable)')
        app.label(card, subject, 13, 'secondary').grid(row=1, column=0, sticky='ew', padx=18)
        counts = tr(app, '{v0} correct · {v1} wrong · {v2} unanswered',
                    v0=row['correct'], v1=row['wrong'], v2=row['unanswered'])
        app.label(card, counts, 14).grid(row=2, column=0, sticky='ew', padx=18, pady=(6, 4))
        bar = ctk.CTkProgressBar(card, height=8, fg_color=C['raised'], progress_color=C['accent'])
        bar.grid(row=3, column=0, sticky='ew', padx=18, pady=(0, 12))
        bar.set(row['correct'] / (row['correct'] + row['wrong'] + row['unanswered']))
        if row['practice_topic_id'] is not None:
            app.button(card, tr(app, 'Practise this topic'), primary=True,
                       command=lambda: self.open_topic(card, row['subject_id'], row['practice_topic_id'])).grid(
                           row=4, column=0, sticky='w', padx=18, pady=(0, 8))
        if row['review_attempt_id'] is not None:
            app.button(card, tr(app, 'Review test with mistakes'),
                       lambda: self.open_result(card, row['review_attempt_id'])).grid(
                           row=5, column=0, sticky='w', padx=18, pady=(0, 12))
        wrap_labels(card, app)

    def open_result(self, card, attempt_id):
        if not self.visible() or not card.winfo_exists():
            return
        self.app.navigate('Practice Tests')
        practice = self.app.practice_page
        if self.app.current_page != 'Practice Tests' or not practice.load_ok:
            return
        practice.view_result(attempt_id, prefer_active=True)

    def open_topic(self, card, subject_id, topic_id):
        if not self.visible() or not card.winfo_exists():
            return
        self.app.navigate('Practice Tests')
        practice = self.app.practice_page
        if self.app.current_page == 'Practice Tests' and practice.load_ok:
            practice.prepare_for(subject_id, topic_id=topic_id)
