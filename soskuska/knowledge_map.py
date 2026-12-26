"""Interactive subject and topic graph for saved Statistics results."""
import sqlite3

import customtkinter as ctk

from localization import tr
from panel_layout import wrap_labels
from theme import COLORS as C

PAGE_SIZE = 12


def node_lines(text, font, width):
    """Keep long subject and topic names legible inside fixed-width nodes."""
    lines = []
    while font.measure(text) > width:
        end = next((index for index in range(len(text) - 1, 0, -1)
                    if font.measure(text[:index]) <= width), 1)
        space = text.rfind(' ', 0, end + 1)
        if space > 0:
            end = space
        lines.append(text[:end])
        text = text[end:].lstrip()
    return '\n'.join((*lines, text))


def graph_line(parent, **placement):
    line = ctk.CTkFrame(parent, width=2, height=2, corner_radius=0, fg_color=C['outline'])
    line.place(**placement)


class KnowledgeMap(ctk.CTkFrame):
    def __init__(self, statistics):
        super().__init__(statistics, fg_color='transparent', corner_radius=0)
        self.statistics = statistics
        self.app = app = statistics.app
        self.rows = ()
        self.page = 0
        self.collapsed = set()
        self.selection = None
        self.selected_node = None
        self.detail = None
        self.detail_bridge = None
        self.branches = {}
        self.nodes = {}
        self.grid_columnconfigure(0, weight=1)
        header = app.frame(self, card=True)
        header.grid(row=0, column=0, sticky='ew', pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        app.label(header, tr(app, 'Knowledge map'), 22, bold=True).grid(
            row=0, column=0, sticky='ew', padx=18, pady=(14, 4))
        app.label(header, tr(app, 'Topics from completed practice tests in the selected period.'),
                  13, 'secondary').grid(row=1, column=0, sticky='ew', padx=18)
        app.label(header, tr(app, 'Select a subject to fold its branch or a topic to see its results.'),
                  13, 'secondary').grid(row=2, column=0, sticky='ew', padx=18, pady=(2, 14))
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
        if reset:
            self.collapsed.clear()
            self.selection = None
        last_page = max(0, (len(self.rows) - 1) // PAGE_SIZE)
        self.page = 0 if reset else min(self.page, last_page)
        self.render()

    def change_page(self, delta):
        if self.visible() and 0 <= self.page + delta <= (len(self.rows) - 1) // PAGE_SIZE:
            self.page += delta
            self.selection = None
            self.render()
            self.app.scroll.scroll_to_top()

    def render(self):
        self.selected_node = None
        self.detail = None
        self.detail_bridge = None
        self.branches.clear()
        self.nodes.clear()
        for child in self.cards.winfo_children():
            child.destroy()
        if not self.rows:
            self.app.label(self.cards, tr(self.app, 'Complete a practice test to see topic results here.'),
                           14, 'secondary').grid(row=0, column=0, sticky='ew', pady=(8, 12))
            self.pager.grid_remove()
            return
        start = self.page * PAGE_SIZE
        subjects = {}
        for row in self.rows[start:start + PAGE_SIZE]:
            key = row['subject_id'], row['subject_name']
            subjects.setdefault(key, []).append(row)
        for index, (key, rows) in enumerate(subjects.items()):
            branch = TopicBranch(self, key, rows)
            branch.grid(row=index, column=0, sticky='ew', pady=(0, 10))
            self.branches[key] = branch
        if self.selection in self.nodes:
            self.select_topic(self.selection)
        else:
            self.selection = None
        pages = (len(self.rows) + PAGE_SIZE - 1) // PAGE_SIZE
        self.page_label.configure(text=tr(self.app, 'Page {v0} / {v1} · {v2} topic results',
                                          v0=self.page + 1, v1=pages, v2=len(self.rows)))
        self.previous.configure(state='normal' if self.page else 'disabled')
        self.next.configure(state='normal' if self.page + 1 < pages else 'disabled')
        if pages > 1:
            self.pager.grid()
        else:
            self.pager.grid_remove()

    def clear_detail(self):
        self.selection = None
        if self.detail_bridge is not None:
            self.detail_bridge.destroy()
            self.detail_bridge = None
        if self.detail is not None:
            self.detail.destroy()
            self.detail = None
        if self.selected_node is not None:
            self.selected_node.configure(fg_color=C['raised'])
            self.selected_node = None

    def select_topic(self, key, *, source=None):
        branch, index, node, row = self.nodes[key]
        if source is not None and (source is not node or not self.visible() or branch.key in self.collapsed):
            return
        if source is not None and key == self.selection:
            self.clear_detail()
            return
        self.clear_detail()
        self.selection = key
        self.selected_node = node
        node.configure(fg_color=C['selected'])
        app = self.app
        card = self.detail = ctk.CTkFrame(branch, fg_color=C['selected'], corner_radius=12)
        card.grid(row=2 * index + 1, column=2, sticky='ew', pady=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        topic = tr(app, 'No topic') if row['topic_name'] is None else tr(app, 'Topic: {v0}', v0=row['topic_name'])
        app.label(card, topic, 17, bold=True).grid(row=0, column=0, sticky='ew', padx=18, pady=(12, 2))
        counts = tr(app, '{v0} correct · {v1} wrong · {v2} unanswered',
                    v0=row['correct'], v1=row['wrong'], v2=row['unanswered'])
        app.label(card, counts, 14).grid(row=2, column=0, sticky='ew', padx=18, pady=(6, 4))
        bar = ctk.CTkProgressBar(card, height=8, fg_color=C['raised'], progress_color=branch.topic_color(row))
        bar.grid(row=3, column=0, sticky='ew', padx=18, pady=(0, 12))
        bar.set(topic_accuracy(row))
        if row['practice_topic_id'] is not None:
            app.button(card, tr(app, 'Practise this topic'), primary=True,
                       command=lambda: self.open_topic(card, row['subject_id'], row['practice_topic_id'])).grid(
                           row=4, column=0, sticky='w', padx=18, pady=(0, 8))
        if row['review_attempt_id'] is not None:
            app.button(card, tr(app, 'Review test with mistakes'),
                       lambda: self.open_result(card, row['review_attempt_id'])).grid(
                           row=5, column=0, sticky='w', padx=18, pady=(0, 8))
        bank_available = row['subject_id'] is not None and (row['topic_name'] is None or row['bank_topic_id'] is not None)
        notice = app.label(card, '', 13, 'secondary')
        questions = app.button(card, tr(app, 'Open questions'),
                               lambda: self.open_questions(card, row, notice),
                               primary=bank_available and row['practice_topic_id'] is None)
        questions.grid(row=6, column=0, sticky='w', padx=18, pady=(0, 12))
        if not bank_available:
            questions.configure(state='disabled')
            notice.configure(text=tr(app, 'This saved topic is unavailable in Question Bank.'))
            notice.grid(row=7, column=0, sticky='ew', padx=18, pady=(0, 12))
        wrap_labels(card, app)
        if index < len(branch.rows) - 1:
            bridge = self.detail_bridge = ctk.CTkFrame(branch, width=44, fg_color='transparent')
            bridge.grid(row=2 * index + 1, column=1, sticky='ns')
            graph_line(bridge, relx=0.5, y=0, relheight=1)
        if source is not None:
            app.scroll.reveal_if_outside(card)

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

    def open_questions(self, card, row, notice):
        if (not self.visible() or not card.winfo_exists() or row['subject_id'] is None
                or (row['topic_name'] is not None and row['bank_topic_id'] is None)):
            return
        try:
            self.app.open_question_bank(row['subject_id'], topic=row['bank_topic_id'])
        except (ValueError, sqlite3.Error) as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'Could not open questions. Please try again.'
            notice.configure(text=tr(self.app, message))
            notice.grid(row=7, column=0, sticky='ew', padx=18, pady=(0, 12))
            self.app.scroll.reveal_if_outside(notice)


def topic_accuracy(row):
    return row['correct'] / (row['correct'] + row['wrong'] + row['unanswered'])


def topic_percent(row):
    accuracy = topic_accuracy(row)
    if accuracy in (0, 1):
        return int(accuracy * 100)
    return min(99, max(1, round(accuracy * 100)))


class TopicBranch(ctk.CTkFrame):
    """One subject root and a vertical rail to its visible topic nodes."""

    def __init__(self, graph, key, rows):
        app = graph.app
        super().__init__(graph.cards, fg_color=C['card'], corner_radius=16)
        self.graph = graph
        self.app = app
        self.key = key
        self.rows = rows
        self.links = []
        self.grid_columnconfigure(2, weight=1)
        self.subject = app.button(self, '', self.toggle, width=190, primary=True)
        self.subject.grid(row=0, column=0, padx=(14, 0), pady=8)
        for index, row in enumerate(rows):
            topic_key = (*key, row['topic_name'])
            label = tr(app, 'No topic') if row['topic_name'] is None else row['topic_name']
            node = app.button(self, '', None, width=220)
            self.set_label(node, tr(app, '{v0} · {v1}%', v0=label, v1=topic_percent(row)), 190)
            node.configure(border_color=self.topic_color(row), border_width=2,
                           command=lambda k=topic_key, button=node: self.pick(k, button))
            rail = ctk.CTkFrame(self, width=44, fg_color='transparent')
            first, last = index == 0, index == len(rows) - 1
            graph_line(rail, relx=0 if first else 0.5, rely=0.5, relwidth=1 if first else 0.5)
            if not (first and last):
                graph_line(rail, relx=0.5, rely=0.5 if first else 0, relheight=0.5 if first or last else 1)
            self.links.append((node, rail))
            graph.nodes[topic_key] = self, index, node, row
        self.update_expansion()

    def set_label(self, button, label, width):
        text = node_lines(label, button.cget('font'), width)
        button.configure(text=text, height=max(38, 18 + 18 * (text.count('\n') + 1)))

    @staticmethod
    def topic_color(row):
        return C['warning'] if row['wrong'] or row['unanswered'] else C['green']

    def pick(self, key, button):
        if button.winfo_exists() and key in self.graph.nodes:
            self.graph.select_topic(key, source=button)

    def toggle(self):
        graph = self.graph
        if not graph.visible() or not self.winfo_exists():
            return
        if self.key in graph.collapsed:
            graph.collapsed.remove(self.key)
        else:
            graph.collapsed.add(self.key)
            if graph.selection is not None and graph.selection[:2] == self.key:
                graph.clear_detail()
        self.update_expansion()

    def update_expansion(self):
        expanded = self.key not in self.graph.collapsed
        label = self.key[1]
        if self.key[0] is None:
            label += tr(self.app, ' (subject deleted / unavailable)')
        self.set_label(self.subject, ('− ' if expanded else '+ ') + label, 158)
        for index, (node, rail) in enumerate(self.links):
            if expanded:
                node.grid(row=2 * index, column=2, sticky='ew', padx=(0, 14), pady=8)
                rail.grid(row=2 * index, column=1, sticky='ns')
            else:
                # grid_forget clears CTk's saved placement, so live DPI changes
                # cannot bring back widgets from a collapsed branch.
                node.grid_forget()
                rail.grid_forget()
