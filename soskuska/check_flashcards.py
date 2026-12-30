"""Native flashcard workflow; uses disposable data and a fresh-process reopen."""
import argparse
import sqlite3
import subprocess
import sys
import tempfile
import time
import tkinter
import traceback
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from flashcard_page import ANSWER_HIGHLIGHT, FLIP_SECONDS
from storage import Store
from theme import COLORS as C


def wait_for_flip(page):
    """Wait for the native animation in probes that continue straight to rating."""
    if page.flip_job is None:
        return
    waiter = tkinter.Frame(page)
    completed = False

    def poll(remaining):
        nonlocal completed
        if page.flip_job is None or remaining == 0:
            completed = page.revealed
            waiter.destroy()
        else:
            waiter.after(20, poll, remaining - 1)

    waiter.after(0, poll, 100)
    page.wait_window(waiter)
    assert completed, "Flashcard flip did not complete"


def run_check(path, reopen=False):
    app = Dashboard(path)
    page = app.flashcard_page
    errors = []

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

    def show_edge_on_frame():
        page.after_cancel(page.flip_job)
        now = time.monotonic()
        with patch("flashcard_page.time.monotonic", return_value=now):
            page.draw_flip(now - FLIP_SECONDS * 0.55)

    def initial():
        app.geometry("1024x700")
        app.navigate("Flashcards")
        assert app.store.decks() == []
        app.store.create_subject("Математика")
        app.refresh_data()
        page.new_deck_button.invoke()
        page.save_button.invoke()
        assert page.view == "deck_form" and app.store.decks() == []
        page.name_entry.insert(0, "Algebra – skúška")
        page.all_decks_button.invoke()
        page.review_history_button.invoke()
        assert page.view == "deck_form" and page.name_entry.get() == "Algebra – skúška"
        page.description.insert("1.0", "Definitions and recall")
        page.save_button.invoke()
        did = app.store.decks()[0]["id"]
        assert page.view == "deck"
        app.update_idletasks()
        search = next(w for w in page.search.winfo_children() if isinstance(w, tkinter.Entry))
        app.focus_force()
        app.event_generate("<Control-k>")
        assert app.focus_get() == search
        page.new_card_button.invoke()
        page.save_button.invoke()
        assert page.view == "card_form" and app.store.flashcards(did) == []
        page.front_entry.insert("1.0", "Что такое производная?")
        page.back_entry.insert("1.0", "Предел отношения приращений.")
        app.update_idletasks()
        editor = next(w for w in page.front_entry.winfo_children() if isinstance(w, tkinter.Text))
        editor.mark_set("insert", "1.0")
        editor.focus_force()
        editor.event_generate("<Control-k>")
        assert app.focus_get() == editor
        assert page.front_entry.get("1.0", "end-1c") == "Что такое производная?"
        page.all_decks_button.invoke()
        page.review_history_button.invoke()
        assert page.view == "card_form" and page.front_entry.get("1.0", "end-1c") == "Что такое производная?"
        # Navigating away preserves an unfinished authoring draft.
        app.navigate("Dashboard")
        app.navigate("Flashcards")
        assert page.front_entry.get("1.0", "end-1c") == "Что такое производная?"
        page.save_button.invoke()
        page.new_card_button.invoke()
        page.front_entry.insert("1.0", "Second card?")
        page.back_entry.insert("1.0", "Second answer.")
        page.save_button.invoke()
        page.deck_form(did)
        page.name_entry.delete(0, "end")
        page.name_entry.insert(0, "Algebra – edited")
        page.save_button.invoke()
        cid = app.store.flashcards(did)[0]["id"]
        page.card_form(cid)
        page.front_entry.insert("end", " Updated.")
        # S27-04: a failed deck read after the save retries only the read, never a second update.
        with patch.object(app.store, "deck", side_effect=sqlite3.OperationalError("locked")):
            page.save_button.invoke()
        saved = app.store.flashcard(cid)
        assert page.view == "card_form" and saved["revision"] == 1 and saved["front"].endswith("Updated."), saved
        assert page.save_button.cget("text") == app.translator.text("Refresh deck")
        assert app.translator.text("Card saved. Refresh deck to load saved content; do not save it again.") in page.status.cget("text")
        page.save_button.invoke()
        assert page.view == "deck" and app.store.flashcard(cid) == saved
        page.search.insert(0, "ВТОРОЙ НЕТ")
        page.search_cards()
        assert "No matching cards" in " ".join(texts(page.body))
        page.search.delete(0, "end")
        page.search_cards()
        page.study_button.invoke()
        app.update_idletasks()
        assert page.current_card["id"] == app.store.due_flashcards(did)[0]["id"]
        assert not page.revealed
        assert page.answer_panel.winfo_manager()=='' and page.rating_actions.winfo_manager()==''
        assert all(b.cget("state") == "disabled" for b in page.rating_buttons.values())
        page.rate("Good", cid, page.current_card["revision"])
        assert app.store.flashcard_history() == []
        page.reveal_button.invoke()
        starting_job = page.flip_job
        assert starting_job is not None and not page.revealed
        page.reveal()
        assert page.flip_job == starting_job  # Repeated reveal does not restart the flip.
        assert page.answer.cget("text") == ""
        page.rate("Good", cid, page.current_card["revision"])
        assert app.store.flashcard_history() == []
        width = page.front_label.cget("wraplength")
        footer_top = page.review_footer.winfo_rooty()
        # Drive one edge-on frame without relying on runner timer precision.
        app.update_idletasks()
        assert page.flip_text.cget("text") == page.current_card["front"]
        show_edge_on_frame()
        app.update_idletasks()
        assert page.flip_text.cget("text") == page.current_card["back"]
        assert page.flip_surface.winfo_width() < page.review_card_panel.winfo_width() / 4
        assert page.review_footer.winfo_rooty() == footer_top
        assert page.answer.cget("text") == "" and not page.answer_panel.winfo_manager()
        assert page.front_label.cget("wraplength") == width
        assert all(b.cget("state") == "disabled" for b in page.rating_buttons.values())
        wait_for_flip(page)
        # The answer and ratings become usable once the card faces forward.
        assert page.answer.cget("text") == page.current_card["back"]
        assert all(b.cget("state") == "normal" for b in page.rating_buttons.values())
        assert panel_colors() == ANSWER_HIGHLIGHT[0] != ANSWER_HIGHLIGHT[-1]
        assert page.answer_panel.cget("border_width") > 0  # Without a border the outline color is invisible.
        app.update_idletasks()
        assert page.answer.winfo_ismapped() and page.rating_buttons["Good"].winfo_ismapped()
        when_settled(rating)

    def panel_colors():
        return {name: page.answer_panel.cget(name) for name in ANSWER_HIGHLIGHT[0]}

    def when_settled(callback, attempts=100):
        def poll():
            if page.answer_highlight.job is None:
                callback()
            else:
                assert attempts, "answer highlight never settled"
                when_settled(callback, attempts - 1)
        app.after(20, guarded(poll))

    def texts(widget):
        result = []
        for child in widget.winfo_children():
            if isinstance(child, ctk.CTkLabel):
                result.append(child.cget("text"))
            result.extend(texts(child))
        return result

    def rating():
        assert page.answer.winfo_ismapped()
        # At rest the outline matches the fill, so the panel looks as it did before the highlight.
        assert panel_colors() == {"fg_color": C["raised"], "border_color": C["raised"]}
        stale = dict(page.current_card)
        other = Store(path)
        try:
            other.update_flashcard(stale["id"], stale["front"] + " Changed elsewhere.", stale["back"], stale["revision"])
        finally:
            other.close()
        page.rating_buttons["Good"].invoke()
        assert not page.revealed and app.store.flashcard_history() == []
        page.reveal_button.invoke()
        wait_for_flip(page)
        app.update_idletasks()
        assert page.answer_highlight.job is not None
        right = app.winfo_rootx() + app.winfo_width()
        assert all(button.winfo_rootx() + button.winfo_width() <= right for button in page.rating_buttons.values())
        first = dict(page.current_card)
        with patch.object(app.store, "rate_flashcard", side_effect=sqlite3.OperationalError("disk full")):
            page.rating_buttons["Good"].invoke()
        assert page.revealed and page.current_card["id"] == first["id"]
        assert page.review_notice.cget('text') and page.review_notice.winfo_manager()=='grid'
        assert app.store.flashcard_history() == []
        page.rating_buttons["Good"].invoke()
        assert len(app.store.flashcard_history()) == 1
        # Rating during the highlight must not leave a callback for the destroyed answer panel.
        assert page.answer_highlight.job is None
        page.rate("Good", first["id"], first["revision"])
        assert len(app.store.flashcard_history()) == 1  # Stale button cannot rate the next card.
        app.navigate("Dashboard")
        app.navigate("Flashcards")
        assert page.view == "review" and not page.revealed
        page.reveal_button.invoke()
        app.update_idletasks()
        show_edge_on_frame()
        app.navigate("Dashboard")
        assert page.flip_job is None and not page.revealed and page.answer.cget("text") == ""
        assert page.flip_backdrop is None
        app.navigate("Flashcards")
        page.reveal_button.invoke()
        wait_for_flip(page)
        page.rating_buttons["Again"].invoke()
        assert page.current_card is None
        assert len(app.store.flashcard_history()) == 2
        did = app.store.decks()[0]["id"]
        page.show_deck(did)
        assert page.study_button.cget("state") == "disabled"
        assert app.store.decks()[0]["due_count"] == 0
        sid = app.store.deck(did)["subject_id"]
        app.store.delete_subject(sid)
        app.refresh_data()
        page.show_deck(did)
        assert "subject deleted" in " ".join(texts(page.body))
        page.show_history()
        assert "Предел отношения приращений." in " ".join(texts(page.body))
        page.show_deck(did)
        page.ask_delete("card", first["id"])
        page.show_deck(did)  # Cancel.
        assert app.store.flashcard(first["id"])
        page.ask_delete("card", first["id"])
        with patch.object(app.store, "deck", side_effect=sqlite3.OperationalError("locked")):
            page.confirm_button.invoke()
        assert page.view == "card_deleted" and page.pending_delete is None
        assert not page.confirm_button.winfo_exists()
        assert "Card deleted. Refresh deck" in page.status.cget("text")
        assert app.store.flashcard(first["id"]) is None
        with patch.object(app.store, "delete_flashcard") as delete:
            page.refresh()
            delete.assert_not_called()
        assert page.view == "deck"
        assert len(app.store.flashcard_history()) == 2
        page.ask_delete("deck", did)
        app.store.create_flashcard(did, "Fresh front", "Fresh back")
        page.confirm_button.invoke()
        assert app.store.deck(did) and page.pending_delete
        assert "changed" in page.status.cget("text")
        page.show_deck(did)
        app.close()

    def resumed():
        app.geometry("1024x700")
        app.navigate("Flashcards")
        deck = app.store.decks()[0]
        assert deck["subject_id"] is None and deck["due_count"] == 1
        assert len(app.store.flashcard_history()) == 2
        page.open_deck(deck["id"])
        page.study_button.invoke()
        assert page.current_card["front"] == "Fresh front"
        page.reveal_button.invoke()
        wait_for_flip(page)
        assert page.answer.cget("text") == "Fresh back"
        page.rating_buttons["Good"].invoke()
        assert len(app.store.flashcard_history()) == 3
        page.show_deck(deck["id"])
        page.ask_delete("deck", deck["id"])
        page.confirm_button.invoke()
        assert app.store.decks() == []
        history = app.store.flashcard_history()
        assert len(history) == 3 and all(e["deck_id"] is None and e["card_id"] is None for e in history)
        page.show_history()
        assert "Fresh back" in " ".join(texts(page.body))
        assert app.store.seconds() == 0
        # Closing during the flip must cancel its callback along with the window.
        subject = app.store.create_subject("Close check")
        did = app.store.create_deck(subject, "Close check")
        app.store.create_flashcard(did, "Front", "Back")
        page.start_review(did)
        page.reveal_button.invoke()
        assert page.flip_job is not None
        app.close()
        assert page.flip_job is None
        assert page.answer_highlight.job is None

    def callback_error(kind, value, tb):
        errors.append(str(value))
        traceback.print_exception(kind, value, tb)
        app.destroy()

    def timeout():
        errors.append("Flashcard UI check timed out")
        app.destroy()

    app.report_callback_exception = callback_error
    app.after(900, guarded(resumed if reopen else initial))
    app.after(15000, timeout)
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
            path = Path(directory) / "flashcards.sqlite3"
            run_check(path)
            reopened = Store(path)
            try:
                assert reopened.decks()[0]["due_count"] == 1
                assert len(reopened.flashcard_history()) == 2
            finally:
                reopened.close()
            subprocess.run([sys.executable, "-u", str(Path(__file__).resolve()), "--reopen", str(path)], check=True, timeout=25)
            print("PASS: deck/card CRUD, validation, draft navigation, reveal/rating guard, write failure/retry, scheduling, retained review snapshots, deletion reconfirmation, compact layout and fresh-process reopen", flush=True)
