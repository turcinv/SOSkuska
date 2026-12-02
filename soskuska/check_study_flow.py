"""End-to-end GUI check of the v0.33 study loop with a loopback model only.

PDF notes → AI-drafted questions and flashcards → save → practice test with
mistakes → result → retry of the missed questions → Dashboard suggestions.
Disposable database; PDFs are built in test code; no real model or network.
"""
import json
import sys
import tempfile
import time
import traceback
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from app import Dashboard
from preferences import DEFAULTS
from storage import Store
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from ollama_fixture import FakeOllama
from pdf_fixture import make_pdf

NOTES_PAGES = ['Queues are FIFO: the oldest item leaves first.\nStacks are LIFO: the newest item leaves first.',
               'A binary search halves the search range at every step.']
QUESTIONS = {'items': [
    {'question': 'Which structure is FIFO?', 'correct_answer': 'Queue', 'wrong_answers': ['Stack', 'Tree', 'Graph'],
     'difficulty': 'Easy', 'explanation': 'The oldest item leaves first.', 'topic': 'Structures'},
    {'question': 'Which structure is LIFO?', 'correct_answer': 'Stack', 'wrong_answers': ['Queue', 'Tree', 'Graph'],
     'difficulty': 'Easy', 'explanation': 'The newest item leaves first.', 'topic': 'Structures'},
    {'question': 'What does a binary search halve at every step?', 'correct_answer': 'The search range',
     'wrong_answers': ['The array', 'The number of items', 'The search key'],
     'difficulty': 'Medium', 'explanation': 'It halves the search range.', 'topic': 'Searching'},
]}
CARDS = {'items': [{'front': 'Which structure is FIFO?', 'back': 'A queue: the oldest item leaves first.'},
                   {'front': 'Which structure is LIFO?', 'back': 'A stack: the newest item leaves first.'}]}


def main():
    folder = tempfile.TemporaryDirectory()
    path = Path(folder.name) / 'flow.sqlite3'
    notes_pdf = Path(folder.name) / 'Lecture 3.pdf'
    notes_pdf.write_bytes(make_pdf(NOTES_PAGES))
    fixture = FakeOllama()
    setup = Store(path)
    try:
        setup.save_preferences(dict(DEFAULTS, ollama_endpoint=fixture.url, ollama_model='study-model:latest'),
                               expected_revision=setup.preferences()['revision'])
        exam_day = (date.today() + timedelta(days=10)).isoformat()
        sid = setup.create_subject('Computer Science', '', exam_day)
        deck = setup.create_deck(sid, 'Structures')
    finally:
        setup.close()
    app = Dashboard(path)
    store = app.store
    bank = app.question_bank
    flash = app.flashcard_page
    page = app.practice_page
    errors = []
    state = {}

    def guarded(callback):
        def run():
            try:
                callback()
            except Exception as exc:
                errors.append(repr(exc)); traceback.print_exc(); fixture.close(); app.destroy()
        return run

    def wait_for(predicate, callback, seconds=20):
        deadline = time.monotonic() + seconds
        def poll():
            assert time.monotonic() < deadline, f'Timed out before {callback.__name__}'
            if predicate():
                callback()
            else:
                app.after(50, guarded(poll))
        app.after(50, guarded(poll))

    def suggestions():
        app.navigate('Dashboard'); app.refresh_data(); app.update_idletasks()
        return {entry['kind']: entry for entry in app.today_entries}

    def load_pdf(generator):
        with patch('ai_generation_panel.filedialog.askopenfilename', return_value=str(notes_pdf)):
            generator.pdf_button.invoke()
        assert generator.reading

    # 1. Questions: PDF → notes → Generate → review → Save selected.
    def start():
        app.geometry('1024x700')
        assert suggestions()['exam']['questions'] == 0
        app.open_question_bank(sid); app.update_idletasks()
        bank.generate_button.invoke(); app.update_idletasks()
        load_pdf(bank.generator)
        assert fixture.requests == []  # Reading the PDF sends nothing.
        wait_for(lambda: not bank.generator.reading, questions_notes)

    def questions_notes():
        gen = bank.generator
        notes = gen.notes.get('1.0', 'end-1c')
        assert notes == '\n\n'.join(NOTES_PAGES), notes
        assert fixture.requests == []
        fixture.mode = 'content'; fixture.content = json.dumps(QUESTIONS)
        gen.count.set('3'); gen.generate_button.invoke()
        assert gen.busy
        wait_for(lambda: not gen.busy, questions_drafted)

    def questions_drafted():
        gen = bank.generator
        payload = fixture.requests[-1][2]
        assert NOTES_PAGES[1] in payload['messages'][1]['content']  # The PDF text is what was sent.
        assert gen.preview and len(gen.preview['rows']) == 3, gen.preview
        # Supported drafts in the notes' language carry no warnings and start ticked.
        assert [row['warnings'] for row in gen.preview['rows']] == [[], [], []], gen.preview['rows']
        assert [var.get() for var in gen.choices] == [True, True, True]
        gen.save_button.invoke()
        saved = store.questions(sid)
        assert sorted(q['prompt'] for q in saved) == sorted(item['question'] for item in QUESTIONS['items'])
        for question in saved:
            source = next(item for item in QUESTIONS['items'] if item['question'] == question['prompt'])
            assert question['option_' + 'abcd'[question['correct_option']]] == source['correct_answer']
        assert gen.preview is None and suggestions()['exam']['questions'] == 3
        # 2. Flashcards from the same PDF, into the subject's deck.
        app.navigate('Flashcards'); flash.open_deck(deck); app.update_idletasks()
        flash.generate_button.invoke(); app.update_idletasks()
        load_pdf(flash.generator)
        wait_for(lambda: not flash.generator.reading, cards_notes)

    def cards_notes():
        gen = flash.generator
        fixture.content = json.dumps(CARDS)
        gen.count.set('3'); gen.generate_button.invoke()
        wait_for(lambda: not gen.busy, cards_drafted)

    def cards_drafted():
        gen = flash.generator
        assert gen.preview and [var.get() for var in gen.choices] == [True, True], gen.preview
        gen.save_button.invoke()
        assert len(store.flashcards(deck)) == 2
        plan = suggestions()
        assert plan['cards']['deck_id'] == deck and plan['cards']['due'] == 2, plan
        assert plan['exam']['cards'] == 2 and 'mistakes' not in plan, plan
        # 3. A practice test: one right, one wrong, one unanswered.
        app.navigate('Practice Tests'); page.show_config()
        page.subject.set('Computer Science'); page.subject_changed()
        page.count.set('3'); page.update_available()
        page.start_button.invoke(); app.update_idletasks()
        assert page.active_id is not None and len(page.items) == 3
        state['source'] = page.active_id
        first, second = page.items[0], page.items[1]
        page.radios[first['correct_option']].invoke(); page.next_button.invoke()
        page.radios[(second['correct_option'] + 1) % 4].invoke(); page.next_button.invoke()
        state['missed'] = sorted([second['prompt'], page.items[2]['prompt']])
        page.finish_button.invoke(); page.confirm_button.invoke(); app.update_idletasks()
        attempt = store.practice_attempt(state['source'])
        assert attempt['status'] == 'completed' and page.results.grid_info()
        assert store.practice_history()[0]['correct'] == 1
        # 4. The Dashboard points at the mistakes; Open shows that result.
        plan = suggestions()
        assert plan['mistakes']['attempt_id'] == state['source'] and plan['mistakes']['missed'] == 2, plan
        app.today_buttons[app.today_entries.index(plan['mistakes'])].invoke(); app.update_idletasks()
        assert app.current_page == 'Practice Tests' and page.results.grid_info()
        # 5. Retry only the missed questions and get them right.
        source_items = store.practice_items(state['source'])
        assert page.retry_button.cget('state') == 'normal'
        page.retry_button.invoke(); app.update_idletasks()
        retry = page.active_id
        assert retry not in (None, state['source'])
        assert sorted(item['prompt'] for item in page.items) == state['missed'], page.items
        for index, item in enumerate(page.items):
            page.radios[item['correct_option']].invoke()
            if index + 1 < len(page.items):
                page.next_button.invoke()
        page.finish_button.invoke(); page.confirm_button.invoke(); app.update_idletasks()
        assert store.practice_attempt(retry)['status'] == 'completed'
        assert store.practice_history()[0]['correct'] == 2
        assert store.practice_items(state['source']) == source_items  # The original result is unchanged.
        # 6. The last test had no mistakes, so that suggestion is gone; cards and exam remain.
        plan = suggestions()
        assert 'mistakes' not in plan and plan['cards']['due'] == 2 and plan['exam']['questions'] == 3, plan
        assert store.seconds() == 0  # Practice and drafting never invent focus time.
        app.close()

    app.after(300, guarded(start))
    app.mainloop()
    fixture.close()
    folder.cleanup()
    assert not errors, errors
    print('PASS: study flow from PDF notes to AI drafts, saved questions and cards, a test with mistakes, '
          'the Dashboard suggestion, a retry of the missed questions and the updated suggestions')


if __name__ == '__main__':
    main()
