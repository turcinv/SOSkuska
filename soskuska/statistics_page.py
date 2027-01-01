"""Statistics screen for saved focus, test results and self-assessed reviews."""
from theme import COLORS as C
from localization import tr, duration_text
import sqlite3

import customtkinter as ctk
from knowledge_map import KnowledgeMap
from statistics_chart import DailyFocusChart
from study_statistics import PERIODS, RATINGS, duration
import ui_kit


class StatisticsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent", corner_radius=0)
        self.app = app
        self.report = None
        self.pending_period = None
        self.summary_cards = []
        self.summary_columns = None
        self.selected_day = None
        self.subject_metric = ctk.StringVar(master=self, value='Saved focus time')
        self.subject_card = None
        self.subject_rows = None
        self.map_visible = False
        self.knowledge_map = None
        self.grid_columnconfigure(0, weight=1)
        header = ui_kit.page_header(app, self, tr(app,'Statistics'),
                                    tr(app,'Saved activity only. Choose a period or refresh the report.'), icon='Statistics')
        self.status = header.status
        toolbar = ui_kit.header_actions(app, header)
        toolbar.grid_configure(sticky='ew')  # Refresh stays at the card's right edge.
        toolbar.grid_columnconfigure(0, weight=1)
        self.period=ctk.StringVar(value='Last 7 days')
        self.period_picker=ui_kit.option_menu(app,toolbar,self.period,list(PERIODS),
            command=self.load,width=190)
        self.period_picker.grid(row=0,column=0,sticky='w',padx=(0,12))
        self.refresh_button=app.button(toolbar,tr(app,'Refresh'),self.load,width=95)
        self.refresh_button.grid(row=0,column=1)
        self.map_button = app.button(toolbar, tr(app, 'Knowledge map'), self.toggle_map)
        self.map_button.grid(row=1, column=0, columnspan=2, sticky='w', pady=(8, 0))
        self.body = app.frame(self)
        self.body.grid(row=3, column=0, sticky="ew")
        self.body.grid_columnconfigure(0, weight=1)
        self.bind("<Configure>", self.resize, add="+")

    def resize(self, event):
        self.layout_summary()

    def load(self, period=None):
        period = period or self.pending_period or self.period.get()
        try:
            report = self.app.store.statistics(period)
        except (sqlite3.Error, ValueError):
            self.pending_period = period
            if self.report is not None:
                self.period.set(self.report["period"])
            self.status.configure(text=tr(self.app, 'Could not refresh statistics. Previous report, if any, is unchanged. Press Refresh to retry.'))
            return
        # Replace the visible snapshot only after every query succeeds.
        period_changed = self.report is None or self.report['period'] != report['period']
        self.pending_period = None
        self.period.set(report["period"])
        self.report = report
        self.summary_cards = []
        self.summary_columns = None
        for child in self.body.winfo_children():
            if child is not self.subject_card:
                child.destroy()
        start = report["start_day"] or tr(self.app,"First saved activity")
        self.status.configure(text=tr(self.app, '{v0} → {v1} · Local calendar days · Refresh or reopen to update', v0=start, v1=report['end_day']))
        self.render(report)
        if self.map_visible:
            self.knowledge_map.update_report(report['practice_by_topic'],
                                             has_history=report['has_practice_history'], reset=period_changed)
        if self.app.current_page == "Statistics":
            self.app.scroll.scroll_to_top()

    def toggle_map(self):
        if self.app.current_page != 'Statistics' or self.report is None or self.app.data_restoring:
            return
        self.map_visible = not self.map_visible
        if self.map_visible:
            if self.knowledge_map is None:
                self.knowledge_map = KnowledgeMap(self)
            self.knowledge_map.update_report(self.report['practice_by_topic'],
                                             has_history=self.report['has_practice_history'], reset=True)
            self.body.grid_remove()
            self.knowledge_map.grid(row=3, column=0, sticky='ew')
        else:
            self.knowledge_map.grid_remove()
            self.body.grid()
        self.map_button.configure(text=tr(self.app, 'Statistics overview' if self.map_visible else 'Knowledge map'))
        self.app.scroll.scroll_to_top()

    def card(self, title, row, parent=None):
        card = self.app.frame(parent or self.body, card=True)
        card.grid(row=row, column=0, sticky="ew", pady=(0, 16))
        card.grid_columnconfigure(0, weight=1)
        self.text(card, title, 0, 18, True)
        return card

    def text(self, parent, text, row, size=14, bold=False):
        label = self.app.label(parent, text, size, bold=bold, wraplength=600, justify="left")
        label.grid(row=row, column=0, sticky="ew", padx=18, pady=(10, 10))
        def resize(event):
            if parent.master is getattr(self,"summary",None):
                available=self.app.scroll.logical_pixels(self.summary.winfo_width())
                columns=3 if available>=950 else 1
                # Common parent width avoids one-pixel uniform-grid/wrap oscillation.
                width=max(160,int(available/columns)-(12 if columns==3 else 0)-40)
            else:
                width=max(160,self.app.scroll.logical_pixels(event.width)-36)
            if label.cget("wraplength")!=width:
                label.configure(wraplength=width)
        parent.bind("<Configure>",resize,add="+")
        return label

    def layout_summary(self, event=None):
        if not self.summary_cards:
            return
        columns=3 if self.app.scroll.logical_pixels(self.summary.winfo_width())>=950 else 1
        if columns==self.summary_columns:
            return
        self.summary_columns=columns
        for col in range(3):
            self.summary.grid_columnconfigure(col,weight=1 if col<columns else 0,uniform='metrics' if col<columns else '')
        for index,card in enumerate(self.summary_cards):
            card.grid(row=index//columns,column=index%columns,sticky='nsew',padx=(0,12) if columns==3 and index<2 else 0,pady=(0,16))

    def render(self, report):
        self.summary=self.app.frame(self.body)
        self.summary.grid(row=0,column=0,sticky='ew')
        self.summary.bind('<Configure>',self.layout_summary,add='+')
        focus = self.card(tr(self.app, 'Saved focus time'), 0, self.summary)
        self.text(focus, duration_text(self.app,duration(report["focus_seconds"])), 1, 26, True)
        self.text(focus, tr(self.app, '{v0} sessions · {v1} days with saved focus', v0=report['sessions'], v1=report['focus_days']), 2)
        self.text(focus, tr(self.app, 'Only saved timer sessions count. Running or unsaved time is excluded.'), 3, 12)
        practice = self.card(tr(self.app, 'Practice Tests'), 1, self.summary)
        accuracy = tr(self.app,"No completed tests") if report["practice_accuracy"] is None else tr(self.app,'{v0:.1f}% accuracy',v0=report['practice_accuracy'])
        self.text(practice, accuracy, 1, 26, True)
        self.text(practice, tr(self.app, '{v0} completed tests · {v1}/{v2} correct · {v3} answered', v0=report['practice_completed'], v1=report['practice_correct'], v2=report['practice_questions'], v3=report['practice_answered']), 2)
        self.text(practice, tr(self.app, 'Each question has equal weight. Unanswered questions count as incorrect. In-progress tests are excluded.'), 3, 12)
        reviews = self.card(tr(self.app, 'Flashcard reviews'), 2, self.summary)
        self.text(reviews, tr(self.app, '{v0} saved ratings', v0=report['reviews']), 1, 26, True)
        self.text(reviews, " · ".join(f'{tr(self.app,rating)}: {report["rating_counts"][rating]}' for rating in RATINGS), 2)
        self.text(reviews, tr(self.app, 'Self-assessments, not measured accuracy or mastery. Repeated reviews count separately.'), 3, 12)
        self.summary_cards=[focus,practice,reviews]
        self.layout_summary()
        daily = self.card(tr(self.app, 'Daily activity'), 1)
        self.text(daily, tr(self.app, 'Bars show saved focus time. Select a day or use Tab and the Left and Right arrow keys.'), 1, 12)
        detail = self.text(daily, "", 2, 14, True)

        def show_day(day):
            self.selected_day = day["day"]
            detail.configure(text=tr(self.app, '{v0} · {v1} · {v2} tests · {v3} reviews',
                                     v0=day["day"], v1=duration_text(self.app, duration(day["seconds"])),
                                     v2=day["practice"], v3=day["reviews"]))

        self.daily_chart = DailyFocusChart(daily, self.app, report["daily"], self.selected_day, show_day)
        self.daily_chart.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 12))

        if self.subject_card is None:
            # Keep the dropdown alive across report refreshes. CTk can retain scaling
            # callbacks for a destroyed native menu.
            self.subject_card = self.card(tr(self.app, 'Subject progress'), 2)
            metrics = ['Saved focus time', 'Practice accuracy']
            metric_font = self.app.font()
            picker_width = max(metric_font.measure(tr(self.app, metric)) for metric in metrics) + 56
            self.subject_picker = ui_kit.option_menu(
                self.app, self.subject_card, self.subject_metric, metrics,
                command=self.render_subject_progress, width=picker_width, font=metric_font)
            self.subject_picker.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 8))
        self.render_subject_progress()
        footer = self.app.frame(self.body)
        footer.grid(row=3, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        self.text(footer, tr(self.app, 'Saved history survives source edits/deletions. Focus uses its saved date; tests use completion time and reviews use rating time in the system time zone. No study time is inferred from tests or flashcards.'), 0, 12)

    def render_subject_progress(self, _selection=None):
        if self.subject_rows is not None:
            self.subject_rows.destroy()
        # Rebuild only this panel from the currently displayed snapshot.
        subjects = self.subject_rows = self.app.frame(self.subject_card)
        subjects.grid(row=2, column=0, sticky="ew")
        subjects.grid_columnconfigure(0, weight=1)
        self.subject_bars = []
        focus_mode = self.subject_metric.get() == 'Saved focus time'
        if focus_mode:
            rows = self.report['focus_by_subject']
            caption = 'Bars show each subject’s share of saved focus time.'
            empty = 'No saved focus sessions in this period.'
            limit = 'Showing the 50 subjects with the most focus time. Totals include all subjects.'
        else:
            rows = sorted(self.report['practice_by_subject'], key=lambda row: (
                row['correct'] / row['questions'], -row['questions'], (row['name'] or '').casefold()))
            caption = 'Bars show correct answers out of all questions. Lowest accuracy appears first.'
            empty = 'No completed tests'
            limit = 'Showing the 50 subjects with the lowest accuracy. Totals include all subjects.'
        self.text(subjects, tr(self.app, caption if rows else empty), 0, 12).grid_configure(pady=(2, 8))
        for index, row in enumerate(rows[:50], start=1):
            name = row["name"] or tr(self.app, "Unassigned sessions")
            if row["subject_id"] is None and row["name"]:
                name += tr(self.app, " (subject deleted / unavailable)")
            if focus_mode:
                ratio = row['seconds'] / self.report['focus_seconds']
                detail = tr(self.app, '{v0} · Sessions: {v1} · {v2:.1f}%',
                            v0=duration_text(self.app, duration(row['seconds'])), v1=row['sessions'], v2=ratio * 100)
            else:
                ratio = row['correct'] / row['questions']
                detail = tr(self.app, '{v0:.1f}% · {v1}/{v2} correct · Tests: {v3}',
                            v0=ratio * 100, v1=row['correct'], v2=row['questions'], v3=row['attempts'])
            self.text(subjects, name, index * 3 - 2, bold=True).grid_configure(pady=(8, 0))
            self.text(subjects, detail, index * 3 - 1, 12).grid_configure(pady=(0, 4))
            bar = ctk.CTkProgressBar(subjects, height=8, fg_color=C['raised'],
                                     progress_color=C['accent'] if ratio else C['raised'])
            bar.grid(row=index * 3, column=0, sticky="ew", padx=18, pady=(0, 12))
            bar.set(ratio)
            self.subject_bars.append(bar)
        if len(rows) > 50:
            self.text(subjects, tr(self.app, limit), 151, 12)
