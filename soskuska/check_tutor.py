"""Native AI Tutor checks using a loopback fixture, never a real model/service."""
import sys
import sqlite3
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from storage import SCHEMA_VERSION
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from ollama_fixture import FakeOllama


def check(path):
    fixture = FakeOllama(slow_timeout=None)
    code = "    print('svět / мир 😀')\n"
    first_chunk = 'Example with Unicode 😀\n```python\n' + code + '``'
    code_reply = first_chunk + '`\nThe code is above.'
    stopped_code = '    print("unfinished")'
    stopped_reply = '```python\n' + stopped_code
    app = Dashboard(path)
    page = app.tutor_page
    errors = []
    heartbeat = []

    def guarded(callback):
        def run():
            try:
                callback()
            except Exception as exc:
                errors.append(str(exc))
                traceback.print_exc()
                app.destroy()
        return run

    def wait_for(predicate, callback, deadline=None):
        deadline = deadline or time.monotonic()+5
        def poll():
            assert time.monotonic() < deadline, f'Timed out waiting for {callback.__name__}'
            if predicate():
                callback()
            else:
                app.after(50, guarded(poll))
        app.after(50, guarded(poll))

    def endpoint(value):
        page.endpoint.delete(0, 'end')
        page.endpoint.insert(0, value)

    def initial():
        assert fixture.requests == []
        app.geometry('1024x700')
        app.navigate('AI Tutor')
        app.update()
        assert page.winfo_ismapped()
        assert not page.connection_settings.winfo_manager()
        page.connection_toggle.invoke()
        app.update_idletasks()
        assert page.endpoint.winfo_ismapped() and fixture.requests == []
        right = app.winfo_rootx()+app.winfo_width()
        assert page.connect_button.winfo_rootx()+page.connect_button.winfo_width() <= right
        assert page.language_menu.winfo_rootx()+page.language_menu.winfo_width() <= right
        assert page.clear_button.winfo_rootx()+page.clear_button.winfo_width() <= right
        assert page.mochi_state == 'waiting'
        page.quick_buttons[0].invoke()
        quick_draft = page.prompt.get('1.0', 'end-1c')
        assert quick_draft == 'Explain this topic in simple steps: '
        page.quick_buttons[1].invoke()
        assert page.prompt.get('1.0', 'end-1c') == quick_draft
        page.review_button.invoke()
        assert app.current_page == 'AI Tutor' and 'No completed tests' in page.review_notice.cget('text')
        with patch.object(app.store, 'latest_practice_with_mistakes', side_effect=sqlite3.OperationalError('busy')):
            page.review_button.invoke()
        assert 'Could not load practice mistakes' in page.review_notice.cget('text')
        page.suggest_button.invoke()
        assert page.suggestion_label.cget('text').startswith('No recent weak topic')
        assert not page.practice_topic_button.winfo_manager()
        subject = app.store.create_subject('Physics')
        topic = app.store.create_topic(subject, 'Motion')
        app.store.create_question(subject, 'Which unit measures speed?', ['m/s', 's', 'kg', 'K'], 0,
                                  topic_id=topic)
        attempt = app.store.start_practice(subject, 1, topic=topic)
        app.store.save_practice_answer(attempt, 0, 1)
        app.store.complete_practice(attempt)
        with patch.object(app.store, 'weakest_practice_topic', side_effect=sqlite3.OperationalError('busy')):
            page.suggest_button.invoke()
            assert page.suggestion_label.cget('text').startswith('Could not load a practice suggestion')
        page.suggest_button.invoke()
        assert 'Physics · Motion' in page.suggestion_label.cget('text')
        assert '0 of 1 correct' in page.suggestion_label.cget('text')
        page.practice_topic_button.invoke()
        assert app.current_page == 'Practice Tests'
        assert app.practice_page.subject.get() == 'Physics'
        assert app.practice_page.topic_ids[app.practice_page.topic.get()] == topic
        assert app.store.active_practice() is None
        app.navigate('AI Tutor')
        active = app.store.start_practice(subject, 1, topic=topic)
        page.review_button.invoke()
        app.update_idletasks()
        assert app.current_page == 'Practice Tests' and app.practice_page.active_id == active
        assert app.practice_page.run.winfo_ismapped() and not app.practice_page.results.winfo_ismapped()
        app.navigate('AI Tutor')
        page.suggest_button.invoke()
        page.practice_topic_button.invoke()
        assert app.current_page == 'Practice Tests' and app.practice_page.active_id == active
        assert app.store.active_practice()['id'] == active
        app.store.discard_practice(active)
        app.navigate('AI Tutor')
        app.store.create_question(subject, 'Which answer is correct?', ['A', 'B', 'C', 'D'], 0)
        app.store.create_question(subject, 'Which one will be skipped?', ['A', 'B', 'C', 'D'], 0)
        mixed = app.store.start_practice(subject, 3)
        app.store.save_practice_answer(mixed, 0, 0)
        app.store.save_practice_answer(mixed, 1, 1)
        items = app.store.practice_items(mixed)
        app.store.complete_practice(mixed)
        page.review_button.invoke()
        practice = app.practice_page
        assert app.current_page == 'Practice Tests' and practice.result_id == mixed
        prompts = [widget.cget('text') for card in practice.results.winfo_children()
                   for widget in card.winfo_children() if isinstance(widget, ctk.CTkLabel)]
        assert f'1. {items[0]["prompt"]}' not in prompts
        assert f'2. {items[1]["prompt"]}' in prompts and f'3. {items[2]["prompt"]}' in prompts
        app.navigate('AI Tutor')
        assert page.prompt.get('1.0', 'end-1c') == quick_draft
        assert fixture.requests == [] and app.store.tutor_conversations() == []
        page.prompt.delete('1.0', 'end')
        page.prompt.insert('1.0', 'What is a limit?')
        endpoint('http://user:secret@localhost')
        page.connect_button.invoke()
        assert 'credentials' in page.status.cget('text') and page.task is None
        assert page.prompt.get('1.0','end-1c') == 'What is a limit?'
        endpoint(fixture.url)
        with patch('tutor_page.TutorTask.start', side_effect=RuntimeError('thread unavailable')):
            page.connect_button.invoke()
        assert page.task is None and page.connect_button.cget('state') == 'normal'
        assert page.status.cget('text') == 'Could not start the request.'
        assert fixture.requests == []
        page.connect_button.invoke()
        assert page.connect_stop.winfo_manager() and page.connection_toggle.cget('state') == 'disabled'
        wait_for(lambda: page.task is None, connected)

    def connected():
        assert page.models == ['study-model:latest']
        assert 'Ready' in page.status.cget('text')
        page.language.set('Russian')
        requests_before = len(fixture.requests)
        page.connection_toggle.invoke()
        assert not page.connection_settings.winfo_manager()
        assert fixture.url in page.connection_destination.cget('text')
        assert 'study-model:latest' in page.connection_destination.cget('text')
        assert len(fixture.requests) == requests_before
        fixture.mode = 'gated_content'
        fixture.content = code_reply
        fixture.content_split = len(first_chunk)
        page.send_button.invoke()
        assert page.mochi_state == 'generating'
        assert all(button.cget('state') == 'disabled' for button in page.quick_buttons)
        page.prompt.insert('1.0', 'blocked while generating')
        assert page.prompt.get('1.0', 'end-1c') == ''
        assert page.send_button.cget('state') == 'disabled'
        wait_for(lambda: page.turns[-1]['answer'] == first_chunk, code_arrived)

    def code_arrived():
        assert page.task is not None
        assert page.transcript.get(*page.transcript.tag_ranges('code_text')) == code + '``'
        assert page.transcript.get(*page.transcript.tag_ranges('code_fence')) == '```python\n'
        fixture.gate.set()
        wait_for(lambda: page.task is None, complete)

    def complete():
        assert page.turns[-1]['status'] == 'completed'
        assert page.turns[-1]['answer'] == code_reply
        assert page.transcript.get(*page.transcript.tag_ranges('code_text')) == code
        fence = page.transcript.tag_ranges('code_fence')
        assert [page.transcript.get(*fence[i:i + 2]) for i in (0, 2)] == ['```python\n', '```\n']
        assert page.transcript.tag_cget('code_text', 'wrap') == 'char'
        fixture.gate.clear()
        assert page.mochi_state == 'success'
        assert 'svět / мир' in page.transcript.get('1.0','end-1c')
        ranges = page.transcript.tag_ranges('assistant_message')
        assert 'svět / мир' in page.transcript.get(ranges[0], ranges[1])
        assert 'Reply in Russian' in fixture.requests[-1][2]['messages'][0]['content']
        chat_cards = page.chat_cards
        requests_before = len(fixture.requests)
        chat_cards.draft_button.invoke()
        draft = chat_cards.draft
        assert draft.front.get('1.0', 'end-1c') == 'What is a limit?'
        assert draft.back.get('1.0', 'end-1c') == page.turns[-1]['answer']
        assert draft.save_button.cget('state') == 'disabled'
        assert 'Create a deck' in draft.status.cget('text')
        assert page.send_button.cget('state') == 'disabled'
        page.new_chat()
        assert not page.pending_clear and chat_cards.draft is draft
        draft.front.insert('end', ' (edited)')
        app.navigate('Flashcards')
        subject = app.store.create_subject('Mathematics')
        deck = app.store.create_deck(subject, 'Limits')
        draft.refresh()  # A hidden draft cannot read or change its selection.
        assert not draft.decks
        app.navigate('AI Tutor')
        draft.refresh()
        draft.deck_menu.selected('Limits')
        original_answer = draft.back.get('1.0', 'end-1c')
        draft.back.insert('end', 'x' * 4000)
        draft.save_button.invoke()
        assert '4,000 characters' in draft.status.cget('text') and not app.store.flashcards(deck)
        assert draft.back.get('1.0', 'end-1c') == original_answer + 'x' * 4000
        draft.back.delete('1.0', 'end')
        draft.back.insert('1.0', original_answer)
        with patch.object(app.store, 'create_flashcard', side_effect=sqlite3.OperationalError('busy')):
            draft.save_button.invoke()
        assert chat_cards.draft is draft and not app.store.flashcards(deck)
        draft.save_button.invoke()
        draft.save()
        saved, = app.store.flashcards(deck)
        assert saved['front'] == 'What is a limit? (edited)'
        assert saved['back'] == page.turns[-1]['answer']
        assert 'Limits' in chat_cards.notice.cget('text')
        chat_cards.deck_button.invoke()
        assert app.current_page == 'Flashcards' and app.flashcard_page.deck_id == deck
        app.navigate('AI Tutor')
        assert page.turns[-1]['status'] == 'completed' and chat_cards.deck_button.winfo_manager()
        assert len(fixture.requests) == requests_before
        page.new_chat()
        assert page.pending_clear
        app.navigate('Dashboard')
        app.query.set('dashboard search')
        app.navigate('AI Tutor')
        assert not page.pending_clear and len(page.turns) == 1
        app.focus_search()
        app.clear_search()
        assert app.query.get() == 'dashboard search'
        page.prompt.insert('1.0', 'Keep explaining')
        fixture.mode = 'gated_content'
        fixture.content = stopped_reply + '\n```'
        fixture.content_split = len(stopped_reply)
        page.send_button.invoke()
        wait_for(lambda: page.turns[-1]['answer'] == stopped_reply, partial)

    def partial():
        task=page.task
        assert page.transcript.get(*page.transcript.tag_ranges('code_text')[-2:]) == stopped_code
        transcript=page.transcript.get('1.0','end-1c')
        app.navigate('Settings')
        for mode in ('Light','Dark'):
            app.settings_page.appearance_mode.set(mode);app.settings_page.save_button.invoke()
            assert ctk.get_appearance_mode()==mode and page.task is task
            assert page.transcript.get('1.0','end-1c')==transcript
        assert page.turns[-1]['answer'] == stopped_reply
        app.navigate('Dashboard')
        before = app.scroll._parent_canvas.yview()[0]
        app.after(100, lambda: heartbeat.append(True))
        def responsive():
            assert page.task is not None
            assert app.scroll._parent_canvas.yview()[0] == before
            app.navigate('AI Tutor')
            page.stop_button.invoke()
            wait_for(lambda: page.task is None, stopped)
        wait_for(lambda: heartbeat, responsive)

    def stopped():
        assert page.turns[-1]['status'] == 'stopped'
        assert page.mochi_state == 'waiting'
        assert page.turns[-1]['answer'] == stopped_reply
        last_code = page.transcript.tag_ranges('code_text')[-2:]
        assert page.transcript.get(*last_code) == stopped_code
        fixture.mode = 'eof'
        fixture.gate.set()
        page.prompt.insert('1.0', 'Broken response')
        page.send_button.invoke()
        wait_for(lambda: page.task is None, failed)

    def failed():
        assert page.turns[-1]['status'] == 'failed'
        assert page.mochi_state == 'waiting'
        assert page.turns[-1]['answer'] == 'Hello '
        assert 'ended before' in page.status.cget('text')
        # Failed and cancelled partial responses never enter later model context.
        fixture.mode = 'ok'
        page.prompt.insert('1.0', 'Try again')
        page.send_button.invoke()
        wait_for(lambda: page.task is None, retried)

    def retried():
        assert page.turns[-1]['status'] == 'completed'
        sent = fixture.requests[-1][2]['messages']
        assert [m['content'] for m in sent if m['role']=='user'] == ['What is a limit?', 'Try again']
        endpoint('http://127.0.0.1:1')
        before = len(fixture.requests)
        page.connect_button.invoke()
        assert page.task is None and 'new chat' in page.status.cget('text')
        assert len(fixture.requests) == before
        # First click asks; invalid Send cancels the destructive confirmation.
        page.new_chat()
        assert page.pending_clear
        page.send()
        assert not page.pending_clear
        page.new_chat()
        page.new_chat()
        assert page.turns == []
        endpoint(fixture.url)
        fixture.model_names = []
        page.connect()
        wait_for(lambda: page.task is None, no_models)

    def no_models():
        assert page.models == [] and page.send_button.cget('state') == 'disabled'
        assert 'no models' in page.status.cget('text')
        fixture.model_names = [chr(0xd800)]
        page.connect()
        wait_for(lambda: page.task is None, malformed_models)

    def malformed_models():
        assert 'invalid' in page.status.cget('text')
        assert page.connect_button.cget('state') == 'normal'
        fixture.model_names = ['study-model:latest']
        fixture.models_payload = {'error': chr(0xd800)}
        fixture.status = 500
        page.connect()
        wait_for(lambda: page.task is None, unavailable)

    def unavailable():
        assert 'HTTP 500' in page.status.cget('text')
        assert page.send_button.cget('state') == 'disabled'
        fixture.status = 200
        fixture.models_payload = None
        fixture.mode = 'ok'
        page.connect()
        wait_for(lambda: page.task is None, malformed_answer)

    def malformed_answer():
        fixture.mode = 'surrogate'
        page.prompt.insert('1.0', 'Bad Unicode response')
        page.send()
        wait_for(lambda: page.task is None, unicode_recovered)

    def unicode_recovered():
        assert page.turns[-1]['status'] == 'failed'
        assert page.turns[-1]['answer'] == ''
        assert page.send_button.cget('state') == 'normal'
        subject_context()

    def subject_context():
        subject = app.store.create_subject('Optics', 'Context for light')
        topic = app.store.create_topic(subject, 'Reflection')
        app.store.create_question(subject, 'How does a mirror work?', ['A', 'B', 'C', 'D'], 1,
                                  topic_id=topic, explanation='Angle of incidence')
        deck = app.store.create_deck(subject, 'Optics notes')
        app.store.create_flashcard(deck, 'Mirror', 'Reflects light')
        other = app.store.create_subject('Another subject', 'Hidden material')
        app.store.create_question(other, 'Not for this chat?', ['A', 'B', 'C', 'D'], 0)
        before = len(fixture.requests)
        app.navigate('Dashboard')
        app.navigate('AI Tutor')
        assert page.subject_context.get() == 'No subject context'
        page.subject_context_menu.selected('Subject: Optics')
        assert page.subject_context_notice.winfo_manager() and len(fixture.requests) == before
        app.store.update_subject(subject, 'Optics renamed', 'Context for light')
        app.navigate('Dashboard')
        app.navigate('AI Tutor')
        assert page.subject_context.get() == 'Subject: Optics renamed'
        fixture.mode = 'ok'
        page.prompt.insert('1.0', 'Explain a mirror')
        with patch.object(app.store, 'tutor_subject_materials', side_effect=sqlite3.OperationalError('busy')):
            page.send()
        assert page.task is None and len(fixture.requests) == before
        assert page.prompt.get('1.0', 'end-1c') == 'Explain a mirror'
        assert 'Could not read the selected subject' in page.status.cget('text')
        page.send()
        wait_for(lambda: page.task is None, subject_reply)

    def subject_reply():
        messages = fixture.requests[-1][2]['messages']
        assert 'Angle of incidence' in messages[-1]['content'] and 'Reflects light' in messages[-1]['content']
        assert 'Not for this chat?' not in messages[-1]['content'] and 'Hidden material' not in messages[-1]['content']
        assert page.turns[-1]['status'] == 'completed'
        stored = app.store.tutor_conversation(page.conversation_id)['turns'][-1]
        assert stored['prompt'] == 'Explain a mirror'
        selected_id = page.context_subject_ids[page.subject_context.get()]
        app.store.delete_subject(selected_id)
        page.prompt.insert('1.0', 'Is the subject still here?')
        before = len(fixture.requests)
        page.send()
        assert page.task is None and len(fixture.requests) == before
        assert page.prompt.get('1.0', 'end-1c') == 'Is the subject still here?'
        assert 'no longer available' in page.status.cget('text')
        page.new_chat()
        page.new_chat()
        assert page.subject_context.get() == 'No subject context'
        close_during_stream()

    def close_during_stream():
        fixture.mode = 'slow'
        fixture.gate.clear()
        page.prompt.insert('1.0', 'Close during this answer')
        page.send()
        wait_for(lambda: page.turns[-1]['answer'] == 'Hello ', closing)

    def closing():
        assert app.store.seconds() == 0
        assert app.store.db.execute('PRAGMA user_version').fetchone()[0] == SCHEMA_VERSION
        task = page.task
        app.close()
        task.thread.join(2)
        assert not task.thread.is_alive()

    def callback_error(kind, value, tb):
        errors.append(str(value))
        traceback.print_exception(kind,value,tb)
        app.destroy()

    def timeout():
        errors.append('AI Tutor native check timed out')
        app.destroy()

    app.report_callback_exception = callback_error
    app.after(900, guarded(initial))
    app.after(20000, timeout)
    try:
        app.mainloop()
    finally:
        app.store.close()
        fixture.close()
    assert not errors, errors


if __name__ == '__main__':
    ctk.set_appearance_mode('dark')
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory)/'tutor.sqlite3')
    print('PASS: explicit connection, model/error states, streamed UTF-8, Stop, responsive navigation, retry/context isolation, compact layout, clear confirmation and close during generation', flush=True)
