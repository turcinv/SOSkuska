"""Native check of the Dashboard's "What to study today" panel; disposable database only."""
import sqlite3
import tempfile
import traceback
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard

ctk.set_appearance_mode("light")
temp = tempfile.TemporaryDirectory()
path = Path(temp.name) / "today.sqlite3"
app = Dashboard(path)
errors = []
store = app.store


def guarded(callback):
    def run():
        try:
            callback()
        except Exception as exc:
            errors.append(str(exc))
            traceback.print_exc()
            app.destroy()
    return run


def later(callback, delay=300):
    app.after(delay, guarded(callback))


def card_texts():
    return [[w.cget("text") for w in card.winfo_children() if isinstance(w, ctk.CTkLabel)]
            for card in app.today_cards]


def inside(widget, container):
    app.update_idletasks()
    assert widget.winfo_rootx() >= container.winfo_rootx() - 1, widget
    assert widget.winfo_rootx() + widget.winfo_width() <= container.winfo_rootx() + container.winfo_width() + 1, widget


def start():
    app.geometry("1440x900")
    assert app.today_panel.winfo_manager() == "grid"
    assert not app.today_buttons and "Nothing is due" in card_texts()[0][0]
    assert app.today_tip.cget("text") == "Mochi suggests choosing one small task for your next study session."
    # Subjects with an exam in two days, questions, due cards and a test with mistakes.
    exam_day = (date.today() + timedelta(days=2)).isoformat()
    global physics, attempt, deck
    physics = store.create_subject("Physics", exam_date=exam_day)
    for n in range(3):
        store.create_question(physics, f"Physics question {n}?", ["right", "w1", "w2", "w3"], 0)
    deck = store.create_deck(physics, "Formulas")
    for n in range(4):
        store.create_flashcard(deck, f"Formula {n}", "Answer")
    attempt = store.start_practice(physics, 3)
    store.save_practice_answer(attempt, 0, 0)
    store.save_practice_answer(attempt, 1, 2)
    store.complete_practice(attempt)
    app.refresh_data()
    later(check_wide)


def check_wide():
    texts = card_texts()
    assert len(app.today_cards) == 3 and app.today_columns == 3, texts
    assert texts[0][0] == "Prepare for your exam" and "exam in 2 days" in texts[0][1], texts  # Urgent first.
    assert app.today_tip.cget("text") == "Mochi suggests starting with a short test, then revisiting what you missed."
    assert "Questions: 3 · cards: 4 (4 due)" in texts[0][1], texts
    assert texts[1][0] == "Review flashcards" and "4 cards due in Formulas" in texts[1][1], texts
    assert texts[2][0] == "Go over your last test" and "2 of 3 questions wrong or unanswered" in texts[2][1], texts
    rows = {card.winfo_rooty() for card in app.today_cards}
    assert len(rows) == 1, rows  # One row in the wide layout.
    for card in app.today_cards:
        inside(card, app.today_panel)
    # The panel sits between the focus room and the subjects.
    assert app.study_panel.winfo_rooty() < app.today_panel.winfo_rooty() < app.subject_grid.winfo_rooty()
    # Exam: opens Practice setup with the subject selected.
    app.today_buttons[0].invoke()
    page = app.practice_page
    assert app.current_page == "Practice Tests" and page.subject.get() == "Physics"
    assert page.setup.grid_info() and "Physics" in page.status.cget("text")
    app.navigate("Dashboard")
    # Mistakes: opens the saved result of that test.
    app.today_buttons[2].invoke()
    assert app.current_page == "Practice Tests" and page.results.grid_info()
    app.navigate("Dashboard")
    # Cards: starts the review of the deck with most due cards.
    app.today_buttons[1].invoke()
    flash = app.flashcard_page
    assert app.current_page == "Flashcards" and flash.view == "review" and flash.current_card is not None
    # A deck draft is never replaced by the shortcut.
    app.navigate("Dashboard")
    flash.deck_form()
    flash.name_entry.insert(0, "Draft deck")
    app.today_buttons[1].invoke()
    assert flash.view == "deck_form" and flash.name_entry.get() == "Draft deck"
    assert "draft" in flash.status.cget("text").lower()
    flash.show_decks()
    # Unsaved AI drafts in the open deck are never discarded by the shortcut.
    flash.open_deck(deck)
    generator = flash.generator
    generator.target = {"id": deck, "name": flash.deck_snapshot["name"]}
    generator.preview = {"rows": [{}]}
    app.navigate("Dashboard")
    app.today_buttons[1].invoke()
    assert flash.view == "deck" and "draft" in flash.status.cget("text").lower()
    generator.close()
    # An unfinished test stays in front of the mistakes and exam shortcuts.
    running = store.start_practice(physics, 1)
    app.navigate("Dashboard")
    for index in (0, 2):
        app.today_buttons[index].invoke()
        assert app.current_page == "Practice Tests" and page.active_id == running and page.run.grid_info()
        assert "unfinished test" in page.status.cget("text"), page.status.cget("text")
        app.navigate("Dashboard")
    store.discard_practice(running)
    app.navigate("Dashboard")
    app.geometry("1024x700")
    later(check_compact, 600)


def check_compact():
    app.reflow()
    app.update()
    assert app.layout_mode == "compact"
    assert app.today_columns == 3, app.today_columns  # Three cards fit beside each other at the minimum size.
    for card in app.today_cards:
        inside(card, app.today_panel)
    for button, card in zip(app.today_buttons, app.today_cards):
        inside(button, card)
    for label in app.today_labels:
        inside(label, app.today_panel)
    # A failed read keeps the previous suggestions.
    before = card_texts()
    before_tip = app.today_tip.cget("text")
    inside(app.today_tip, app.today_panel)
    with patch.object(store, "study_today", side_effect=sqlite3.OperationalError("locked")):
        try:
            app.refresh_today()
        except sqlite3.OperationalError:
            pass
    assert card_texts() == before
    assert app.today_tip.cget("text") == before_tip
    # An exam with no questions opens its question bank, never over another subject's open draft.
    chemistry = store.create_subject("Chemistry", exam_date=(date.today() + timedelta(days=1)).isoformat())
    bank = app.question_bank
    app.open_question_bank(physics)
    bank.show_question_form()
    bank.prompt_entry.insert("1.0", "Unsaved physics draft")
    app.navigate("Dashboard")
    app.refresh_data()
    exam = next(index for index, entry in enumerate(app.today_entries) if entry["kind"] == "exam")
    assert app.today_entries[exam]["subject_id"] == chemistry and not app.today_entries[exam]["questions"]
    assert app.today_tip.cget("text") == "Mochi suggests turning one idea from your exam notes into a practice question."
    app.today_buttons[exam].invoke()
    assert bank.subject_id == physics and bank.question_form.grid_info()
    assert bank.prompt_entry.get("1.0", "end-1c") == "Unsaved physics draft"
    assert bank.status.cget("text") == app.translator.text("Save or cancel the open draft here first, then open the suggestion again.")
    bank.hide_question_form()
    app.navigate("Dashboard")
    app.today_buttons[exam].invoke()
    assert app.current_page == "Question Bank" and bank.subject_id == chemistry
    store.update_subject(chemistry, "Chemistry", exam_date="")
    app.navigate("Dashboard")
    # Without an exam, due cards or mistakes the panel shows its empty state.
    store.update_subject(physics, "Physics", exam_date="")
    store.delete_deck(deck)
    perfect = store.start_practice(physics, 3)  # A newer test with no mistakes.
    for position in range(3):
        store.save_practice_answer(perfect, position, 0)
    store.complete_practice(perfect)
    app.refresh_data()
    assert not app.today_buttons and "Nothing is due" in card_texts()[0][0]
    app.close()


def timeout():
    errors.append("Study-today check timed out")
    app.destroy()


def callback_error(kind, value, tb):
    errors.append(str(value))
    traceback.print_exception(kind, value, tb)
    app.destroy()


app.report_callback_exception = callback_error
app.after(900, guarded(start))
app.after(20000, timeout)
try:
    app.mainloop()
finally:
    app.store.close()
assert not errors, errors
print("PASS: study-today suggestions (exam first when urgent, due cards, last-test mistakes), Open shortcuts, kept drafts, wide/compact layout, failed-read retention and empty state")
