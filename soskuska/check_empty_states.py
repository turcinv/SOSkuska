"""Verify illustrated empty states against real study and filter flows."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import tempfile
import tkinter as tk
from unittest.mock import patch

import customtkinter as ctk

from app import Dashboard
from empty_states import ART_SIZE, EmptyState
from preferences import DEFAULTS
from storage import Store


def only_empty(parent):
    states = [child for child in parent.winfo_children() if isinstance(child, EmptyState)]
    assert len(states) == 1, states
    return states[0]


def verify(app):
    app.geometry("1024x700")
    app.update()
    app.reflow()

    def assert_state(state, scene, message):
        app.update_idletasks()
        assert state.winfo_ismapped()
        assert state.scene == scene
        assert state.message.cget("text") == app.translator.text(message)
        assert state.message.winfo_ismapped()
        viewport = app.scroll._parent_canvas
        assert state.winfo_rootx() >= viewport.winfo_rootx()
        assert state.winfo_rootx() + state.winfo_width() <= viewport.winfo_rootx() + viewport.winfo_width()
        children = [state.message]
        if scene:
            assert state.artwork.winfo_ismapped()
            image = state.artwork.cget("image")
            assert image.cget("size") == ART_SIZE
            assert image.cget("light_image").tobytes() != image.cget("dark_image").tobytes()
            children.append(state.artwork)
        elif state.artwork is not None:
            assert not state.artwork.winfo_ismapped()
        for child in children:
            assert child.winfo_rootx() >= state.winfo_rootx()
            assert child.winfo_rootx() + child.winfo_width() <= state.winfo_rootx() + state.winfo_width()

    assert_state(app.empty, "subjects", "No subjects yet. Open My Subjects to create your first one.")
    narrow = app.frame(app.subject_grid, width=310, height=165)
    narrow.grid(row=1, column=0, columnspan=2, sticky="w")
    narrow.grid_propagate(False)
    narrow.grid_columnconfigure(0, weight=1)
    compact = EmptyState(app, narrow, "No subjects yet. Create your first subject to start studying.",
                         scene="subjects")
    compact.grid(row=0, column=0, sticky="ew")
    assert_state(compact, "subjects", "No subjects yet. Create your first subject to start studying.")
    assert int(compact.artwork.grid_info()["row"]) < int(compact.message.grid_info()["row"])
    narrow.destroy()
    app.navigate("My Subjects")
    assert_state(only_empty(app.subject_page.cards), "subjects",
                 "No subjects yet. Create your first subject to start studying.")
    app.navigate("Flashcards")
    flashcards = app.flashcard_page
    assert_state(only_empty(flashcards.body), "flashcards",
                 "No decks yet. Create a subject in My Subjects, then add your first deck.")
    flashcards.review_history_button.invoke()
    review_empty = only_empty(flashcards.body)
    assert_state(review_empty, "flashcards", "No saved reviews yet.")
    native_label = next(child for child in review_empty.artwork.winfo_children() if isinstance(child, tk.Label))
    dark_image = str(native_label.cget("image"))
    ctk.set_appearance_mode("Light")
    app.update_idletasks()
    assert str(native_label.cget("image")) != dark_image
    app.navigate("Practice Tests")
    practice = app.practice_page
    assert_state(only_empty(practice.history), "questions", "No completed tests yet.")
    app.navigate("Statistics")
    stats = app.statistics_page
    stats.map_button.invoke()
    graph = stats.knowledge_map
    assert_state(only_empty(graph.cards), "map", "Complete a practice test to see topic results here.")

    subject = app.store.create_subject("Long subject · " + "математика " * 7)
    app.navigate("Dashboard")
    assert not app.empty.winfo_manager()
    app.query.set("zzz-no-match")
    assert_state(app.empty, None, "No matching subjects. Try another name.")
    app.query.set("")
    app.navigate("My Subjects")
    subjects = app.subject_page
    subjects.query.set("zzz-no-match")
    assert_state(only_empty(subjects.cards), None, "No matching subjects. Try another name.")
    subjects.query.set("")

    app.open_question_bank(subject)
    bank = app.question_bank
    assert_state(only_empty(bank.cards), "questions", "No questions yet. Add your first multiple-choice question.")
    app.store.create_question(subject, "What should I study?", ["A", "B", "C", "D"], 0)
    bank.query.set("zzz-no-match")
    bank.render_questions()
    assert_state(only_empty(bank.cards), None, "No matching questions. Try different filters.")
    bank.query.set("")

    older_day = date.today() - timedelta(days=10)
    older_time = datetime.combine(older_day, time(12)).astimezone(timezone.utc)
    with patch("storage.utc_now", return_value=older_time):
        older_attempt = app.store.start_practice(subject, 1)
        app.store.save_practice_answer(older_attempt, 0, 0)
        app.store.complete_practice(older_attempt)
    app.navigate("Statistics")
    assert_state(only_empty(graph.cards), None, "No topic results in this period.")
    stats.period_picker.selected(app.translator.text("All time"))
    assert graph.nodes
    stats.period_picker.selected(app.translator.text("Last 7 days"))

    deck = app.store.create_deck(subject, "First deck")
    app.navigate("Flashcards")
    flashcards.open_deck(deck)
    assert_state(only_empty(flashcards.body), "flashcards", "No cards yet. Add your first flashcard.")
    app.store.create_flashcard(deck, "Front", "Back")
    flashcards.search.insert(0, "zzz-no-match")
    flashcards.search_cards()
    assert_state(only_empty(flashcards.body), None, "No matching cards. Add a card or change the search.")

    attempt = app.store.start_practice(subject, 1)
    app.store.save_practice_answer(attempt, 0, 0)
    app.store.complete_practice(attempt)
    app.navigate("Practice Tests")
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert practice.refresh_history((None, tomorrow, ""), 0)
    assert_state(only_empty(practice.history), None, "No completed tests match these filters.")
    app.navigate("Statistics")
    assert graph.nodes
    graph.mistakes_checkbox.toggle()
    assert_state(only_empty(graph.cards), None, "No topics with mistakes in this period.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", default="English")
    parser.add_argument("--scale", type=float, default=1)
    args = parser.parse_args()
    ctk.set_widget_scaling(args.scale)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "empty-states.sqlite3"
        store = Store(path)
        store.save_preferences(dict(DEFAULTS, ui_language=args.language), expected_revision=0)
        store.close()
        app = Dashboard(path)
        try:
            verify(app)
        finally:
            app.store.close()
            app.destroy()
    print(f"PASS: Mochi empty states, themes and filters ({args.language}, {args.scale:g}x)", flush=True)
