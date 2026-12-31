"""Interactive subject and topic graph for saved Statistics results."""
import sqlite3

import customtkinter as ctk

from localization import tr
from empty_states import EmptyState
from panel_layout import wrap_labels
from text_search import fold
from theme import COLORS as C
import ui_kit

PAGE_SIZE = 12
MATCH_PAGE_SIZE = 4
CORRECT_MARK = '✓'
MISTAKES_MARK = '!'
DETAIL_HIGHLIGHT = ui_kit.highlight_steps(C['selected'])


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


def subject_label(app, key):
    subject_id, name = key
    return name + tr(app, ' (subject deleted / unavailable)') if subject_id is None else name


def has_mistakes(row):
    return row['wrong'] + row['unanswered'] > 0


def status_mark(row):
    """Topic status that does not depend on telling two border colors apart."""
    return MISTAKES_MARK if has_mistakes(row) else CORRECT_MARK


def status_counts(rows):
    mistakes = sum(map(has_mistakes, rows))
    return ' · '.join(f'{mark} {count}' for mark, count in
                      ((MISTAKES_MARK, mistakes), (CORRECT_MARK, len(rows) - mistakes)) if count)


class KnowledgeMap(ctk.CTkFrame):
    def __init__(self, statistics):
        super().__init__(statistics, fg_color='transparent', corner_radius=0)
        self.statistics = statistics
        self.app = app = statistics.app
        self.report_rows = ()
        self.has_history = False
        self.rows = ()
        self.page = 0
        self.collapsed = set()
        self.selection = None
        self.selected_node = None
        self.detail = None
        self.detail_bridge = None
        self.branches = {}
        self.nodes = {}
        self.highlight = ui_kit.Highlight(app)
        self.grid_columnconfigure(0, weight=1)
        header = app.frame(self, card=True)
        header.grid(row=0, column=0, sticky='ew', pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        app.label(header, tr(app, 'Knowledge map'), 22, bold=True).grid(
            row=0, column=0, sticky='ew', padx=18, pady=(14, 4))
        app.label(header, tr(app, 'Topics from completed practice tests in the selected period.'),
                  13, 'secondary').grid(row=1, column=0, sticky='ew', padx=18)
        app.label(header, tr(app, 'Select a subject to fold its branch or a topic to see its results.'),
                  13, 'secondary').grid(row=2, column=0, sticky='ew', padx=18, pady=(2, 12))
        app.label(header, tr(app, 'Search map topics'), 13, bold=True).grid(
            row=3, column=0, sticky='w', padx=18, pady=(0, 4))
        self.query = ctk.StringVar()
        self.search = ui_kit.search_entry(app, header, self.query)
        self.search.grid(row=4, column=0, sticky='ew', padx=18, pady=(0, 8))
        self.search.bind('<Up>', lambda _event: self.move_match(-1))
        self.search.bind('<Down>', lambda _event: self.move_match(1))
        self.search.bind('<Return>', self.open_active_match)
        self.mistakes_checkbox = ctk.CTkCheckBox(
            header, text=tr(app, 'Only topics with mistakes'), command=self.change_mistakes_filter,
            font=app.font(13), text_color=C['text'], fg_color=C['primary'], hover_color=C['primary_hover'],
        )
        self.mistakes_checkbox.grid(row=5, column=0, sticky='w', padx=18, pady=(0, 14))
        self.search_results = app.frame(header)
        self.search_results.grid(row=6, column=0, sticky='ew', padx=18, pady=(0, 14))
        self.search_results.grid_columnconfigure(0, weight=1)
        self.search_results.grid_remove()
        self.legend = app.label(header, tr(app, '✓ all questions correct · ! wrong or unanswered questions. '
                                                'Each subject counts its topics with either mark.'), 13, 'secondary')
        self.legend.grid(row=7, column=0, sticky='ew', padx=18, pady=(0, 14))
        self.match_index = 0
        self.matches = []
        self.query.trace_add('write', self.search_changed)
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

    def destroy(self):
        self.highlight.cancel()
        super().destroy()

    def visible(self):
        return (self.statistics.map_visible and self.app.current_page == 'Statistics'
                and not self.app.data_restoring)

    def update_report(self, rows, *, has_history=False, reset=False):
        self.report_rows = tuple(rows)
        self.has_history = has_history or bool(self.report_rows)
        if reset:
            self.collapsed.clear()
            self.selection = None
        self.render_report(reset_page=reset)

    def change_mistakes_filter(self):
        if self.visible():
            self.render_report(reset_page=True)
            self.app.scroll.reveal_if_outside(self.mistakes_checkbox)

    def render_report(self, *, reset_page):
        # Search and graph pagination must use the same positions after filtering.
        self.rows = (tuple(row for row in self.report_rows if has_mistakes(row))
                     if self.mistakes_checkbox.get() else self.report_rows)
        last_page = max(0, (len(self.rows) - 1) // PAGE_SIZE)
        self.page = 0 if reset_page else min(self.page, last_page)
        self.render()
        self.filter_topics()

    def search_changed(self, *_):
        self.filter_topics()
        focus = self.focus_get()
        if self.visible() and getattr(focus, 'master', None) is self.search:
            self.app.scroll.reveal_if_outside(self.search)

    def filter_topics(self):
        words = fold(self.query.get()).split()
        self.match_index = 0
        self.matches = []
        if words:
            no_topic = tr(self.app, 'No topic')
            for index, row in enumerate(self.rows):
                topic = no_topic if row['topic_name'] is None else row['topic_name']
                names = fold(f"{topic} {row['subject_name']}")
                if all(word in names for word in words):
                    self.matches.append((index, topic))
        self.render_matches()

    def render_matches(self):
        results = self.search_results
        for child in results.winfo_children():
            child.destroy()
        if not self.query.get().strip():
            results.grid_remove()
            return
        results.grid()
        app = self.app
        if not self.matches:
            message = ('No matching topics with mistakes.' if self.mistakes_checkbox.get()
                       else 'No matching topics in this period.')
            app.label(results, tr(app, message), 13, 'secondary').grid(
                row=0, column=0, sticky='w')
            return
        start = self.match_index // MATCH_PAGE_SIZE * MATCH_PAGE_SIZE
        end = min(start + MATCH_PAGE_SIZE, len(self.matches))
        app.label(results, tr(app, '{v0}–{v1} of {v2} matching topics',
                              v0=start + 1, v1=end, v2=len(self.matches)), 13, 'secondary').grid(
            row=0, column=0, sticky='w', pady=(0, 4))
        active_button = None
        for position, (index, topic) in enumerate(self.matches[start:end], 1):
            row = self.rows[index]
            subject = subject_label(app, (row['subject_id'], row['subject_name']))
            active = start + position - 1 == self.match_index
            button = app.button(results, '', None, anchor='w', primary=active)
            font = button.cget('font')
            label = tr(app, 'Topic: {v0}', v0=topic) if row['topic_name'] is not None else topic
            text = node_lines(label, font, 360) + '\n' + node_lines(subject, font, 360)
            button.configure(text=text, height=18 + 18 * (text.count('\n') + 1),
                             command=lambda i=index, source=button: self.open_match(i, source=source))
            ui_kit.left_align_lines(button)
            button.grid(row=position, column=0, sticky='ew', pady=(0, 4))
            if active:
                active_button = button
        if len(self.matches) > MATCH_PAGE_SIZE:
            actions = app.frame(results)
            actions.grid(row=MATCH_PAGE_SIZE + 1, column=0, sticky='w', pady=(4, 0))
            for label, delta, enabled in (('Previous', -1, start > 0), ('Next', 1, end < len(self.matches))):
                button = app.button(actions, tr(app, label), lambda step=delta: self.change_match_page(step))
                button.configure(state='normal' if enabled else 'disabled')
                button.pack(side='left', padx=(0, 8))
        return active_button

    def change_match_page(self, delta):
        target = (self.match_index // MATCH_PAGE_SIZE + delta) * MATCH_PAGE_SIZE
        if self.visible() and 0 <= target < len(self.matches):
            self.match_index = target
            self.app.scroll.reveal_if_outside(self.render_matches())

    def move_match(self, delta):
        target = self.match_index + delta
        if self.visible() and 0 <= target < len(self.matches):
            self.match_index = target
            self.app.scroll.reveal_if_outside(self.render_matches())
        return 'break'

    def open_active_match(self, _event=None):
        if self.matches:
            self.open_match(self.matches[self.match_index][0])
        return 'break'

    def open_match(self, index, *, source=None):
        if not self.visible() or (source is not None and not source.winfo_exists()):
            return
        row = self.rows[index]
        branch_key = row['subject_id'], row['subject_name']
        key = (*branch_key, row['topic_name'])
        self.collapsed.discard(branch_key)
        target = index // PAGE_SIZE
        if target != self.page:
            # Start from a mapped area before replacing the cards. Tk can
            # leave new nodes unmapped at the old page's scroll offset.
            self.app.scroll.scroll_to_top()
            self.page = target
            self.selection = key
            self.render()
        else:
            self.branches[branch_key].update_expansion()
            self.select_topic(key)
        self.highlight.start(self.detail, DETAIL_HIGHLIGHT)
        self.app.scroll.scroll_to_widget(self.selected_node)
        self.selected_node.focus_set()

    def change_page(self, delta):
        if self.visible() and 0 <= self.page + delta <= (len(self.rows) - 1) // PAGE_SIZE:
            self.page += delta
            self.selection = None
            self.render()
            self.app.scroll.scroll_to_top()

    def render(self):
        self.highlight.cancel()
        self.selected_node = None
        self.detail = None
        self.detail_bridge = None
        self.branches.clear()
        self.nodes.clear()
        for child in self.cards.winfo_children():
            child.destroy()
        if self.report_rows:
            self.legend.grid()
        else:
            self.legend.grid_remove()
        if not self.rows:
            self.selection = None
            if self.report_rows:
                message = 'No topics with mistakes in this period.'
            elif self.has_history:
                message = 'No topic results in this period.'
            else:
                message = 'Complete a practice test to see topic results here.'
            EmptyState(self.app, self.cards, message, scene=None if self.has_history else "map").grid(
                row=0, column=0, sticky="ew", pady=(8, 12))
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
        self.highlight.cancel()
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
        top = node.winfo_rooty()  # Closing another topic's card moves the nodes below it.
        self.clear_detail()
        self.selection = key
        self.selected_node = node
        node.configure(fg_color=C['selected'])
        app = self.app
        card = self.detail = ctk.CTkFrame(branch, corner_radius=12, border_width=2, **DETAIL_HIGHLIGHT[-1])
        card.grid(row=2 * index + 1, column=2, sticky='ew', padx=(0, 14), pady=(0, 8))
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
        deck_notice = app.label(card, '', 13, 'secondary')
        decks = app.button(card, tr(app, 'Open flashcards'), lambda: self.open_flashcards(card, row, deck_notice))
        decks.grid(row=8, column=0, sticky='w', padx=18, pady=(0, 12))
        if row['bank_topic_id'] is None:
            decks.configure(state='disabled')
            deck_notice.configure(text=tr(app, 'Flashcard decks can be linked to an existing topic.'))
            deck_notice.grid(row=9, column=0, sticky='ew', padx=18, pady=(0, 12))
        wrap_labels(card, app)
        if index < len(branch.rows) - 1:
            bridge = self.detail_bridge = ctk.CTkFrame(branch, width=44, height=2, fg_color='transparent')
            bridge.grid(row=2 * index + 1, column=1, sticky='ns')
            graph_line(bridge, relx=0.5, y=0, relheight=1)
        if source is not None:
            self.highlight.start(card, DETAIL_HIGHLIGHT)
            app.scroll.keep_in_place(node, top, card)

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

    def open_flashcards(self, card, row, notice):
        if not self.visible() or not card.winfo_exists() or row['bank_topic_id'] is None:
            return
        try:
            self.app.open_topic_flashcards(row['subject_id'], row['bank_topic_id'])
        except (ValueError, sqlite3.Error) as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'Could not access flashcard data. Please retry.'
            notice.configure(text=tr(self.app, message))
            notice.grid(row=9, column=0, sticky='ew', padx=18, pady=(0, 12))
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
        # The whole subject in this period, whichever page or filter is showing.
        self.counts = status_counts([row for row in graph.report_rows
                                     if (row['subject_id'], row['subject_name']) == key])
        self.grid_columnconfigure(2, weight=1)
        self.subject = app.button(self, '', self.toggle, width=190, primary=True)
        self.subject.grid(row=0, column=0, padx=(14, 0), pady=8)
        for index, row in enumerate(rows):
            topic_key = (*key, row['topic_name'])
            label = tr(app, 'No topic') if row['topic_name'] is None else row['topic_name']
            node = app.button(self, '', None, width=220, anchor='w')
            # No-break spaces: a long first word must not leave the mark alone on its line.
            self.set_label(node, status_mark(row) + '\u00a0\u00a0' + tr(app, '{v0} · {v1}%', v0=label, v1=topic_percent(row)), 190)
            ui_kit.left_align_lines(node)
            node.configure(border_color=self.topic_color(row), border_width=2,
                           command=lambda k=topic_key, button=node: self.pick(k, button))
            # CTkFrame is 200 px tall by default, which would stretch every topic row.
            rail = ctk.CTkFrame(self, width=44, height=2, fg_color='transparent')
            first, last = index == 0, index == len(rows) - 1
            graph_line(rail, relx=0 if first else 0.5, rely=0.5, relwidth=1 if first else 0.5)
            if not (first and last):
                # The first line overruns its rail and is clipped there; half of an odd height would leave a gap.
                graph_line(rail, relx=0.5, rely=0.5 if first else 0, relheight=0.5 if last else 1)
            self.links.append((node, rail))
            graph.nodes[topic_key] = self, index, node, row
        self.update_expansion()

    def set_label(self, button, label, width, footer=''):
        text = node_lines(label, button.cget('font'), width) + footer
        button.configure(text=text, height=max(38, 18 + 18 * (text.count('\n') + 1)))

    @staticmethod
    def topic_color(row):
        return C['warning'] if has_mistakes(row) else C['green']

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
        label = subject_label(self.app, self.key)
        self.set_label(self.subject, ('− ' if expanded else '+ ') + label, 158, '\n' + self.counts)
        for index, (node, rail) in enumerate(self.links):
            if expanded:
                node.grid(row=2 * index, column=2, sticky='ew', padx=(0, 14), pady=8)
                rail.grid(row=2 * index, column=1, sticky='ns')
            else:
                # grid_forget clears CTk's saved placement, so live DPI changes
                # cannot bring back widgets from a collapsed branch.
                node.grid_forget()
                rail.grid_forget()
