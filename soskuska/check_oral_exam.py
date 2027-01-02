"""Verify oral practice through the Studio UI and a loopback Ollama fixture."""
import json
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import Dashboard

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from ollama_fixture import FakeOllama


def check(app, fixture):
    tutor = app.tutor_page
    app.geometry('1024x700')
    subject = app.store.create_subject('Data structures')
    for index in range(4):
        app.store.create_question(subject, f'Explain queue {index}.', ('FIFO', 'LIFO', 'Random', 'None'), 0,
                                  explanation=f'Use arrival order {index}.')
    other = app.store.create_subject('Other subject')
    app.store.create_question(other, 'Explain binary search.', ('A', 'B', 'C', 'D'), 0)
    app.store.create_subject('Empty subject')

    def wait_for_idle():
        deadline = time.monotonic() + 5
        while tutor.task is not None and time.monotonic() < deadline:
            app.update()
            time.sleep(0.01)
        assert tutor.task is None, 'Ollama task did not finish'

    def posts():
        return [payload for method, _, payload in fixture.requests if method == 'POST']

    app.navigate('AI Tutor')
    app.update()
    tutor.prompt.insert('1.0', 'Keep this chat draft.')
    assert tutor.oral_exam is None
    tutor.exam_toggle.invoke()
    exam = tutor.oral_exam
    assert set(exam.subjects) == {'Data structures', 'Other subject'}
    exam.subject.set('Data structures')
    exam.start_button.invoke()
    app.update()
    assert len({item['id'] for item in exam.questions}) == 3
    assert all(item['subject_id'] == subject for item in exam.questions)
    assert exam.progress.cget('text') == 'Question 1 of 3'
    assert tutor.mochi_state == 'waiting' and fixture.requests == []
    assert not exam.choices.winfo_manager()
    exam.choices_button.invoke()
    assert 'A. FIFO' in exam.choices.cget('text')
    exam.choices_button.invoke()
    assert not exam.choices.winfo_manager()

    tutor.endpoint_text.set(fixture.url)
    fixture.mode = 'slow_models'
    tutor.connect_button.invoke()
    tutor.connection_toggle.invoke()
    app.update_idletasks()
    assert tutor.connection_settings.winfo_ismapped() and tutor.connect_stop.winfo_ismapped()
    tutor.connect_stop.invoke()
    fixture.gate.set()
    wait_for_idle()
    assert not tutor.models and not tutor.connect_stop.winfo_manager()
    fixture.mode = 'ok'
    tutor.connect_button.invoke()
    wait_for_idle()
    assert fixture.url in exam.destination.cget('text')
    exam.submit_button.invoke()
    assert '2,000' in exam.notice.cget('text') and not posts()
    exam.answer.insert('1.0', 'The oldest item is removed first.')
    tutor.endpoint_text.set('http://127.0.0.1:42')
    assert fixture.url not in exam.destination.cget('text')
    exam.submit_button.invoke()
    assert not posts()
    tutor.endpoint_text.set(fixture.url)
    app.navigate('Dashboard')
    tutor.submit_exam()
    assert not posts()
    app.navigate('AI Tutor')
    tutor.exam_toggle.invoke()
    assert tutor.prompt.get('1.0', 'end-1c') == 'Keep this chat draft.'
    tutor.exam_toggle.invoke()
    assert exam.answer.get('1.0', 'end-1c') == 'The oldest item is removed first.'

    fixture.mode = 'content'
    fixture.content = 'not a feedback JSON object'
    exam.submit_button.invoke()
    wait_for_idle()
    assert not exam.feedback_ready and tutor.mochi_state == 'waiting'
    assert 'Your answer is kept' in exam.notice.cget('text')
    assert exam.answer.get('1.0', 'end-1c') == 'The oldest item is removed first.'

    fixture.mode = 'slow_start'
    fixture.gate.clear()
    exam.submit_button.invoke()
    tutor.task.control.cancel(timeout=True)
    fixture.gate.set()
    wait_for_idle()
    assert 'timed out' in exam.notice.cget('text') and not exam.feedback_ready

    fixture.mode = 'content'
    fixture.content = json.dumps(dict(assessment='correct', strength='Correct concept.',
                                      gap='', review='Review FIFO.'))
    exam.submit_button.invoke()
    assert tutor.mochi_state == 'generating'
    tutor.task.thread.join(3)
    assert not tutor.task.thread.is_alive()
    exam.stop_button.invoke()
    wait_for_idle()
    assert not exam.feedback_ready and tutor.mochi_state == 'waiting'
    assert 'stopped' in exam.notice.cget('text')

    exam.submit_button.invoke()
    app.navigate('Dashboard')
    wait_for_idle()
    assert exam.feedback_ready and tutor.mochi_state == 'success'
    app.navigate('AI Tutor')
    assert exam.feedback_sections[0].cget('text') == 'Correct concept.'
    assert exam.feedback_sections[1].cget('text') == 'No missing points identified.'
    assert exam.assessment.cget('text') == 'Mochi’s assessment: Correct'
    assert exam.reference.cget('text') == 'FIFO\n' + exam.questions[0]['explanation']
    first = posts()[-1]
    assert first['model'] == 'study-model:latest'
    assert first['think'] is False
    assert set(first['format']['required']) == {'assessment', 'strength', 'gap', 'review'}
    sent = json.loads(first['messages'][-1]['content'])
    assert sent['question'] == exam.questions[0]['prompt']
    assert sent['reference_answer'] == 'FIFO'
    assert 'Keep this chat draft.' not in json.dumps(first)

    requests_before_card = len(fixture.requests)
    exam.card_button.invoke()
    draft = exam.card_draft
    assert 'Create a deck' in draft.status.cget('text')
    assert draft.save_button.cget('state') == 'disabled'
    assert draft.front.get('1.0', 'end-1c') == sent['question']
    assert draft.back.get('1.0', 'end-1c').endswith('Review FIFO.')
    assert len(fixture.requests) == requests_before_card
    draft.front.insert('end', ' (edited)')
    exam.next_question()
    assert exam.index == 0
    app.navigate('Flashcards')
    deck = app.store.create_deck(subject, 'Queue review')
    draft.refresh()
    assert not draft.decks
    app.navigate('AI Tutor')
    assert exam.card_draft is draft
    draft.refresh()
    draft.deck_menu.selected('Queue review')
    app.store.update_deck(deck, 'Queue and stack review')
    draft.save_button.invoke()
    assert not app.store.flashcards(deck) and 'chosen deck changed' in draft.status.cget('text')
    draft.refresh()
    assert draft.save_button.cget('state') == 'disabled'
    draft.deck_menu.selected('Queue and stack review')
    assert app.store.delete_deck(deck)
    deck = app.store.create_deck(subject, 'Queue and stack review')
    draft.save_button.invoke()
    assert not app.store.flashcards(deck) and 'chosen deck changed' in draft.status.cget('text')
    draft.refresh()
    assert draft.save_button.cget('state') == 'disabled'
    draft.deck_menu.selected('Queue and stack review')
    with patch.object(app.store, 'create_flashcard', side_effect=sqlite3.OperationalError('busy')):
        draft.save_button.invoke()
    assert 'draft is kept' in draft.status.cget('text') and not app.store.flashcards(deck)
    for index in range(100):
        app.store.create_flashcard(deck, f'Existing question {index}', 'Existing answer')
    back = draft.back.get('1.0', 'end-1c')
    draft.save_button.invoke()
    draft.save()  # A second invocation of the closed draft cannot write.
    stored = app.store.flashcards(deck)
    assert len(stored) == 101
    saved = stored[-1]
    assert saved['front'] == sent['question'] + ' (edited)' and saved['back'] == back
    assert exam.card_draft is None and 'Queue and stack review' in exam.card_notice.cget('text')
    assert not exam.card_button.winfo_manager() and exam.open_deck_button.winfo_manager()
    exam.open_card_draft()
    assert exam.card_draft is None

    # A direct deck link must not replace an unfinished Flashcards editor.
    app.navigate('Flashcards')
    page = app.flashcard_page
    other_deck = app.store.create_deck(subject, 'Other deck')
    page.open_deck(other_deck)
    page.card_form()
    page.front_entry.insert('1.0', 'Keep this draft')
    app.navigate('AI Tutor')
    exam.open_deck_button.invoke()
    assert app.current_page == 'AI Tutor' and 'Finish your current work' in exam.card_notice.cget('text')
    app.navigate('Flashcards')
    assert page.view == 'card_form' and page.front_entry.get('1.0', 'end-1c') == 'Keep this draft'
    page.show_deck(other_deck)  # Same destination as the card form's Cancel.

    app.store.create_flashcard(other_deck, 'Unrated question', 'Unrated answer')
    page.start_review(other_deck)
    current_card = page.current_card['id']
    app.navigate('AI Tutor')
    exam.open_deck_button.invoke()
    assert app.current_page == 'AI Tutor' and page.current_card['id'] == current_card
    app.navigate('Flashcards')
    page.open_deck(other_deck)
    page.query.set('Unrelated search')
    page.search.delete(0, 'end')
    page.search.insert(0, 'Unsubmitted search')
    app.navigate('AI Tutor')

    # A rename still follows the saved ID, and the old search cannot hide the card.
    app.store.update_deck(deck, 'Renamed review deck')
    exam.open_deck_button.invoke()
    assert app.current_page == 'Flashcards' and page.deck_id == deck
    assert page.deck_snapshot['name'] == 'Renamed review deck'
    assert page.query.get() == '' and page.search.get() == 'Unsubmitted search'
    assert '101 matching cards' in page.count_summary.cget('text')
    first_row = page.body.grid_slaves(row=4, column=0)[0]
    assert first_row.grid_slaves(row=0, column=0)[0].cget('text') == saved['front']
    assert page.study_button.cget('state') == 'normal'
    assert len(fixture.requests) == requests_before_card
    app.navigate('AI Tutor')
    assert exam.index == 0 and exam.feedback_ready and exam.open_deck_button.winfo_manager()
    exam.open_deck_button.invoke()
    assert page.deck_id == deck and page.search.get() == 'Unsubmitted search'
    app.navigate('AI Tutor')

    for index in (1, 2):
        exam.next_button.invoke()
        assert exam.index == index and not exam.feedback_ready
        assert not exam.open_deck_button.winfo_manager() and not exam.card_notice.cget('text')
        assert not exam.answer.get('1.0', 'end-1c')
        exam.answer.insert('1.0', 'It follows arrival order.')
        assessment = 'correct' if index == 1 else 'partial'
        fixture.content = json.dumps(dict(assessment=assessment, strength='FIFO.', gap='Add LIFO.', review='Both orders.'))
        exam.submit_button.invoke()
        wait_for_idle()
        if index == 1:
            assert 'Compare with the answer key' in exam.assessment.cget('text')
            assert all(not label.winfo_manager() for label in exam.feedback_sections[:2])
            assert 'question bank' in exam.feedback_sections[2].cget('text')
            exam.card_button.invoke()
            draft = exam.card_draft
            assert draft.back.get('1.0', 'end-1c') == exam.reference.cget('text')
            draft.cancel()
            assert not exam.card_draft and len(app.store.flashcards(deck)) == 101
        else:
            assert exam.feedback_sections[1].cget('text') == 'Add LIFO.'
            assert exam.feedback_sections[0].cget('text') == 'FIFO.'
            assert all(label.winfo_manager() for label in exam.feedback_sections)
    exam.next_button.invoke()
    assert exam.finished and 'complete' in exam.notice.cget('text')
    assert not app.store.tutor_conversations()
    assert len(app.store.questions(subject)) == 4
    exam.subject.set('Other subject')
    exam.start_button.invoke()
    assert len(exam.questions) == 1
    assert exam.question.cget('text') == 'Explain binary search.'
    exam.answer.insert('1.0', 'Linear scan.')
    fixture.content = json.dumps(dict(assessment='incorrect', strength='', gap='Halve the interval.', review='Search order.'))
    exam.submit_button.invoke()
    wait_for_idle()
    assert 'Needs correction' in exam.assessment.cget('text')
    assert exam.feedback_sections[0].cget('text') == 'No correct points identified.'


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, closing(FakeOllama()) as fixture:
        app = Dashboard(Path(tmp) / 'oral.sqlite3')
        try:
            check(app, fixture)
        finally:
            app.close()
    print('PASS: Oral exam with isolated feedback, card draft and save, cancellation and three-question progress')
