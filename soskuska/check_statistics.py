"""Native Statistics integration check; disposable database and process reopen."""
import argparse
import sqlite3
import subprocess
import sys
import tempfile
import tkinter
import traceback
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from time import monotonic
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from knowledge_map import DETAIL_HIGHLIGHT
from theme import COLORS as C


def texts(widget):
    result = []
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkLabel):
            result.append(child.cget("text"))
        result.extend(texts(child))
    return result


def check_map_status_and_transitions(app, knowledge, subject_key):
    """Topic status without relying on color, and a detail card that opens in place."""
    branch = knowledge.branches[subject_key]
    nodes = {key[2]: node for key, (owner, _, node, _) in knowledge.nodes.items() if owner is branch}
    first, _, third = list(nodes)[:3]  # In the order shown: topics with mistakes come first.
    viewport = app.scroll._parent_canvas

    def top(widget):
        app.update_idletasks()
        return widget.winfo_rooty() - viewport.winfo_rooty()

    def bottom(widget):
        return top(widget) + widget.winfo_height()

    def colors():
        return {name: knowledge.detail.cget(name) for name in DETAIL_HIGHLIGHT[0]}

    # Fixture: Topic 01 is wrong, Topic 02 is unanswered and the other eleven are correct.
    assert nodes['Topic 00'].cget('text').startswith('✓') and nodes['Topic 01'].cget('text').startswith('!')
    assert nodes['Topic 02'].cget('text').startswith('!')
    # The subject counts all of its topics, including those on the next page, folded or not.
    assert branch.subject.cget('text').splitlines()[-1] == '! 2 · ✓ 11'
    branch.subject.invoke()
    assert branch.subject.cget('text').startswith('+') and branch.subject.cget('text').endswith('! 2 · ✓ 11')
    branch.subject.invoke()
    app.update_idletasks()
    # Rows are as tall as their nodes; the connecting lines must not stretch them.
    step = nodes['Topic 04'].winfo_rooty() - nodes['Topic 03'].winfo_rooty()
    assert step <= nodes['Topic 03'].winfo_height() + app.scroll.native_pixels(24), step

    # Closing the card above must not move the clicked topic away from the pointer.
    nodes[first].invoke()
    app.scroll.scroll_to_widget(nodes[third])
    before = top(nodes[third])
    assert bottom(knowledge.detail) < before
    nodes[third].invoke()
    assert abs(top(nodes[third]) - before) <= 2, (before, top(nodes[third]))
    assert knowledge.detail.winfo_rootx() + knowledge.detail.winfo_width() == (
        nodes[third].winfo_rootx() + nodes[third].winfo_width())
    # A topic near the lower edge moves up only as far as its card needs.
    nodes[first].invoke()
    app.scroll.scroll_to_widget(nodes[first])
    lowest = [name for name in nodes if bottom(nodes[name]) <= viewport.winfo_height()][-1]
    before = top(nodes[lowest])
    nodes[lowest].invoke()
    assert 0 <= top(nodes[lowest]) < before
    assert viewport.winfo_height() - 40 <= bottom(knowledge.detail) <= viewport.winfo_height(), bottom(knowledge.detail)

    # The card is complete at once; only its colors settle.
    assert lowest != 'Topic 01'
    nodes['Topic 01'].invoke()
    assert colors() == DETAIL_HIGHLIGHT[0] and knowledge.detail.cget('border_width') > 0
    limit = monotonic() + 5
    while knowledge.highlight.job is not None:
        assert monotonic() < limit, 'topic highlight never settled'
        app.update()
    assert colors() == {'fg_color': C['selected'], 'border_color': C['selected']}
    knowledge.render()  # Refreshing the report keeps the open topic, which is not new.
    assert knowledge.detail is not None and knowledge.highlight.job is None
    assert colors() == DETAIL_HIGHLIGHT[-1]
    knowledge.query.set('topic 01')
    knowledge.open_active_match()
    assert knowledge.highlight.job is not None
    knowledge.nodes[(*subject_key, 'Topic 01')][2].invoke()
    assert knowledge.detail is None and knowledge.highlight.job is None
    knowledge.open_active_match()
    knowledge.next.invoke()
    assert knowledge.page == 1 and knowledge.highlight.job is None
    knowledge.previous.invoke()
    app.clear_search()


def check_knowledge_map(app):
    page = app.statistics_page
    app.geometry('1024x700')
    sid = app.store.create_subject('Data structures')
    for index in range(13):
        name = f'Topic {index:02}'
        tid = app.store.create_topic(sid, name)
        app.store.create_question(sid, f'Question {index}?', ['one', 'two', 'three', 'four'], 0,
                                  topic_id=tid)
    test = app.store.start_practice(sid, 13)
    for item in app.store.practice_items(test):
        if item['topic_name'] != 'Topic 02':
            app.store.save_practice_answer(test, item['position'], int(item['topic_name'] == 'Topic 01'))
    app.store.complete_practice(test)
    other = app.store.create_subject('Algorithms')
    sorting = app.store.create_topic(other, 'Topic 12')
    app.store.create_question(other, 'Sort?', ['one', 'two', 'three', 'four'], 0, topic_id=sorting)
    other_test = app.store.start_practice(other, 1)
    app.store.save_practice_answer(other_test, 0, 0)
    app.store.complete_practice(other_test)
    page.load('Last 7 days')
    with patch.object(app.store, 'statistics', side_effect=AssertionError('Map toggle re-read the database')):
        page.map_button.invoke()
    app.update_idletasks()
    knowledge = page.knowledge_map
    assert knowledge.winfo_ismapped() and not page.body.winfo_ismapped()
    assert knowledge.page_label.cget('text') == 'Page 1 / 2 · 15 topic results'
    assert len(knowledge.nodes) == 12
    subject_key = sid, 'Data structures'
    assert set(knowledge.branches) == {subject_key, (other, 'Algorithms')}
    assert '100%' in knowledge.nodes[(other, 'Algorithms', 'Topic 12')][2].cget('text')

    def select_topic(name):
        key = (*subject_key, name)
        if knowledge.selection != key:
            knowledge.nodes[key][2].invoke()
        assert knowledge.selection == key

    def detail_button(label):
        return next(button for button in knowledge.detail.winfo_children()
                    if isinstance(button, ctk.CTkButton) and button.cget('text') == label)

    def review_button():
        select_topic('Topic 01')
        return detail_button('Review test with mistakes')

    def topic_button(name):
        select_topic(name)
        return detail_button('Practise this topic')

    def search_buttons():
        return [button for button in knowledge.search_results.winfo_children()
                if isinstance(button, ctk.CTkButton)]

    def search_key(key):
        editor = next(child for child in knowledge.search.winfo_children() if isinstance(child, tkinter.Entry))
        editor.focus_force()
        editor.event_generate(f'<KeyPress-{key}>')

    with patch.object(app.store, 'statistics', side_effect=AssertionError('Map search re-read the database')):
        knowledge.query.set('tópic 12')
        first, second = search_buttons()
        assert first.cget('text') == 'Topic: Topic 12\nAlgorithms'
        assert second.cget('text') == 'Topic: Topic 12\nData structures'
        assert '1–2 of 2 matching topics' in texts(knowledge.search_results)
        first.invoke()
        assert knowledge.selection == (other, 'Algorithms', 'Topic 12')
        knowledge.branches[subject_key].subject.invoke()
        assert subject_key in knowledge.collapsed
        app.focus_search()
        app.update_idletasks()
        search_key('Down')
        assert knowledge.match_index == 1
        second = search_buttons()[1]
        search_key('Return')
        assert knowledge.page == 1 and subject_key not in knowledge.collapsed
        assert knowledge.selection == (*subject_key, 'Topic 12')
        node = knowledge.selected_node
        viewport = app.scroll._parent_canvas
        app.update_idletasks()
        assert viewport.winfo_rooty() <= node.winfo_rooty(), (
            viewport.winfo_rooty(), node.winfo_rooty(), node.winfo_ismapped(),
            node.winfo_manager(), node.winfo_geometry(), node.master.winfo_geometry(),
            knowledge.winfo_geometry(), viewport.yview(), viewport.bbox('all'),
        )
        assert node.winfo_rooty() + node.winfo_height() <= viewport.winfo_rooty() + viewport.winfo_height()
        assert 'Topic: Topic 12' in texts(knowledge.detail)
        assert detail_button('Open questions').cget('state') == 'normal'
        stale_match = second.cget('command')
        app.focus_search()
        app.update_idletasks()
        assert viewport.winfo_rooty() <= knowledge.search.winfo_rooty()
        knowledge.query.set('topíc 01 DATA')
        knowledge.open_active_match()
        assert knowledge.page == 0 and knowledge.selection == (*subject_key, 'Topic 01')
        stale_match()
        assert knowledge.selection == (*subject_key, 'Topic 01')
        knowledge.query.set('topic')
        assert len(search_buttons()) == 4 and '1–4 of 15 matching topics' in texts(knowledge.search_results)
        app.focus_search()
        app.update_idletasks()
        for _ in range(4):
            search_key('Down')
        assert '5–8 of 15 matching topics' in texts(knowledge.search_results)
        knowledge.query.set('unfindable topic')
        assert not search_buttons() and 'No matching topics in this period.' in texts(knowledge.search_results)
        app.update_idletasks()
        assert viewport.winfo_rooty() <= knowledge.search.winfo_rooty()
        assert knowledge.selection == (*subject_key, 'Topic 01')
        app.clear_search()
        assert knowledge.query.get() == '' and not knowledge.search_results.winfo_manager()
        knowledge.clear_detail()

        knowledge.query.set('tópic 12')
        stale_result = search_buttons()[1].cget('command')
        search_buttons()[1].invoke()
        assert knowledge.page == 1
        knowledge.mistakes_checkbox.toggle()
        assert knowledge.query.get() == 'tópic 12'
        assert knowledge.page == 0 and knowledge.selection is None and knowledge.detail is None
        assert set(knowledge.nodes) == {(*subject_key, 'Topic 01'), (*subject_key, 'Topic 02')}
        assert set(knowledge.branches) == {subject_key}
        # The subject still counts the topics that the filter hides.
        assert knowledge.branches[subject_key].subject.cget('text').endswith('! 2 · ✓ 11')
        assert not knowledge.pager.winfo_manager()
        assert not search_buttons() and 'No matching topics with mistakes.' in texts(knowledge.search_results)
        stale_result()
        assert knowledge.selection is None
        knowledge.query.set('topic')
        assert '1–2 of 2 matching topics' in texts(knowledge.search_results)
        app.focus_search()
        app.update_idletasks()
        search_key('Down')
        search_key('Return')
        assert knowledge.selection == (*subject_key, 'Topic 02')
        assert detail_button('Practise this topic').cget('state') == 'normal'
        app.clear_search()
        assert knowledge.mistakes_checkbox.get() and not knowledge.search_results.winfo_manager()
        knowledge.mistakes_checkbox.toggle()
        assert len(knowledge.nodes) == 12 and knowledge.selection == (*subject_key, 'Topic 02')
        knowledge.clear_detail()
        check_map_status_and_transitions(app, knowledge, subject_key)

    with patch.object(app.store, 'statistics', side_effect=AssertionError('Graph interaction re-read the database')):
        select_topic('Topic 02')
        assert '0 correct · 0 wrong · 1 unanswered' in texts(knowledge.detail)
        branch, _, node, _ = knowledge.nodes[(*subject_key, 'Topic 02')]
        assert branch.links[0][1].winfo_manager()
        branch.subject.invoke()
        assert knowledge.detail is None and not node.winfo_manager()
        node.invoke()
        assert knowledge.detail is None
        branch.subject.invoke()
        select_topic('Topic 01')
        assert '0 correct · 1 wrong · 0 unanswered' in texts(knowledge.detail)
        viewport = app.scroll._parent_canvas
        assert knowledge.detail.winfo_rootx() + knowledge.detail.winfo_width() <= viewport.winfo_rootx() + viewport.winfo_width()
    stale = review_button().cget('command')
    knowledge.next.invoke()
    assert knowledge.page == 1 and len(knowledge.nodes) == 3 and knowledge.detail is None
    assert any(subject_id is None for subject_id, _ in knowledge.branches)
    stale()
    assert app.current_page == 'Statistics'
    with patch.object(app.store, 'statistics', side_effect=sqlite3.OperationalError('locked')):
        page.load('All time')
    assert knowledge.page == 1 and page.period.get() == 'Last 7 days'
    page.refresh_button.invoke()
    assert knowledge.page == 0 and page.period.get() == 'All time'

    old_date = datetime.now(timezone.utc) - timedelta(days=10)
    old_topic = app.store.create_topic(other, 'Past topic')
    app.store.create_question(other, 'Past question?', ['one', 'two', 'three', 'four'], 0, topic_id=old_topic)
    with patch('storage.utc_now', return_value=old_date):
        app.store.complete_practice(app.store.start_practice(other, 1, old_topic))
    knowledge.mistakes_checkbox.toggle()
    knowledge.query.set('past topic')
    assert not search_buttons()  # Still searching the loaded report.
    page.refresh_button.invoke()
    assert len(search_buttons()) == 1
    page.load('Last 7 days')
    assert knowledge.mistakes_checkbox.get() and knowledge.query.get() == 'past topic' and not search_buttons()
    app.clear_search()
    knowledge.mistakes_checkbox.toggle()
    page.load('All time')

    navigate = app.navigate
    active = []
    def concurrent_start(name):
        navigate(name)
        if name == 'Practice Tests':
            active.append(app.store.start_practice(sid, 1))

    with patch.object(app, 'navigate', side_effect=concurrent_start):
        review_button().invoke()
    assert app.practice_page.active_id == active[0]
    assert app.practice_page.run.winfo_manager()
    app.store.discard_practice(active[0])
    app.navigate('Statistics')
    review_button().invoke()
    assert app.practice_page.result_visible(test)
    app.navigate('Statistics')

    practice = app.practice_page
    with patch.object(app, 'navigate', side_effect=concurrent_start):
        topic_button('Topic 01').invoke()
    assert practice.active_id == active[-1] and practice.run.winfo_manager()
    app.store.discard_practice(active[-1])
    app.navigate('Statistics')

    read_active = app.store.active_practice
    reads = 0

    def active_during_setup():
        nonlocal reads
        reads += 1
        if reads == 2:
            active.append(app.store.start_practice(sid, 1))
        return read_active()

    with patch.object(app.store, 'active_practice', side_effect=active_during_setup):
        topic_button('Topic 01').invoke()
    assert practice.active_id == active[-1] and practice.run.winfo_manager()
    app.store.discard_practice(active[-1])
    app.navigate('Statistics')

    def concurrent_expired_test(name):
        navigate(name)
        if name == 'Practice Tests':
            then = datetime.now(timezone.utc) - timedelta(minutes=10)
            with patch('storage.utc_now', return_value=then):
                active.append(app.store.start_practice(sid, 1, minutes=5))

    with patch.object(app, 'navigate', side_effect=concurrent_expired_test):
        with patch.object(app.store, 'complete_practice', side_effect=sqlite3.OperationalError('locked')):
            topic_button('Topic 01').invoke()
    assert practice.active_id == active[-1] and practice.finishing
    assert 'retrying automatically' in practice.status.cget('text')
    practice.finish()
    assert practice.result_visible(active[-1])
    app.navigate('Statistics')
    destination = next(row for row in knowledge.rows if row['topic_name'] == 'Topic 01')['practice_topic_id']
    topic_button('Topic 01').invoke()
    assert practice.setup.winfo_manager() and practice.active_id is None
    assert practice.subject_ids[practice.subject.get()] == sid
    assert practice.topic_ids[practice.topic.get()] == destination
    assert practice.count.get() == '1'
    assert app.store.active_practice() is None
    practice.start_button.invoke()
    item, = app.store.practice_items(practice.active_id)
    assert item['topic_name'] == 'Topic 01'
    app.store.discard_practice(practice.active_id)
    app.navigate('Statistics')

    flashcards = app.flashcard_page
    unrelated = app.store.create_deck(sid, 'General cards')
    app.store.create_deck(other, 'Other subject cards', topic_id=sorting)
    select_topic('Topic 01')
    detail_button('Open flashcards').invoke()
    assert app.current_page == 'Flashcards' and flashcards.view == 'topic_decks'
    assert 'Decks linked to topic: Topic 01' in texts(flashcards.body)
    assert any('No decks linked to this topic.' in text for text in texts(flashcards.body))
    flashcards.new_deck_button.invoke()
    footer = flashcards.save_button.master
    next(w for w in footer.winfo_children() if isinstance(w, ctk.CTkButton) and w.cget('text') == 'Cancel').invoke()
    assert flashcards.view == 'topic_decks'
    flashcards.new_deck_button.invoke()
    flashcards.name_entry.insert(0, 'Topic review')
    app.navigate('Statistics')
    select_topic('Topic 01')
    detail_button('Open flashcards').invoke()
    assert app.current_page == 'Statistics'
    assert 'Finish your current work in Flashcards before opening decks from the Knowledge Map.' in texts(knowledge.detail)
    app.navigate('Flashcards')
    assert flashcards.name_entry.get() == 'Topic review'
    flashcards.save_button.invoke()
    linked_deck = flashcards.deck_id
    assert app.store.deck(linked_deck)['topic_id'] == destination
    app.store.create_flashcard(linked_deck, 'Topic question', 'Topic answer')
    flashcards.deck_form(unrelated)
    flashcards.deck_topic.set('Topic: Topic 01')
    flashcards.save_button.invoke()
    assert app.store.deck(unrelated)['topic_id'] == destination
    app.navigate('Statistics')
    select_topic('Topic 01')
    with patch.object(app.store, 'topic_decks', side_effect=sqlite3.OperationalError('locked')):
        detail_button('Open flashcards').invoke()
    assert app.current_page == 'Statistics'
    assert 'Could not access flashcard data. Please retry.' in texts(knowledge.detail)
    detail_button('Open flashcards').invoke()
    assert {'Topic review', 'General cards'} <= set(texts(flashcards.body))
    assert 'Other subject cards' not in texts(flashcards.body)
    listed_deck = next(child for child in flashcards.body.winfo_children() if 'Topic review' in texts(child))
    actions = next(child for child in listed_deck.winfo_children() if isinstance(child, ctk.CTkFrame))
    open_deck, study_due = [child for child in actions.winfo_children() if isinstance(child, ctk.CTkButton)]
    app.store.update_deck(linked_deck, 'Topic review', topic_id=None)
    for action in (open_deck, study_due):
        action.invoke()
        assert flashcards.view == 'topic_decks' and 'no longer linked' in flashcards.status.cget('text')
    app.store.update_deck(linked_deck, 'Topic review', topic_id=destination)
    open_deck.invoke()
    assert 'Topic question' in texts(flashcards.body)
    app.navigate('Statistics')

    bank = app.question_bank
    draft_subject = app.store.create_subject('Retained draft subject')
    app.open_question_bank(draft_subject)
    bank.query.set('Question')
    bank.show_question_form()
    bank.prompt_entry.insert('1.0', 'Draft question')
    app.navigate('My Subjects')
    app.subject_page.ask_delete(draft_subject)
    app.subject_page.confirm_delete()
    assert app.store.subject(draft_subject) is None
    app.navigate('Statistics')
    select_topic('Topic 01')
    detail_button('Open questions').invoke()
    assert app.current_page == 'Question Bank'
    assert bank.subject_id == draft_subject and bank.prompt_entry.get('1.0', 'end-1c') == 'Draft question'
    assert bank.question_form.winfo_manager()
    app.update_idletasks()
    assert 'Finish the current work' in bank.count_label.cget('text')
    assert viewport.winfo_rooty() <= bank.count_label.winfo_rooty()
    assert bank.count_label.winfo_rooty() + bank.count_label.winfo_height() <= viewport.winfo_rooty() + viewport.winfo_height()
    bank.hide_question_form()

    app.navigate('Statistics')
    select_topic('Topic 01')
    with patch.object(app.store, 'questions', side_effect=sqlite3.OperationalError('locked')):
        detail_button('Open questions').invoke()
    assert app.current_page == 'Statistics' and bank.subject_id == draft_subject and bank.query.get() == 'Question'
    assert 'Could not open questions. Please try again.' in texts(knowledge.detail)
    app.store.update_topic(destination, 'Renamed topic')
    detail_button('Open questions').invoke()
    assert app.current_page == 'Question Bank' and bank.subject_id == sid
    assert bank.topic_filter.get() == 'Topic: Renamed topic'
    assert bank.query.get() == 'Question'
    assert 'Question 1?' in texts(bank.cards) and 'Question 0?' not in texts(bank.cards)
    app.store.update_topic(destination, 'Topic 01')
    app.navigate('Statistics')

    empty = next(row for row in knowledge.rows if row['topic_name'] == 'Topic 02')
    question = next(row for row in app.store.questions(sid) if row['topic_id'] == empty['bank_topic_id'])
    app.store.delete_question(question['id'])
    page.load()
    select_topic('Topic 02')
    assert knowledge.nodes[(*subject_key, 'Topic 02')][3]['practice_topic_id'] is None
    detail_button('Open questions').invoke()
    assert bank.filter_topics[bank.topic_filter.get()] == empty['bank_topic_id']
    assert 'No matching questions. Try different filters.' in texts(bank.cards)
    app.navigate('Statistics')

    button = topic_button('Topic 01')
    app.store.delete_topic(destination)
    detail_button('Open flashcards').invoke()
    assert app.current_page == 'Statistics' and 'This topic no longer exists in this subject.' in texts(knowledge.detail)
    assert app.store.deck(linked_deck)['topic_id'] is None
    detail_button('Open questions').invoke()
    assert app.current_page == 'Statistics' and 'This topic no longer exists in this subject.' in texts(knowledge.detail)
    button.invoke()
    assert 'no longer exists' in practice.status.cget('text')
    assert practice.start_button.cget('state') == 'disabled'
    app.navigate('Statistics')
    unassigned = app.store.start_practice(sid, 1, None)
    app.store.complete_practice(unassigned)
    page.load()
    select_topic(None)
    detail_button('Open questions').invoke()
    assert app.current_page == 'Question Bank' and bank.topic_filter.get() == 'No topic'
    assert 'Question 1?' in texts(bank.cards) and 'Question 0?' not in texts(bank.cards)
    app.navigate('Statistics')
    page.map_button.invoke()
    app.update_idletasks()
    assert not knowledge.winfo_ismapped() and page.body.winfo_ismapped()


def run_check(path, reopen=False):
    app = Dashboard(path)
    page = app.statistics_page
    errors = []
    today = date.today()
    noon = datetime.combine(today, time(12)).astimezone(timezone.utc)

    def guarded(callback):
        def run():
            try:
                callback()
            except Exception as exc:
                errors.append(str(exc))
                traceback.print_exc()
                app.destroy()
        return run

    def later(callback):
        app.after(250, guarded(callback))

    def choose(period):
        page.period.set(period)
        page.period_picker.cget("command")(period)

    def initial():
        app.navigate("Statistics")
        app.update_idletasks()
        assert app.current_page == "Statistics" and page.winfo_ismapped()
        assert page.report["focus_seconds"] == page.report["reviews"] == 0
        assert "No completed tests" in texts(page.body)
        assert len(page.daily_chart.columns) == 7
        assert f"{today} · 0m 0s · 0 tests · 0 reviews" in texts(page.body)
        page.map_button.invoke()
        assert 'Complete a practice test to see topic results here.' in texts(page.knowledge_map)
        page.knowledge_map.mistakes_checkbox.toggle()
        assert 'Complete a practice test to see topic results here.' in texts(page.knowledge_map)
        page.knowledge_map.mistakes_checkbox.toggle()
        page.map_button.invoke()
        sid = app.store.create_subject("Математика — " + "dlhý názov " * 9)
        app.store.add_session(75, sid)
        with app.store.db:
            app.store.db.execute("INSERT INTO sessions(day,seconds,subject_id,subject_name) VALUES (?,?,?,?)",
                                 ((today - timedelta(days=10)).isoformat(), 125, sid, "Математика"))
        qid = app.store.create_question(sid, "Result?", ["one", "two", "three", "four"], 0)
        with patch("storage.utc_now", return_value=noon):
            aid = app.store.start_practice(sid, 1)
            app.store.save_practice_answer(aid, 0, 0)
            app.store.complete_practice(aid)
            did = app.store.create_deck(sid, "Review deck")
            cid = app.store.create_flashcard(did, "Question?", "Answer")
            app.store.rate_flashcard(cid, "Good", 0)
        page.refresh_button.invoke()
        assert page.report["focus_seconds"] == 75
        assert page.report["practice_accuracy"] == 100
        assert page.report["reviews"] == 1
        assert f"{today} · 1m 15s · 1 tests · 1 reviews" in texts(page.body)
        snapshot = page.report
        with patch.object(app.store, "statistics", side_effect=AssertionError("Subject metric queried statistics")):
            page.subject_picker.selected("Practice accuracy")
            assert page.report is snapshot
            assert "100.0% · 1/1 correct · Tests: 1" in texts(page.subject_rows)
            assert [bar.get() for bar in page.subject_bars] == [1]
        page.map_button.invoke()
        knowledge = page.knowledge_map
        _, _, node, _ = next(iter(knowledge.nodes.values()))
        node.invoke()
        assert knowledge.detail is not None
        knowledge.mistakes_checkbox.toggle()
        assert 'No topics with mistakes in this period.' in texts(knowledge.cards)
        assert knowledge.selection is None and knowledge.detail is None
        assert not knowledge.nodes and not knowledge.pager.winfo_manager()
        knowledge.mistakes_checkbox.toggle()
        assert len(knowledge.nodes) == 1 and knowledge.detail is None
        page.map_button.invoke()
        choose("Last 30 days")
        assert page.report["focus_seconds"] == 200
        assert page.subject_metric.get() == "Practice accuracy"
        chart = page.daily_chart
        assert len(chart.columns) == 30
        app.update_idletasks()
        historical_day = today - timedelta(days=10)
        column = chart.columns[19]
        with patch.object(app.store, "statistics", side_effect=AssertionError("Chart queried statistics")):
            preceding = chart.tk_focusPrev()
            preceding.focus_force()
            app.update()
            preceding.event_generate("<KeyPress-Tab>", when="tail")
            app.update()
            assert chart.focus_get() is chart, (preceding, chart.focus_get(), chart)
            assert chart.outline.cget("border_width") == 2
            # CTkFrame.bind targets its native canvas. Exercise the actual pointer binding.
            canvas = next(child for child in tkinter.Frame.winfo_children(column) if isinstance(child, tkinter.Canvas))
            canvas.event_generate("<Button-1>")
            assert page.selected_day == historical_day.isoformat()
            assert f"{historical_day} · 2m 5s · 0 tests · 0 reviews" in texts(page.body)
            chart.event_generate("<Right>")
            assert page.selected_day == (historical_day + timedelta(days=1)).isoformat()
            chart.event_generate("<Left>")
            assert page.selected_day == historical_day.isoformat()
        choose("All time")
        assert page.report["focus_seconds"] == 200
        assert page.report["start_day"] is None
        assert page.selected_day == historical_day.isoformat()
        old = page.report
        with patch.object(app.store, "statistics", side_effect=sqlite3.OperationalError("locked")):
            choose("Last 30 days")
        assert page.report is old and "Could not refresh" in page.status.cget("text")
        assert page.period.get() == "All time"
        assert page.subject_metric.get() == "Practice accuracy"
        assert page.selected_day == historical_day.isoformat()
        page.refresh_button.invoke()
        assert page.period.get() == page.report["period"] == "Last 30 days"
        assert "Could not refresh" not in page.status.cget("text")
        choose("Last 7 days")
        assert page.selected_day == today.isoformat()
        choose("All time")
        # Saved snapshots remain after deleting their source content.
        app.store.delete_subject(sid)
        page.refresh_button.invoke()
        assert page.report["focus_seconds"] == 200
        assert page.report["practice_correct"] == 1 and page.report["reviews"] == 1
        assert page.report["focus_by_subject"][0]["subject_id"] is None
        assert "subject deleted / unavailable" in " ".join(texts(page.subject_rows))
        page.subject_picker.selected("Saved focus time")
        # Two different names were saved before deletion. Both contribute to the denominator.
        assert [bar.get() for bar in page.subject_bars] == [0.625, 0.375]
        app.query.set("dashboard draft")
        app.focus_search()
        app.clear_search()
        assert app.query.get() == "dashboard draft"
        app.navigate("Dashboard")
        app.update_idletasks()
        assert not page.winfo_ismapped()
        app.navigate("Statistics")
        app.update_idletasks()
        assert page.period.get() == "All time"
        app.geometry("1024x700")
        later(compact)

    def compact():
        assert page.winfo_ismapped()
        right = app.winfo_rootx() + app.winfo_width()
        assert page.period_picker.winfo_rootx() + page.period_picker.winfo_width() <= right
        assert page.refresh_button.winfo_rootx() + page.refresh_button.winfo_width() <= right
        assert all(widget.winfo_rootx() + widget.winfo_width() <= right
                   for widget in [page.daily_chart, page.subject_picker, *page.subject_bars])
        assert "subject deleted / unavailable" in " ".join(texts(page.body))
        app.scroll.scroll_to_top()
        # Long reports remain reachable through the shared scroll container.
        app.scroll.event_generate("<MouseWheel>", delta=-1200)
        later(scrolled)

    def scrolled():
        assert app.scroll._parent_canvas.yview()[0] > 0
        app.navigate("My Subjects")
        sid = app.store.create_subject("Draft subject")
        app.open_question_bank(sid)
        app.update_idletasks()
        assert not page.winfo_ismapped()
        app.question_bank.query.set("keep search")
        app.navigate("Statistics")
        app.update_idletasks()
        app.focus_search()
        app.clear_search()
        assert app.question_bank.query.get() == "keep search"
        # Opening Statistics does not count tests/reviews as timer sessions.
        assert app.store.seconds() == 200
        app.close()

    def resumed():
        app.navigate("Statistics")
        app.update_idletasks()
        choose("All time")
        assert page.report["focus_seconds"] == 200
        assert page.report["practice_completed"] == 1
        assert page.report["practice_accuracy"] == 100
        assert page.report["reviews"] == 1
        assert len(page.daily_chart.columns) == 30
        check_knowledge_map(app)
        app.close()

    def callback_error(kind, value, tb):
        errors.append(str(value))
        traceback.print_exception(kind, value, tb)
        app.destroy()

    def timeout():
        errors.append("Statistics check timed out")
        app.destroy()

    app.report_callback_exception = callback_error
    app.after(900, guarded(resumed if reopen else initial))
    app.after(20000, timeout)
    try:
        app.mainloop()
    finally:
        app.store.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reopen", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    ctk.set_appearance_mode("dark")
    if args.reopen:
        run_check(args.reopen, reopen=True)
    else:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "statistics.sqlite3"
            run_check(path)
            subprocess.run([sys.executable, "-u", str(Path(__file__).resolve()), "--reopen", str(path)], check=True, timeout=30)
            print("PASS: period controls, saved results, topic map and practice shortcuts, fresh process and compact layout", flush=True)
