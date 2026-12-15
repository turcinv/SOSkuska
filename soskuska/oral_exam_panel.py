"""Oral-practice session UI. Snapshots and feedback stay in this window."""
import random
import sqlite3

import customtkinter as ctk

from localization import tr
from oral_exam import ASSESSMENTS, EXAM_LENGTH, FIELDS, reference_answer
from oral_flashcard import OralFlashcardDraft
from panel_layout import wrap_labels
from tutor_visuals import HERO, HERO_BORDER
import ui_kit


class OralExamPanel(ctk.CTkFrame):
    def __init__(self, tutor):
        app = tutor.app
        super().__init__(tutor, fg_color=HERO, border_color=HERO_BORDER,
                         border_width=1, corner_radius=18)
        self.tutor = tutor
        self.app = app
        self.subjects = {}
        self.questions = []
        self.index = 0
        self.feedback_ready = False
        self.card_draft = None
        self.saved_card = None
        self.finished = False
        self.pending_end = False
        self.grid_columnconfigure(0, weight=1)

        app.label(self, tr(app, 'Oral exam'), 22, bold=True).grid(
            row=0, column=0, sticky='ew', padx=18, pady=(16, 4))
        app.label(self, tr(app, 'Answer up to three questions in your own words. Practice stays in this window.'), 13, 'secondary').grid(
            row=1, column=0, sticky='ew', padx=18, pady=(0, 12))
        app.label(self, tr(app, 'Subject'), 12, 'secondary').grid(row=2, column=0, sticky='ew', padx=18)
        self.subject = ctk.StringVar(master=self)
        self.subject_menu = ui_kit.option_menu(app, self, self.subject, [],
                                              translate_values=False, empty_text='No subjects with questions')
        self.subject_menu.grid(row=3, column=0, sticky='ew', padx=18, pady=(4, 8))
        self.start_button = app.button(self, tr(app, 'Start exam'), self.start, primary=True)
        self.start_button.grid(row=4, column=0, sticky='w', padx=18, pady=(0, 8))
        self.start_notice = app.label(self, '', 13, 'secondary')
        self.start_notice.grid(row=5, column=0, sticky='ew', padx=18, pady=(0, 8))

        self.practice = practice = app.frame(self, card=True)
        practice.grid(row=6, column=0, sticky='ew', padx=18, pady=(0, 16))
        practice.grid_columnconfigure(0, weight=1)
        self.progress = app.label(practice, '', 13, 'accent', bold=True)
        self.progress.grid(row=0, column=0, sticky='ew', padx=16, pady=(14, 4))
        self.question = app.label(practice, '', 17, bold=True)
        self.question.grid(row=1, column=0, sticky='ew', padx=16, pady=(0, 8))
        self.choices_button = app.button(practice, tr(app, 'Show choices'), self.toggle_choices)
        self.choices_button.grid(row=2, column=0, sticky='w', padx=16, pady=(0, 8))
        self.choices = app.label(practice, '', 14, 'secondary')
        self.choices.grid(row=3, column=0, sticky='ew', padx=16, pady=(0, 8))
        app.label(practice, tr(app, 'Your answer (up to 2,000 characters)'), 12, 'secondary').grid(
            row=4, column=0, sticky='ew', padx=16)
        self.answer = ui_kit.textbox(app, practice, 110)
        self.answer.grid(row=5, column=0, sticky='ew', padx=16, pady=(4, 8))
        self.destination = app.label(practice, '', 12, 'secondary')
        self.destination.grid(row=6, column=0, sticky='ew', padx=16, pady=(0, 8))
        actions = app.frame(practice)
        actions.grid(row=7, column=0, sticky='ew', padx=16)
        self.submit_button = app.button(actions, tr(app, 'Get feedback'), lambda: tutor.submit_exam(), primary=True)
        self.submit_button.grid(row=0, column=0, sticky='w', padx=(0, 8), pady=(0, 8))
        self.stop_button = app.button(actions, tr(app, 'Stop'), tutor.stop, width=70)
        self.stop_button.grid(row=0, column=1, sticky='w', pady=(0, 8))
        self.notice = app.label(practice, '', 13, 'secondary')
        self.notice.grid(row=8, column=0, sticky='ew', padx=16, pady=(0, 8))

        self.feedback_card = feedback_card = app.frame(practice, card=True)
        feedback_card.grid(row=9, column=0, sticky='ew', padx=16)
        feedback_card.grid_columnconfigure(0, weight=1)
        self.assessment = app.label(feedback_card, '', 16, 'accent', bold=True)
        self.assessment.grid(row=0, column=0, sticky='ew', pady=(8, 2))
        self.feedback_headings = []
        self.feedback_sections = []
        for index, (_, label) in enumerate(FIELDS):
            heading = app.label(feedback_card, tr(app, label), 14, 'accent', bold=True)
            heading.grid(row=2 * index + 1, column=0, sticky='ew', pady=(8, 2))
            section = app.label(feedback_card, '', 14)
            section.grid(row=2 * index + 2, column=0, sticky='ew', pady=(0, 8))
            self.feedback_headings.append(heading)
            self.feedback_sections.append(section)
        app.label(feedback_card, tr(app, 'Answer from the question bank'), 14, 'accent', bold=True).grid(
            row=7, column=0, sticky='ew', pady=(8, 2))
        self.reference = app.label(feedback_card, '', 14)
        self.reference.grid(row=8, column=0, sticky='ew', pady=(0, 8))
        self.card_button = app.button(feedback_card, tr(app, 'Save as flashcard'), self.open_card_draft)
        self.card_button.grid(row=9, column=0, sticky='w', pady=(4, 8))
        self.open_deck_button = app.button(feedback_card, tr(app, 'Open deck'), self.open_saved_deck)
        self.open_deck_button.grid(row=9, column=0, sticky='w', pady=(4, 8))
        self.open_deck_button.grid_remove()
        self.card_notice = app.label(feedback_card, '', 13, 'secondary')
        self.card_notice.grid(row=10, column=0, sticky='ew')
        self.next_button = app.button(practice, tr(app, 'Next exam question'), self.next_question, primary=True)
        self.next_button.grid(row=11, column=0, sticky='w', padx=16, pady=(8, 0))
        self.end_button = app.button(practice, tr(app, 'End exam'), self.end)
        self.end_button.grid(row=12, column=0, sticky='w', padx=16, pady=(8, 16))
        wrap_labels(self, app)
        wrap_labels(practice, app, inset=32)
        wrap_labels(feedback_card, app, inset=0)
        self.practice.grid_remove()

    @property
    def active(self):
        return bool(self.questions) and not self.finished

    def refresh_subjects(self):
        if self.active:
            return
        try:
            subjects = self.app.store.subjects()
        except sqlite3.Error:
            self.start_notice.configure(text=tr(self.app, 'Could not load subjects. Reopen Oral exam to retry.'))
            return
        self.subjects = {row['name']: row['id'] for row in subjects if row['question_count']}
        self.subject_menu.configure(values=list(self.subjects))
        if self.subject.get() not in self.subjects:
            self.subject.set(next(iter(self.subjects), ''))
        self.start_notice.configure(text='' if self.subjects else tr(
            self.app, 'Add a question to a subject in the question bank to start.'))

    def start(self):
        if not self.tutor.exam_is_visible() or self.active or self.tutor.task is not None or self.card_draft:
            return
        subject_id = self.subjects.get(self.subject.get())
        if subject_id is None:
            return
        try:
            questions = self.app.store.questions(subject_id)
        except sqlite3.Error:
            self.start_notice.configure(text=tr(self.app, 'Could not load questions. Select Start exam to retry.'))
            return
        if not questions:
            self.refresh_subjects()
            self.start_notice.configure(text=tr(self.app, 'This subject has no questions. Choose another subject.'))
            self.controls()
            return
        self.questions = random.sample(questions, min(EXAM_LENGTH, len(questions)))
        self.finished = False
        self.index = 0
        self.practice.grid()
        self.show_question()

    def show_question(self):
        self.feedback_ready = False
        self.saved_card = None
        self.open_deck_button.grid_remove()
        self.card_button.grid()
        self.card_notice.configure(text='')
        self.cancel_end()
        question = self.questions[self.index]
        self.progress.configure(text=tr(self.app, 'Question {v0} of {v1}', v0=self.index + 1, v1=len(self.questions)))
        self.question.configure(text=question['prompt'])
        self.choices.configure(text='\n'.join(f'{letter.upper()}. {question["option_" + letter]}' for letter in 'abcd'))
        self.choices.grid_remove()
        self.choices_button.configure(text=tr(self.app, 'Show choices'))
        self.answer.configure(state='normal')
        self.answer.delete('1.0', 'end')
        self.feedback_card.grid_remove()
        self.next_button.grid_remove()
        self.notice.configure(text='')
        self.end_button.grid()
        self.tutor.set_mochi('waiting')
        self.controls()
        self.app.scroll.reveal_if_outside(self.question)

    def toggle_choices(self):
        showing = bool(self.choices.winfo_manager())
        if showing:
            self.choices.grid_remove()
        else:
            self.choices.grid()
        self.choices_button.configure(text=tr(self.app, 'Show choices' if showing else 'Hide choices'))

    def show_feedback(self, feedback):
        self.feedback_ready = True
        self.review_tip = feedback.review if feedback.assessment != 'uncertain' else ''
        self.assessment.configure(text=tr(self.app, 'Mochi’s assessment: {v0}',
                                          v0=tr(self.app, ASSESSMENTS[feedback.assessment])))
        if feedback.assessment == 'uncertain':
            sections = ('', '', tr(self.app, 'Compare your answer with the answer from the question bank.'))
        else:
            strength = 'Your answer matches the reference.' if feedback.assessment == 'correct' else 'No correct points identified.'
            sections = (feedback.strength or tr(self.app, strength),
                        feedback.gap or tr(self.app, 'No missing points identified.'), feedback.review)
        for heading, label, section in zip(self.feedback_headings, self.feedback_sections, sections):
            label.configure(text=section)
            if section:
                heading.grid()
                label.grid()
            else:
                heading.grid_remove()
                label.grid_remove()
        question = self.questions[self.index]
        reference = reference_answer(question)
        if question['explanation']:
            reference += '\n' + question['explanation']
        self.reference.configure(text=reference)
        self.feedback_card.grid()
        final = self.index + 1 == len(self.questions)
        self.next_button.configure(text=tr(self.app, 'Finish exam' if final else 'Next exam question'))
        self.next_button.grid()
        if final:
            self.end_button.grid_remove()
        self.notice.configure(text='')

    def open_card_draft(self):
        if (not self.tutor.exam_is_visible() or self.tutor.task is not None
                or not self.feedback_ready or self.saved_card is not None or self.card_draft):
            return
        front = self.questions[self.index]['prompt']
        back = self.reference.cget('text')
        if self.review_tip:
            back += '\n\n' + tr(self.app, 'What to review') + '\n' + self.review_tip
        self.card_draft = OralFlashcardDraft(self, front, back)
        self.card_draft.grid(row=10, column=0, sticky='ew', padx=16, pady=(8, 0))
        self.card_draft.refresh()
        self.controls()
        self.app.scroll.reveal_if_outside(self.card_draft.deck_menu)

    def close_card_draft(self, *, saved_card=None):
        draft = self.card_draft
        self.card_draft = None
        self.saved_card = saved_card
        draft.destroy()
        if saved_card is not None:
            self.show_saved_card_notice()
            self.card_button.grid_remove()
            self.open_deck_button.grid()
        self.controls()
        button = self.open_deck_button if saved_card is not None else self.card_button
        self.app.scroll.reveal_if_outside(button)

    def show_saved_card_notice(self):
        _, _, name = self.saved_card
        self.card_notice.configure(text=tr(self.app, 'Card saved in “{v0}”.', v0=name))

    def open_saved_deck(self):
        if (self.saved_card is None or not self.tutor.exam_is_visible()
                or self.app.data_restoring):
            return
        page = self.app.flashcard_page
        if page.has_unfinished_work():
            self.card_notice.configure(text=tr(
                self.app, 'Card saved. Finish your current work in Flashcards before opening this deck.'))
            self.app.scroll.reveal_if_outside(self.card_notice)
            return
        deck_id, card_id, _ = self.saved_card
        self.show_saved_card_notice()
        self.app.navigate('Flashcards', flashcard_location=(deck_id, card_id))

    def next_question(self):
        if (not self.tutor.exam_is_visible() or self.tutor.task is not None or not self.active
                or not self.feedback_ready or self.card_draft):
            return
        if self.index + 1 == len(self.questions):
            self.finish(complete=True)
        else:
            self.index += 1
            self.show_question()

    def end(self):
        if not self.tutor.exam_is_visible() or not self.active or self.tutor.task is not None or self.card_draft:
            return
        if not self.feedback_ready and self.answer.get('1.0', 'end-1c').strip() and not self.pending_end:
            self.pending_end = True
            self.end_button.configure(text=tr(self.app, 'Confirm end exam'))
            return
        self.finish()

    def cancel_end(self):
        self.pending_end = False
        self.end_button.configure(text=tr(self.app, 'End exam'))

    def finish(self, *, complete=False):
        self.finished = True
        self.next_button.grid_remove()
        self.end_button.grid_remove()
        self.notice.configure(text=tr(self.app, 'Exam complete.' if complete else 'Exam ended.'))
        self.refresh_subjects()
        self.controls()

    def update_destination(self):
        endpoint, model = self.tutor.exam_destination()
        self.destination.configure(text=tr(
            self.app, 'Get feedback sends the question, answer key, saved explanation and your answer to {v0} · {v1}.',
            v0=endpoint, v1=model) if endpoint else tr(self.app, 'Connect to Ollama and choose a model to get feedback.'))

    def controls(self):
        busy = self.tutor.task is not None
        picking = not self.active and not busy and not self.card_draft and bool(self.subjects)
        self.subject_menu.configure(state='normal' if picking else 'disabled')
        self.start_button.configure(state='normal' if picking else 'disabled')
        editing = self.active and not self.feedback_ready and not busy
        self.answer.configure(state='normal' if editing else 'disabled')
        self.submit_button.configure(state='normal' if editing else 'disabled')
        can_stop = busy and self.tutor.task.kind == 'oral' and not self.tutor.task.control.cancelled.is_set()
        self.stop_button.configure(state='normal' if can_stop else 'disabled')
        progressing = self.active and not busy and not self.card_draft
        self.end_button.configure(state='normal' if progressing else 'disabled')
        self.next_button.configure(state='normal' if progressing else 'disabled')
        can_draft = self.feedback_ready and not busy and not self.card_draft and self.saved_card is None
        self.card_button.configure(state='normal' if can_draft else 'disabled')
        self.update_destination()
