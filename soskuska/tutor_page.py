"""Optional Ollama chat with local history; all widget access stays on the Tk thread."""
from localization import tr
import queue
import sqlite3

import customtkinter as ctk
from chat_flashcards import ChatFlashcards
from ollama_client import OllamaError, endpoint_url
from oral_exam import FEEDBACK_FORMAT, exam_messages, parse_feedback
from oral_exam_panel import OralExamPanel
from tutor import LANGUAGES, TutorTask, chat_messages, validated_prompt
from tutor_subject import subject_reference
from panel_layout import wrap_labels
from theme import COLORS as C
from tutor_visuals import CHAT, CHAT_TEXT, HERO, HERO_BORDER, MOCHI_LABELS, TutorTranscript, mochi_image
import ui_kit


QUICK_ACTIONS = (
    ('Explain simply', 'Explain this topic in simple steps:'),
    ('Give me a hint', 'Give me one hint, without revealing the answer:'),
    ('Quiz me', 'Ask me one practice question at a time about:'),
)
NO_SUBJECT_CONTEXT = 'No subject context'
UNAVAILABLE_SUBJECT = 'Selected subject unavailable'


class TutorPage(ctk.CTkFrame):
    conversation_id = None
    conversation_endpoint = None
    conversation_model = None
    unsaved_reply = False
    def __init__(self, parent, app):
        super().__init__(parent, fg_color='transparent', corner_radius=0)
        self.app = app
        self.turns = []
        self.task = None
        self.prepared_question = False
        self.chat_cards = None
        self.oral_exam = None
        self.oral_active = False
        self.exam_chunks = []
        self.closed = False
        self.connected_endpoint = None
        self.models = []
        self.pending_clear = False
        self.conversation_id = None; self.conversation_revision = 0
        self.conversation_endpoint = None; self.conversation_model = None
        self.unsaved_reply = False; self.pending_discard = False; self.pending_delete = None; self.pending_recover = False
        self.layout_mode = None
        self.recovery_columns = None
        self.history_offset = 0; self.history_rows = {}; self.history_has_next = False
        self.grid_columnconfigure(0, weight=1)
        hero = ctk.CTkFrame(self, fg_color=HERO, border_color=HERO_BORDER,
                            border_width=1, corner_radius=18)
        hero.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, ui_kit.PAGE_GAP))
        hero.grid_columnconfigure(1, weight=1)
        self.mochi_images = {state: mochi_image(state) for state in MOCHI_LABELS}
        self.mochi_avatar = ctk.CTkLabel(hero, text='', width=72, height=72)
        self.mochi_avatar.grid(row=0, column=0, padx=(18, 14), pady=(16, 10), sticky='n')
        heading = app.frame(hero)
        heading.grid(row=0, column=1, sticky='ew', padx=(0, 18), pady=(14, 8))
        heading.grid_columnconfigure(0, weight=1)
        app.label(heading, tr(app, 'AI Tutor'), ui_kit.TITLE_SIZE, bold=True).grid(row=0, column=0, sticky='ew')
        self.mochi_label = app.label(heading, '', 13, 'accent', bold=True)
        self.mochi_label.grid(row=1, column=0, sticky='ew')
        self.set_mochi('waiting')
        self.status = app.label(heading, tr(app, 'Not connected. Start Ollama, then connect to load its models.'),
                                ui_kit.STATUS_SIZE, 'secondary')
        self.status.grid(row=2, column=0, sticky='ew', pady=(2, 0))
        self.exam_toggle = app.button(heading, tr(app, 'Oral exam'), self.toggle_exam)
        self.exam_toggle.grid(row=3, column=0, sticky='w', pady=(8, 2))
        wrap_labels(heading, app, inset=0)
        self.practice_suggestion = None
        self.suggestion_panel = app.frame(heading)
        self.suggestion_panel.grid(row=4, column=0, sticky='ew', pady=(6, 0))
        self.suggestion_panel.grid_columnconfigure(0, weight=1)
        study_actions = app.frame(self.suggestion_panel)
        study_actions.grid(row=0, column=0, sticky='w')
        self.suggest_button = app.button(
            study_actions, tr(app, 'What should I practise?'), self.suggest_practice)
        self.suggest_button.grid(row=0, column=0, sticky='w', padx=(0, 8))
        self.review_button = app.button(study_actions, tr(app, 'Review mistakes'), self.review_mistakes)
        self.review_button.grid(row=0, column=1, sticky='w')
        self.suggestion_label = app.label(self.suggestion_panel, '', 13)
        self.suggestion_label.grid(row=1, column=0, sticky='ew', pady=(8, 0))
        self.practice_topic_button = app.button(
            self.suggestion_panel, tr(app, 'Open practice setup'), self.open_suggested_practice)
        self.practice_topic_button.grid(row=2, column=0, sticky='w', pady=(6, 0))
        self.review_notice = app.label(self.suggestion_panel, '', 13, 'secondary')
        self.review_notice.grid(row=3, column=0, sticky='ew', pady=(8, 0))
        self.review_notice.grid_remove()
        wrap_labels(self.suggestion_panel, app, inset=0)
        self.clear_practice_suggestion()
        self.chat_info = tr(app, 'Chats are saved locally and included in backups. Send shares the chat and any selected subject excerpts with Ollama. Check important facts in AI replies.')
        self.info = app.label(hero, self.chat_info, 12, 'secondary')
        self.info.grid(row=1, column=0, columnspan=2, sticky='ew', padx=18, pady=(0, 12))
        wrap_labels(hero, app)

        self.setup=app.frame(self)
        self.setup.grid(row=1,column=0,sticky='ew')
        connection=app.frame(self.setup,card=True)
        connection.grid_columnconfigure(0,weight=1)
        self.connection_toggle = app.button(
            connection, tr(app, 'Connection settings'), self.toggle_connection_settings)
        self.connection_toggle.grid(row=0, column=0, sticky='w', padx=18, pady=(14, 8))
        self.connection_destination = app.label(connection, '', 12, 'secondary')
        self.connection_destination.grid(row=1, column=0, sticky='ew', padx=18, pady=(0, 14))
        self.connection_settings = settings = app.frame(connection)
        settings.grid(row=2, column=0, sticky='ew', padx=18, pady=(0, 16))
        settings.grid_columnconfigure(0, weight=1)
        app.label(settings,tr(app,'Ollama server URL'),12,'secondary').grid(row=0,column=0,sticky='ew',pady=(0,4))
        self.endpoint_text = ctk.StringVar(master=self, value=app.preferences['ollama_endpoint'])
        self.endpoint=ui_kit.entry(app,settings,textvariable=self.endpoint_text)
        self.endpoint.grid(row=1,column=0,sticky='ew')
        connect_actions = app.frame(settings)
        connect_actions.grid(row=2, column=0, sticky='w', pady=(8,12))
        self.connect_button=app.button(connect_actions,tr(app,'Connect / refresh'),self.connect,width=155)
        self.connect_button.grid(row=0,column=0)
        self.connect_stop = app.button(connect_actions, tr(app, 'Stop'), self.stop, width=70)
        self.connect_stop.grid(row=0, column=1, padx=(8, 0))
        self.connect_stop.grid_remove()
        options=app.frame(settings)
        options.grid(row=3,column=0,sticky='ew')
        options.grid_columnconfigure(0,weight=1)
        self.preferred_model=app.preferences['ollama_model']
        self.model=ctk.StringVar(value=self.preferred_model or 'Connect to load models')
        self.model_menu=ui_kit.option_menu(app,options,self.model,[],translate_values=False,empty_text='Connect to load models' if not self.preferred_model else None,state='disabled')
        app.label(options,tr(app,'Model'),12,'secondary').grid(row=0,column=0,sticky='w')
        self.model_menu.grid(row=1,column=0,sticky='ew')
        self.language=ctk.StringVar(value=app.preferences['answer_language'])
        self.language_menu=ui_kit.option_menu(app,options,self.language,list(LANGUAGES),width=125)
        app.label(options,tr(app,'Answer language'),12,'secondary').grid(row=2,column=0,sticky='w',pady=(12,0))
        self.language_menu.grid(row=3,column=0,sticky='w')
        wrap_labels(connection, app)
        settings.grid_remove()

        history=app.frame(self.setup,card=True)
        history.grid_columnconfigure(0,weight=1)
        app.label(history,tr(app,'Choose saved conversation'),16,bold=True).grid(row=0,column=0,sticky='ew',padx=18,pady=(16,8))
        self.history_choice=ctk.StringVar(value='Choose saved conversation')
        self.history_menu=ui_kit.option_menu(app,history,self.history_choice,[],translate_values=False,empty_text='No saved conversations',command=lambda _:self.cancel_delete())
        self.history_menu.grid(row=1,column=0,sticky='ew',padx=18)
        history_actions=app.frame(history)
        history_actions.grid(row=2,column=0,sticky='w',padx=18,pady=(8,12))
        self.open_button=app.button(history_actions,tr(app,'Open'),self.open_history,width=70);self.open_button.pack(side='left',padx=(0,8))
        self.history_refresh_button = app.button(history_actions, tr(app, 'Refresh'), self.refresh_history_from_button, width=85)
        self.history_refresh_button.pack(side='left', padx=(0, 8))
        self.delete_button=app.button(history_actions,tr(app,'Delete'),self.delete_history,width=85);self.delete_button.pack(side='left')
        pages=app.frame(history)
        pages.grid(row=3,column=0,sticky='w',padx=18,pady=(0,16))
        self.history_previous=app.button(pages,tr(app,'Previous chats'),lambda:self.history_page(-1),width=125);self.history_previous.pack(side='left',padx=(0,8))
        self.history_next=app.button(pages,tr(app,'Next chats'),lambda:self.history_page(1),width=110);self.history_next.pack(side='left')
        wrap_labels(history, app)
        self.setup_cards = (connection, history)
        model_width = app.font().measure(tr(app, 'Connect to load models')) + 90
        history_width = sum(button.cget('width') for button in
                            (self.open_button, self.history_refresh_button, self.delete_button)) + 56
        paging_width = self.history_previous.cget('width') + self.history_next.cget('width') + 48
        self.setup_width = max(340, model_width, history_width, paging_width)

        self.conversation = conversation = app.frame(self,card=True)
        conversation.grid(row=2,column=0,sticky='ew')
        conversation.grid_columnconfigure(0,weight=1)
        self.owner=app.label(conversation,tr(app,'New chat — saved locally when you Send.'),13,'secondary')
        self.owner.grid(row=0,column=0,sticky='ew',padx=18,pady=(16,8))
        self.transcript = TutorTranscript(
            conversation, height=300, font=app.font(15), wrap='word', state='disabled',
            fg_color=CHAT, text_color=CHAT_TEXT, border_width=1, border_color='#655777',
            scrollbar_button_color='#74628D', scrollbar_button_hover_color='#9C83BD',
            corner_radius=12,
        )
        self.transcript.grid(row=1,column=0,sticky='ew',padx=18,pady=(0,12))
        scope = app.frame(conversation)
        scope.grid(row=3, column=0, sticky='ew', padx=18, pady=(0, 10))
        scope.grid_columnconfigure(0, weight=1)
        app.label(scope, tr(app, 'Study subject'), 12, 'secondary').grid(row=0, column=0, sticky='w')
        self.subject_context = ctk.StringVar(master=self, value=NO_SUBJECT_CONTEXT)
        self.context_subject_ids = {}
        self.subject_context_menu = ui_kit.option_menu(
            app, scope, self.subject_context, [NO_SUBJECT_CONTEXT],
            command=self.set_subject_context, translate_values='named_choices')
        self.subject_context_menu.grid(row=1, column=0, sticky='ew', pady=(4, 0))
        self.subject_context_notice = app.label(
            scope, tr(app, 'Send shares excerpts from this subject with the displayed Ollama server.'), 12, 'secondary')
        self.subject_context_notice.grid(row=2, column=0, sticky='ew', pady=(4, 0))
        self.subject_context_notice.grid_remove()
        wrap_labels(scope, app, inset=0)
        app.label(conversation,tr(app,'Your question (up to 4,000 characters)'),12,'secondary').grid(row=4,column=0,sticky='ew',padx=18)
        self.prompt=ui_kit.textbox(app,conversation,100)
        self.prompt.configure(border_color=C['outline'])
        self.prompt.grid(row=6,column=0,sticky='ew',padx=18,pady=(4,12))
        shortcuts = app.frame(conversation)
        shortcuts.grid(row=5, column=0, sticky='ew', padx=18, pady=(4, 2))
        self.quick_buttons = []
        for column, (label, template) in enumerate(QUICK_ACTIONS):
            button = app.button(shortcuts, tr(app, label), lambda text=template: self.quick_draft(text))
            button.configure(width=app.font(13).measure(tr(app, label)) + 26, height=30,
                             corner_radius=14, font=app.font(13), fg_color=C['selected'])
            button.grid(row=0, column=column, sticky='w', padx=(0, 8))
            self.quick_buttons.append(button)
        actions=app.frame(conversation)
        actions.grid(row=7,column=0,sticky='ew',padx=18,pady=(0,12))
        self.send_button=app.button(actions,tr(app,'Send'),self.send,primary=True,width=95);self.send_button.pack(side='left',padx=(0,8))
        self.stop_button=app.button(actions,tr(app,'Stop'),self.stop,width=85);self.stop_button.pack(side='left',padx=(0,8))
        self.clear_button=app.button(actions,tr(app,'New chat'),self.new_chat,width=120);self.clear_button.pack(side='left')
        self.recovery=app.frame(conversation)
        self.recovery.grid(row=8,column=0,sticky='ew',padx=18,pady=(0,16))
        self.retry_button=app.button(self.recovery,tr(app,'Retry save reply'),self.retry_save,width=145)
        self.discard_button=app.button(self.recovery,tr(app,'Discard unsaved'),self.discard_unsaved,width=155)
        self.recover_button=app.button(self.recovery,tr(app,'Mark interrupted'),self.recover_pending,width=155)
        self.recovery.bind('<Configure>',self.layout_recovery,add='+')
        self.feedback=app.label(conversation,self.status.cget("text"),12,"secondary")
        self.feedback.grid(row=9,column=0,sticky="ew",padx=18,pady=(0,16))
        wrap_labels(conversation,app)
        self.bind('<Configure>', self.resize, add='+')
        self.endpoint_trace = self.endpoint_text.trace_add('write', self.update_destination)
        self.model_trace = self.model.trace_add('write', self.update_destination)
        self.controls()
        self.poll_job = self.after(50, self.poll)

    def set_status(self,text):
        self.status.configure(text=text)
        self.feedback.configure(text=text)

    def set_mochi(self, state):
        self.mochi_state = state
        self.mochi_avatar.configure(image=self.mochi_images[state])
        self.mochi_label.configure(text=tr(self.app, MOCHI_LABELS[state]))

    def clear_practice_suggestion(self):
        self.practice_suggestion = None
        self.suggestion_label.grid_remove()
        self.practice_topic_button.grid_remove()

    def suggest_practice(self):
        if self.closed or self.oral_active or self.app.current_page != 'AI Tutor':
            return
        self.clear_practice_suggestion()
        self.review_notice.grid_remove()
        try:
            suggestion = self.app.store.weakest_practice_topic()
        except sqlite3.Error:
            message = tr(self.app, 'Could not load a practice suggestion. Try again.')
        else:
            if suggestion is None:
                message = tr(self.app, 'No recent weak topic found. Complete tests with topic questions to get suggestions.')
            else:
                self.practice_suggestion = suggestion
                message = tr(self.app, 'Mochi suggests {v0} · {v1}. You got {v2} of {v3} correct over the last 30 days.',
                             v0=suggestion['subject_name'], v1=suggestion['topic_name'],
                             v2=suggestion['correct'], v3=suggestion['questions'])
                self.practice_topic_button.grid()
        self.suggestion_label.configure(text=message)
        self.suggestion_label.grid()

    def open_suggested_practice(self):
        suggestion = self.practice_suggestion
        if suggestion is None or self.closed or self.oral_active or self.app.current_page != 'AI Tutor':
            return
        self.app.navigate('Practice Tests')
        practice = self.app.practice_page
        if self.app.current_page == 'Practice Tests' and practice.load_ok:
            practice.prepare_for(suggestion['subject_id'], topic_id=suggestion['topic_id'])

    def review_mistakes(self):
        if (self.closed or self.oral_active or self.app.current_page != 'AI Tutor'
                or self.app.data_restoring):
            return
        self.clear_practice_suggestion()
        try:
            attempt_id = self.app.store.latest_practice_with_mistakes()
        except sqlite3.Error:
            message = 'Could not load practice mistakes. Try again.'
        else:
            if attempt_id is not None:
                self.review_notice.grid_remove()
                self.app.navigate('Practice Tests')
                practice = self.app.practice_page
                if self.app.current_page == 'Practice Tests' and practice.load_ok:
                    practice.view_result(attempt_id, prefer_active=True, missed_only=True)
                return
            message = 'No completed tests with mistakes or unanswered questions yet.'
        self.review_notice.configure(text=tr(self.app, message))
        self.review_notice.grid()

    def quick_draft(self, template):
        if self.closed or self.task is not None or self.unsaved_reply:
            return
        if self.prompt.get('1.0', 'end-1c'):
            self.set_status(tr(self.app, 'Your draft is kept. Clear the question to use a quick action.'))
        else:
            self.pending_clear = False
            self.prepared_question = False
            self.clear_button.configure(text=tr(self.app, 'New chat'))
            self.prompt.insert('1.0', tr(self.app, template) + ' ')
            self.set_status(tr(self.app, 'Add your topic, then select Send.'))
            self.controls()
        self.prompt.focus_set()
        self.prompt.see('insert')

    def resize(self, event):
        self.layout_workspace(event.width)

    def layout_workspace(self, width):
        available = self.app.scroll.logical_pixels(width)
        side_panel = available >= max(950, self.setup_width + 540)
        columns = 2 if not side_panel and not self.oral_active and available >= 2 * self.setup_width + 12 else 1
        panel_pixels = self.app.scroll.native_pixels(self.setup_width) if side_panel else 0
        layout = (side_panel, columns, panel_pixels, self.oral_active)
        if layout == self.layout_mode:
            return
        self.layout_mode = layout
        self.grid_columnconfigure(1, minsize=panel_pixels)
        self.setup.grid(row=1, column=int(side_panel), sticky='new')
        panel = self.oral_exam if self.oral_active else self.conversation
        panel.grid(row=1 if side_panel else 2, column=0, sticky='new',
                   padx=(0, 12) if side_panel else 0)
        self.transcript.configure(height=300 if side_panel else 220)
        for col in range(2):
            self.setup.grid_columnconfigure(col,weight=1 if col<columns else 0,uniform='tutor-setup' if col<columns else '')
        for index,card in enumerate(self.setup_cards):
            if self.oral_active and index == 1:
                card.grid_remove()
            else:
                card.grid(row=index//columns,column=index%columns,sticky='nsew',padx=(0,12) if columns==2 and index==0 else 0,pady=(0,16))

    def toggle_exam(self):
        if self.task is not None or self.unsaved_reply:
            return
        self.oral_active = not self.oral_active
        if self.oral_active:
            if self.oral_exam is None:
                self.oral_exam = OralExamPanel(self)
            self.conversation.grid_remove()
            self.suggestion_panel.grid_remove()
            self.info.configure(text=tr(self.app, 'Chat and Oral exam share the Ollama settings below. AI feedback can be wrong. Check it against your course materials.'))
            self.chat_mochi_state = self.mochi_state
            self.oral_exam.refresh_subjects()
            self.set_mochi('success' if self.oral_exam.feedback_ready else 'waiting')
        else:
            self.oral_exam.cancel_end()
            self.oral_exam.grid_remove()
            self.clear_practice_suggestion()
            self.suggestion_panel.grid()
            self.info.configure(text=self.chat_info)
            self.set_mochi(self.chat_mochi_state)
        self.exam_toggle.configure(text=tr(self.app, 'Back to chat' if self.oral_active else 'Oral exam'))
        self.layout_workspace(self.winfo_width())
        self.controls()

    def toggle_connection_settings(self):
        if self.task is not None and self.task.kind == 'models':
            return
        if self.connection_settings.winfo_manager():
            self.connection_settings.grid_remove()
            label = 'Connection settings'
        else:
            self.connection_settings.grid()
            label = 'Hide connection settings'
        self.connection_toggle.configure(text=tr(self.app, label))

    def update_destination(self, *_):
        endpoint, model = self.exam_destination()
        text = (tr(self.app, 'Ollama server: {v0} · Model: {v1}', v0=endpoint, v1=model)
                if endpoint is not None else tr(self.app, 'Connect and choose a model in Connection settings.'))
        self.connection_destination.configure(text=text)
        if self.oral_active:
            self.oral_exam.update_destination()

    def exam_is_visible(self):
        return self.oral_active and self.app.current_page == 'AI Tutor'

    def exam_destination(self):
        try:
            endpoint = endpoint_url(self.endpoint_text.get())
        except OllamaError:
            return None, None
        model = self.model.get()
        if endpoint == self.connected_endpoint and model in self.models:
            return endpoint, model
        return None, None

    def layout_recovery(self,event):
        columns=3 if self.app.scroll.logical_pixels(event.width)>=850 else 2
        if columns==self.recovery_columns:
            return
        self.recovery_columns=columns
        for index,button in enumerate((self.retry_button,self.discard_button,self.recover_button)):
            button.grid(row=index//columns,column=index%columns,sticky='w',padx=(0,8),pady=(0,8))

    def can_prepare_question(self):
        return (not self.closed and self.task is None and not self.unsaved_reply
                and not self.chat_card_editing
                and not any((self.pending_clear, self.pending_discard, self.pending_delete, self.pending_recover))
                and self.conversation_id is None and not self.turns
                and not self.prompt.get('1.0', 'end-1c'))

    def prepare_question_draft(self, prompt):
        if not self.can_prepare_question() or not prompt or len(prompt) > 4000:
            return False
        if self.oral_active:
            self.toggle_exam()
        # A practice explanation (especially Hint) owns exactly the subject
        # data shown in its preview. Do not inherit a chat's selected records.
        self.prepared_question = True
        self.set_subject_context(NO_SUBJECT_CONTEXT)
        self.prompt.insert('1.0', prompt)
        self.set_status(tr(self.app, 'Question draft prepared. Review the server, model and answer language. Connect if needed; only Send generates an answer.'))
        self.controls()
        self.prompt.focus_set()
        self.prompt.see('1.0')
        self.after_idle(lambda: self.reveal_question_draft(prompt))
        return True

    def reveal_question_draft(self, prompt):
        if (not self.closed and self.app.current_page == 'AI Tutor'
                and self.prompt.get('1.0', 'end-1c') == prompt):
            self.app.scroll.scroll_to_widget(self.prompt)

    def load(self):
        self.pending_clear = False  # Navigation preserves chat; cancels clear confirmation.
        self.clear_practice_suggestion()
        self.review_notice.grid_remove()
        self.clear_button.configure(text=tr(self.app, 'New chat'))
        self.cancel_delete()
        self.cancel_recovery()
        self.refresh_history()
        self.refresh_context_subjects()
        if self.oral_active:
            self.oral_exam.cancel_end()
            self.oral_exam.refresh_subjects()
            self.oral_exam.controls()

    def set_subject_context(self, choice):
        if self.prepared_question:
            choice = NO_SUBJECT_CONTEXT
        self.subject_context.set(choice)
        if choice in self.context_subject_ids and choice != UNAVAILABLE_SUBJECT:
            self.subject_context_notice.grid()
        else:
            self.subject_context_notice.grid_remove()

    def refresh_context_subjects(self):
        try:
            subjects = self.app.store.subject_choices()
        except sqlite3.Error:
            self.set_status(tr(self.app, 'Could not load study subjects. Reopen AI Study Studio to retry.'))
            return
        current = self.subject_context.get()
        current_id = self.context_subject_ids.get(current)
        choices = {f'Subject: {subject["name"]}': subject['id'] for subject in subjects}
        self.subject_context_menu.configure(values=[NO_SUBJECT_CONTEXT, *choices])
        selected = next((name for name, sid in choices.items() if sid == current_id), NO_SUBJECT_CONTEXT)
        if current_id is not None and selected == NO_SUBJECT_CONTEXT:
            choices[UNAVAILABLE_SUBJECT] = current_id
            selected = UNAVAILABLE_SUBJECT
        self.context_subject_ids = choices
        self.set_subject_context(selected)

    def apply_preferences(self, saved, previous):
        # Called only after explicit Settings Save; never starts networking.
        endpoint_changed = saved['ollama_endpoint'] != previous['ollama_endpoint']
        model_changed = saved['ollama_model'] != previous['ollama_model']
        if endpoint_changed:
            self.endpoint.delete(0, 'end')
            self.endpoint.insert(0, saved['ollama_endpoint'])
            # Remembering the already connected server must retain chat ownership.
            if saved['ollama_endpoint'] != self.connected_endpoint:
                self.connected_endpoint = None
                self.models = []
                self.app.ai_status.configure(text=tr(self.app, '○  AI not connected'))
        if model_changed:
            self.preferred_model = saved['ollama_model']
        if endpoint_changed or model_changed:
            if not self.models:
                self.model_menu.configure(values=[],empty_text=None if self.preferred_model else 'Connect to load models')
            self.model.set(self.preferred_model if not self.models or self.preferred_model in self.models else '')
            self.set_status(tr(self.app, 'Saved AI preferences applied. Connect to check available models.'))
        if saved['answer_language'] != previous['answer_language']:
            self.language.set(saved['answer_language'])
        self.controls()

    def controls(self):
        busy = self.task is not None
        chat_locked = busy or self.unsaved_reply or self.chat_card_editing
        self.exam_toggle.configure(state='disabled' if busy or self.unsaved_reply else 'normal')
        if self.oral_active:
            self.oral_exam.controls()
        connecting = busy and self.task.kind == 'models'
        self.connection_toggle.configure(state='disabled' if connecting else 'normal')
        self.update_destination()
        if connecting:
            self.connect_stop.grid()
            self.connect_stop.configure(state='disabled' if self.task.control.cancelled.is_set() else 'normal')
        else:
            self.connect_stop.grid_remove()
        self.endpoint.configure(state='disabled' if busy else 'normal')
        self.connect_button.configure(state='disabled' if busy else 'normal')
        self.model_menu.configure(state='normal' if self.models and not busy else 'disabled')
        self.language_menu.configure(state='disabled' if busy else 'normal')
        self.subject_context_menu.configure(state='disabled' if chat_locked or self.prepared_question else 'normal')
        self.send_button.configure(state='normal' if self.models and not chat_locked else 'disabled')
        self.stop_button.configure(state='normal' if busy else 'disabled')
        self.clear_button.configure(state='disabled' if chat_locked else 'normal')
        for button in (self.open_button, self.delete_button):
            button.configure(state='disabled' if chat_locked else 'normal')
        for button in (self.history_refresh_button, self.history_menu):
            button.configure(state='disabled' if busy or self.unsaved_reply else 'normal')
        self.history_previous.configure(state='normal' if self.history_offset and not busy and not self.unsaved_reply else 'disabled')
        self.history_next.configure(state='normal' if self.history_has_next and not busy and not self.unsaved_reply else 'disabled')
        self.retry_button.configure(state='normal' if self.unsaved_reply and not busy else 'disabled')
        self.discard_button.configure(state='normal' if self.unsaved_reply and not busy else 'disabled')
        self.recover_button.configure(state='normal' if self.turns and self.turns[-1]['status']=='pending' and not chat_locked else 'disabled')
        for button in self.quick_buttons:
            button.configure(state='disabled' if busy or self.unsaved_reply else 'normal')
        self.prompt.configure(state='disabled' if busy else 'normal')
        if (self.chat_cards is None and self.conversation_id is not None and not self.unsaved_reply
                and any(turn['status'] == 'completed' for turn in self.turns)):
            self.chat_cards = ChatFlashcards(self)
            self.chat_cards.grid(row=2, column=0, sticky='ew', padx=18, pady=(0, 12))
        if self.chat_cards is not None:
            self.chat_cards.sync()

    @property
    def chat_card_editing(self):
        return self.chat_cards is not None and self.chat_cards.draft is not None

    def append(self, *sections):
        self.transcript.configure(state='normal')
        try:
            for text, style in sections:
                self.transcript.insert('end', text, (style,))
        finally:
            self.transcript.configure(state='disabled')
        if self.app.current_page == 'AI Tutor':
            self.transcript.see('end')

    def show_turn(self, question, model):
        self.append(
            (tr(self.app, 'You') + '\n', 'user_heading'),
            (question + '\n', 'user_message'),
            (tr(self.app, 'Mochi · {v0}', v0=model) + '\n', 'assistant_heading'),
        )
        self.transcript.start_reply()

    def show_reply_status(self, notice, *, answer=''):
        self.transcript.style_reply(answer, final=True)
        self.append(('\n', 'assistant_message'),
                    (tr(self.app, '\n[{v0}]\n', v0=notice), 'reply_status'))

    def show_saved_interruption(self):
        bounds = self.transcript.tag_prevrange('reply_status', 'end')
        pending = tr(self.app, '\n[{v0}]\n', v0=tr(self.app, 'pending'))
        if not bounds or self.transcript.get(*bounds) != pending:
            return
        interrupted = tr(self.app, '\n[{v0}]\n', v0=tr(self.app, 'interrupted'))
        self.transcript.configure(state='normal')
        try:
            self.transcript.delete(*bounds)
            self.transcript.insert(bounds[0], interrupted, ('reply_status',))
        finally:
            self.transcript.configure(state='disabled')

    def connect(self):
        if self.task is not None:
            return
        self.pending_clear = False
        self.clear_button.configure(text=tr(self.app, 'New chat'))
        try:
            endpoint = endpoint_url(self.endpoint.get())
            owner = self.conversation_endpoint or self.connected_endpoint
            if self.turns and owner and endpoint != owner:
                raise OllamaError('Start a new chat before connecting to a different server.')
            task = TutorTask('models', endpoint)
            task.start()
        except OllamaError as exc:
            self.set_status(tr(self.app, str(exc)))
            return
        except RuntimeError:
            self.set_status(tr(self.app, 'Could not start the request.'))
            return
        if not self.connection_settings.winfo_manager():
            self.toggle_connection_settings()
        self.task = task
        self.request_endpoint = endpoint
        self.set_status(tr(self.app, 'Connecting to Ollama and loading models…'))
        self.controls()

    def send(self):
        if (self.closed or self.app.current_page != 'AI Tutor' or self.app.data_restoring
                or self.task is not None or self.unsaved_reply or self.chat_card_editing or self.oral_active):
            return
        self.pending_clear = False
        self.clear_button.configure(text=tr(self.app, 'New chat'))
        try:
            if endpoint_url(self.endpoint.get()) != self.connected_endpoint:
                raise OllamaError('Connect to the displayed server before sending.')
            if self.model.get() not in self.models:
                raise OllamaError('Connect and choose an available model.')
            if self.conversation_id is not None and (self.connected_endpoint,self.model.get()) != (self.conversation_endpoint,self.conversation_model):
                raise OllamaError('Start a New chat before changing this conversation’s server or model.')
            question = validated_prompt(self.prompt.get('1.0', 'end-1c'))
            if len(self.turns) >= 12:
                raise OllamaError('This session has 12 turns. Start a new chat to continue.')
            reference = None
            choice = NO_SUBJECT_CONTEXT if self.prepared_question else self.subject_context.get()
            if choice != NO_SUBJECT_CONTEXT:
                subject_id = self.context_subject_ids.get(choice)
                if choice == UNAVAILABLE_SUBJECT or subject_id is None:
                    raise ValueError('The selected subject is no longer available. Choose another subject or No subject context.')
                materials = self.app.store.tutor_subject_materials(subject_id)
                reference = subject_reference(*materials, question)
            messages = chat_messages(self.turns, question, self.language.get(), subject_context=reference)
            task = TutorTask('chat', self.connected_endpoint, model=self.model.get(), messages=messages)
        except ValueError as exc:
            self.set_status(tr(self.app, str(exc)))
            return
        except sqlite3.Error:
            self.set_status(tr(self.app, 'Could not read the selected subject. Your question is kept. Try Send again.'))
            return
        try:
            saved = self.app.store.begin_tutor_turn(self.conversation_id,self.connected_endpoint,self.model.get(),question,self.language.get(),expected_revision=self.conversation_revision)
        except (ValueError,sqlite3.Error) as exc:
            self.set_status(tr(self.app,tr(self.app, str(exc)) if isinstance(exc, ValueError) else tr(self.app, 'Could not save the question. Your draft is kept; retry Send.')));return
        self.conversation_id=saved['id'];self.conversation_revision=saved['revision']
        self.conversation_endpoint=saved['endpoint'];self.conversation_model=saved['model']
        self.owner.configure(text=tr(self.app, '{v0} · {v1} · {v2}', v0=saved['title'], v1=self.conversation_endpoint, v2=self.conversation_model))
        self.turns.append({'id':saved['turn_id'],'prompt':question,'answer':'','status':'pending'})
        if self.prepared_question:
            self.set_subject_context(NO_SUBJECT_CONTEXT)
            self.prepared_question = False
        self.prompt.delete('1.0', 'end')
        self.show_turn(question, self.model.get())
        self.task = task
        self.set_mochi('generating')
        self.set_status(tr(self.app, 'Generating… You can Stop or use another screen.'))
        self.controls()
        try:task.start()
        except RuntimeError:
            self.task=None;self.turns[-1]['status']='failed';self.unsaved_reply=True
            self.set_mochi('waiting')
            self.show_reply_status(tr(self.app, 'Could not start the request.'))
            self.set_status(tr(self.app, 'Could not start the request.'));self.persist_reply();self.controls()

    def submit_exam(self):
        exam = self.oral_exam
        if not self.exam_is_visible() or self.task is not None or not exam.active or exam.feedback_ready:
            return
        exam.cancel_end()
        endpoint, model = self.exam_destination()
        if endpoint is None:
            exam.notice.configure(text=tr(self.app, 'Connect to Ollama and choose a model to get feedback.'))
            return
        try:
            messages = exam_messages(exam.questions[exam.index], exam.answer.get('1.0', 'end-1c'), self.language.get())
            task = TutorTask('oral', endpoint, model=model, messages=messages,
                             chat_options={'response_format': FEEDBACK_FORMAT, 'options': {'temperature': 0},
                                           'think': False})
            task.start()
        except ValueError as exc:
            exam.notice.configure(text=tr(self.app, str(exc)))
            return
        except RuntimeError:
            exam.notice.configure(text=tr(self.app, 'Could not start the request.'))
            return
        self.exam_chunks.clear()
        self.task = task
        self.set_mochi('generating')
        exam.notice.configure(text=tr(self.app, 'Mochi is reviewing your answer…'))
        self.controls()

    def finish_exam_request(self, kind, value, stopped):
        exam = self.oral_exam
        successful = False
        if stopped:
            notice = 'Feedback stopped. Your answer is kept.'
        elif kind == 'done':
            try:
                exam.show_feedback(parse_feedback(''.join(self.exam_chunks)))
            except ValueError as exc:
                notice = str(exc)
            else:
                successful = True
        else:
            notice = 'Could not get feedback. Your answer is kept. Check Ollama and try again.'
            if value and not any(part in value for part in ('Partial text is kept', 'shorten the notes')):
                notice = tr(self.app, '{v0} Your answer is kept.', v0=tr(self.app, value))
        self.exam_chunks.clear()
        self.set_mochi('success' if successful else 'waiting')
        if not successful:
            exam.notice.configure(text=tr(self.app, notice))
        elif self.exam_is_visible():
            self.app.scroll.reveal_if_outside(exam.feedback_card)

    def stop(self):
        if self.task is not None:
            self.task.cancel()
            if self.task.kind == 'oral':
                self.oral_exam.notice.configure(text=tr(self.app, 'Stopping feedback…'))
                self.oral_exam.stop_button.configure(state='disabled')
            else:
                key = 'Stopping connection…' if self.task.kind == 'models' else 'Stopping… Partial text will remain visible.'
                self.set_status(tr(self.app, key))
                self.stop_button.configure(state='disabled')
                self.connect_stop.configure(state='disabled')

    def new_chat(self):
        if self.task is not None or self.unsaved_reply or self.chat_card_editing:
            return
        if (self.turns or self.prompt.get('1.0','end-1c').strip()) and not self.pending_clear:
            self.pending_clear = True
            self.clear_button.configure(text=tr(self.app, 'Confirm clear'))
            self.set_status(tr(self.app, 'Click Confirm clear again to start a new chat and clear the prompt draft. Saved history is kept. Send or Connect cancels this confirmation.'))
            return
        self.pending_clear = False
        self.turns.clear()
        self.prepared_question = False
        self.set_subject_context(NO_SUBJECT_CONTEXT)
        self.set_mochi('waiting')
        self.conversation_id=None;self.conversation_revision=0;self.conversation_endpoint=None;self.conversation_model=None
        self.prompt.delete('1.0','end');self.owner.configure(text=tr(self.app, 'New chat — saved locally when you Send.'))
        self.cancel_delete()
        self.transcript.configure(state='normal')
        self.transcript.delete('1.0', 'end')
        self.transcript.configure(state='disabled')
        self.clear_button.configure(text=tr(self.app, 'New chat'))
        self.set_status(tr(self.app, 'New chat. Saved history is kept. Connect if you changed the server.'))
        self.controls()

    def poll(self):
        if self.closed:
            return
        try:
            task = self.task
            if task is not None:
                reply_changed = False
                for _ in range(200):
                    try:
                        kind, value = task.events.get_nowait()
                    except queue.Empty:
                        break
                    if kind == 'text':
                        if task.kind == 'oral':
                            self.exam_chunks.append(value)
                        else:
                            self.turns[-1]['answer'] += value
                            self.append((value, 'assistant_message'))
                            reply_changed = True
                    else:
                        stopped = kind == 'stopped' or (kind == 'done' and task.control.cancelled.is_set())
                        if task.kind == 'oral':
                            user_stopped = task.control.cancelled.is_set() and not task.control.timed_out
                            self.finish_exam_request(kind, value, kind == 'stopped' or user_stopped)
                        elif task.kind == 'models':
                            if kind == 'done' and not stopped:
                                same_server = self.connected_endpoint == self.request_endpoint
                                self.connected_endpoint = self.request_endpoint
                                self.models = value
                                self.model_menu.configure(values=value,empty_text="No models installed" if not value else None)
                                missing_preference = bool(self.preferred_model and self.preferred_model not in value)
                                # A manual override belongs to its server; refresh may keep it.
                                if same_server and self.model.get() in value:
                                    selected = self.model.get()
                                elif self.preferred_model in value:
                                    selected = self.preferred_model
                                else:
                                    selected = '' if missing_preference else next(iter(value), 'No models installed')
                                self.model.set(selected)
                                notice = ('Preferred model is unavailable. Choose a listed model before sending.' if missing_preference and not selected else 'Ready. Choose a model and ask a study question.')
                                self.set_status(tr(self.app,notice if value else tr(self.app, 'Connected, but no models are available. Install a model in Ollama, then refresh.')))
                                self.app.ai_status.configure(text=tr(self.app, '○  AI ready') if value else tr(self.app, '○  AI has no models'))
                            else:
                                self.models = []
                                self.set_status(tr(self.app,tr(self.app, 'Connection stopped.') if stopped else value))
                                self.app.ai_status.configure(text=tr(self.app, '○  AI not connected'))
                        else:
                            state = 'stopped' if stopped else ('completed' if kind == 'done' else 'failed')
                            self.turns[-1]['status'] = state
                            notice = 'Reply complete.' if state == 'completed' else ('Stopped. Partial text is kept.' if stopped else value)
                            self.show_reply_status(tr(self.app, notice), answer=self.turns[-1]['answer'])
                            self.set_status(tr(self.app, notice))
                            self.unsaved_reply=True
                            saved = self.persist_reply()
                            self.set_mochi('success' if saved and state == 'completed' else 'waiting')
                        self.task = None
                        self.controls()
                        if task.kind=="chat":self.refresh_history()
                        break
                if reply_changed and self.task is task:
                    self.transcript.style_reply(self.turns[-1]['answer'])
        finally:
            if not self.closed:
                self.poll_job = self.after(50, self.poll)

    def refresh_history(self, offset=None):
        if self.task is not None or self.unsaved_reply:
            return False
        candidate=self.history_offset if offset is None else offset
        try:
            rows=self.app.store.tutor_conversations(candidate)
            if not rows and candidate:
                candidate=0;rows=self.app.store.tutor_conversations(candidate)
        except sqlite3.Error:
            self.set_status(tr(self.app, 'Could not read history. Retry Refresh; your current chat is kept.'))
            return False
        self.history_offset=candidate
        self.history_has_next=len(rows)>20
        self.history_rows={f'{r["id"]} · {r["title"][:40]}':r for r in rows[:20]}
        self.update_history_choices()
        self.cancel_delete();self.controls()
        return True

    def refresh_history_from_button(self):
        if self.refresh_history():
            self.set_status(tr(self.app, 'History refreshed.'))

    def update_history_choices(self):
        values=list(self.history_rows) or ['No saved conversations']
        previous=self.history_choice.get()
        self.history_menu.configure(values=list(self.history_rows))
        self.history_choice.set(previous if previous in values else values[0])

    def history_page(self, direction):
        if self.task is not None or self.unsaved_reply:return
        self.refresh_history(offset=max(0,self.history_offset+direction*20))

    def cancel_delete(self):
        self.pending_delete=None;self.delete_button.configure(text=tr(self.app, 'Delete'))

    def cancel_recovery(self):
        self.pending_recover = False
        self.recover_button.configure(text=tr(self.app, 'Mark interrupted'))

    def open_history(self):
        if self.task is not None or self.unsaved_reply or self.chat_card_editing:return
        selected=self.history_rows.get(self.history_choice.get())
        if selected is None:return
        if self.prompt.get('1.0','end-1c').strip() and self.conversation_id!=selected['id']:
            self.set_status(tr(self.app, 'Your question draft is kept. Clear it explicitly before opening another conversation.'));return
        try:saved=self.app.store.tutor_conversation(selected['id'])
        except (ValueError,sqlite3.Error) as exc:
            self.set_status(tr(self.app,tr(self.app, str(exc)) if isinstance(exc, ValueError) else tr(self.app, 'Could not open history. Retry Open; current chat is kept.')));return
        if saved['id'] != self.conversation_id:
            self.prepared_question = False
            self.set_subject_context(NO_SUBJECT_CONTEXT)
        self.conversation_id=saved['id'];self.conversation_revision=saved['revision']
        self.conversation_endpoint=saved['endpoint'];self.conversation_model=saved['model']
        self.turns=saved['turns'];self.cancel_delete();self.pending_clear=False
        self.clear_button.configure(text=tr(self.app, 'New chat'));self.cancel_recovery()
        self.endpoint.delete(0,'end');self.endpoint.insert(0,saved['endpoint'])
        self.connected_endpoint=None;self.models=[];self.preferred_model=saved['model'];self.model_menu.configure(values=[],empty_text=None);self.model.set(saved['model'])
        self.app.ai_status.configure(text=tr(self.app, '○  AI not connected'))
        if self.turns:self.language.set(self.turns[-1]['language'])
        self.owner.configure(text=tr(self.app, '{v0} · {v1} · {v2}', v0=saved['title'], v1=saved['endpoint'], v2=saved['model']))
        self.transcript.configure(state='normal');self.transcript.delete('1.0','end');self.transcript.configure(state='disabled')
        for turn in self.turns:
            self.show_turn(turn['prompt'], saved['model'])
            self.append((turn['answer'], 'assistant_message'))
            self.show_reply_status(tr(self.app, turn['status']), answer=turn['answer'])
        self.set_mochi('waiting')
        self.set_status(tr(self.app, 'Saved chat opened offline. Connect to its server/model to continue. An unfinished reply may belong to another window; Mark interrupted only if you intend to abandon it.'))
        self.controls()

    def delete_history(self):
        if self.task is not None or self.unsaved_reply or self.chat_card_editing:return
        choice = self.history_choice.get()
        selected=self.history_rows.get(choice)
        if selected is None:return
        identity=(selected['id'],selected['revision'])
        if self.pending_delete!=identity:
            self.pending_delete=identity;self.delete_button.configure(text=tr(self.app, 'Confirm'))
            self.set_status(tr(self.app, 'Delete saved chat "{v0}" and all its turns? Click Confirm again. This also invalidates a reply running in another window.', v0=selected['title']));return
        try:self.app.store.delete_tutor_conversation(identity[0],expected_revision=identity[1])
        except (ValueError,sqlite3.Error) as exc:
            self.cancel_delete();self.set_status(tr(self.app,tr(self.app, str(exc)) if isinstance(exc, ValueError) else tr(self.app, 'Could not delete history. Nothing was removed; retry.')));return
        # Consume the committed deletion before the fallible history refresh.
        del self.history_rows[choice]
        self.update_history_choices()
        self.cancel_delete()
        if self.conversation_id==identity[0]:
            # Current chat is already saved; detach it without losing a prompt draft.
            self.turns=[];self.conversation_id=None;self.conversation_revision=0;self.conversation_endpoint=None;self.conversation_model=None
            self.set_subject_context(NO_SUBJECT_CONTEXT)
            self.transcript.configure(state='normal');self.transcript.delete('1.0','end');self.transcript.configure(state='disabled')
            self.owner.configure(text=tr(self.app, 'New chat — saved locally when you Send.'))
            self.set_mochi('waiting')
        self.controls()
        if self.refresh_history():
            self.set_status(tr(self.app, 'Conversation deleted. Other chats and any prompt draft are kept.'))
        else:
            self.set_status(tr(self.app, 'Conversation deleted. Retry Refresh to update the history list.'))

    def persist_reply(self):
        if not self.unsaved_reply:return True
        turn=self.turns[-1]
        try:revision=self.app.store.finish_tutor_turn(self.conversation_id,turn['id'],turn['answer'],turn['status'],expected_revision=self.conversation_revision)
        except (ValueError,sqlite3.Error) as exc:
            reason=str(exc) if isinstance(exc,ValueError) else 'Could not save the reply.'
            self.set_status(tr(self.app,tr(self.app,reason) + tr(self.app,' Unsaved text is kept. Retry save reply, or copy it before Discard unsaved.')));return False
        self.conversation_revision=revision;self.unsaved_reply=False;self.pending_discard=False
        if turn['status'] == 'interrupted':
            self.show_saved_interruption()
            # Saving moves the chat in SQLite's sort order. Keep the current
            # history page and selection until the user next refreshes it.
            for row in self.history_rows.values():
                if row['id'] == self.conversation_id:
                    row['revision'] = revision
                    break
        self.discard_button.configure(text=tr(self.app, 'Discard unsaved'));return True

    def retry_save(self):
        if self.task is not None:return
        if self.unsaved_reply and self.persist_reply():
            if self.turns[-1]['status'] == 'completed':
                self.set_mochi('success')
            self.set_status(tr(self.app, 'Reply saved locally.'))
            if self.turns[-1]['status'] != 'interrupted':
                self.refresh_history()
        self.controls()

    def discard_unsaved(self):
        if self.task is not None or not self.unsaved_reply:return
        if not self.pending_discard:
            self.pending_discard=True;self.discard_button.configure(text=tr(self.app, 'Confirm discard'))
            self.set_status(tr(self.app, 'Copy the unsaved reply first. Click Confirm discard to clear it; saved history (possibly unfinished) is kept.'));return
        self.unsaved_reply=False;self.pending_discard=False
        draft=self.prompt.get('1.0','end-1c')
        self.turns=[];self.prompt.delete('1.0','end');self.new_chat()
        self.prompt.insert('1.0',draft);self.discard_button.configure(text=tr(self.app, 'Discard unsaved'))
        self.set_status(tr(self.app, 'Unsaved reply discarded. Your question draft and saved history are kept.'))

    def recover_pending(self):
        if (self.task is not None or self.unsaved_reply or self.chat_card_editing
                or not self.turns or self.turns[-1]['status'] != 'pending'):
            return
        self.cancel_delete()
        if not self.pending_recover:
            self.pending_recover=True;self.recover_button.configure(text=tr(self.app, 'Confirm interruption'))
            self.set_status(tr(self.app, 'This reply might be running in another window. Confirm interruption to abandon its saved pending turn; a late response cannot overwrite it.'));return
        self.turns[-1]['status']='interrupted';self.unsaved_reply=True
        if self.persist_reply():
            self.set_status(tr(self.app, 'Marked interrupted. Connect to continue; incomplete turns are excluded from context.'))
        self.cancel_recovery()
        self.controls()

    def prepare_close(self):
        if self.task is not None and self.task.kind=='chat':
            self.turns[-1]['status']='interrupted';self.unsaved_reply=True
        if not self.persist_reply():
            if self.task is not None:self.task.cancel()
            self.controls();return False
        return True

    def shutdown(self):
        self.closed = True
        if self.task is not None:
            self.task.cancel()
        if getattr(self, 'poll_job', None):
            self.after_cancel(self.poll_job)
            self.poll_job = None

    def destroy(self):
        self.shutdown()
        self.endpoint_text.trace_remove('write', self.endpoint_trace)
        self.model.trace_remove('write', self.model_trace)
        super().destroy()
