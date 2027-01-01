"""Native practice workflow with disposable content; never uses normal user data."""
import argparse
import sqlite3
import subprocess
import sys
import tempfile
import traceback
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from storage import Store
from theme import COLORS as C


def run_check(path, resume=False):
    app = Dashboard(path)
    page = app.practice_page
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

    def initial():
        app.geometry("1024x700")
        app.navigate("Practice Tests")
        assert page.start_button.cget("state") == "disabled"
        assert not app.store.practice_history()
        sid = app.store.create_subject("Математика – skúška")
        tid = app.store.create_topic(sid, "Algebra")
        for index in range(3):
            app.store.create_question(sid, f"Question {index}?", ["one", "two", "three", "four"], index,
                                      "Easy" if index < 2 else "Hard", tid, f"Explanation {index}")
        other = app.store.create_subject("Physics")
        app.store.create_question(other, "Second subject?", ["a", "b", "c", "d"], 2)
        app.refresh_data()
        page.show_config()
        page.subject.set("Математика – skúška")
        page.subject_changed()
        page.topic.set("Topic: Algebra")
        page.difficulty.set("Easy")
        page.update_available()
        assert page.available.cget("text").startswith("2 matching")
        page.count.set("2")
        page.start_button.invoke()
        later(answering)

    def answering():
        assert page.run.winfo_ismapped() and not page.results.winfo_ismapped()
        assert page.prompt.winfo_width() <= page.winfo_width()
        assert page.radios[-1].winfo_rootx() + page.radios[-1].winfo_width() <= app.winfo_rootx() + app.winfo_width()
        aid = page.active_id
        correct = page.items[0]["correct_option"]
        page.radios[correct].invoke()
        assert page.answer_rows[correct].cget('fg_color') == C['selected']
        assert page.answer_progress.get() == 0.5
        page.next_button.invoke()
        assert app.store.practice_attempt(aid)["current_index"] == 1
        with patch.object(app.store, "save_practice_answer", side_effect=sqlite3.OperationalError("disk full")):
            page.radios[3].invoke()
        assert page.choice.get() == -1
        assert all(row.cget('fg_color') == C['card'] for row in page.answer_rows)
        assert page.answer_progress.get() == 0.5
        assert app.store.practice_items(aid)[1]["selected_option"] is None
        app.navigate("Dashboard")
        app.navigate("Practice Tests")
        assert page.attempt["current_index"] == 1
        assert page.choice.get() == -1
        page.previous_button.invoke()
        assert page.choice.get() == correct
        page.clear_button.invoke()
        assert app.store.practice_attempt(aid)["answered"] == 0
        page.radios[correct].invoke()
        page.finish_button.invoke()
        assert "1 questions are unanswered" in page.confirm_text.cget("text")
        page.cancel_action()
        assert app.store.practice_attempt(aid)["status"] == "in_progress"
        # S27-02: a discard confirmed after another window changed an answer keeps the test.
        page.ask_action("discard")
        wrong = (correct + 1) % 4
        other = Store(path)
        try:
            other.save_practice_answer(aid, 0, wrong)
        finally:
            other.close()
        page.confirm_button.invoke()
        assert app.store.practice_attempt(aid)["status"] == "in_progress" and page.active_id == aid
        assert page.status.cget("text") == app.translator.text("This test changed in another window. Its current answers are shown; confirm again to continue.")
        assert page.pending_action is None and page.choice.get() == wrong
        # A conflict whose reload fails keeps the stale screen locked until a read succeeds.
        page.ask_action("discard")
        other = Store(path)
        try:
            other.save_practice_answer(aid, 0, correct)
        finally:
            other.close()
        with patch.object(app.store, "active_practice", side_effect=sqlite3.OperationalError("locked")):
            page.confirm_button.invoke()
        assert app.store.practice_attempt(aid)["status"] == "in_progress"
        assert page.status.cget("text") == app.translator.text("This test changed in another window and could not be reloaded. Your test is kept; open Practice Tests again to continue.")
        assert page.radios[0].cget("state") == "disabled"
        assert page.load() and page.radios[0].cget("state") == "normal" and page.choice.get() == correct
        page.radios[correct].invoke()
        assert app.store.practice_answers(aid)[0] == correct
        page.finish_button.invoke()
        with patch.object(app.store, "complete_practice", side_effect=sqlite3.OperationalError("database is locked")):
            page.confirm_button.invoke()
        assert page.finishing and page.radios[0].cget("state") == "disabled"
        with patch.object(page, "after"):
            page.tick()
        assert app.store.active_practice() is None
        assert app.store.practice_history()[0]["correct"] == 1
        assert app.store.practice_history()[0]["answered"] == 1
        assert not page.finishing
        assert page.mochi_reaction.cget("text") == app.translator.text(
            "Mochi is cheering you on. Try the questions you missed.")
        # Source edits/deletion must not rewrite the completed review.
        old_id = aid
        sid = app.store.practice_attempt(aid)["subject_id"]
        app.store.delete_subject(sid)
        page.view_result(old_id)
        app.update_idletasks()
        reaction = page.mochi_reaction
        assert reaction.cget("text") == app.translator.text(
            "Mochi is cheering you on. Try the questions you missed.")
        assert reaction.winfo_rootx() + reaction.winfo_width() <= app.winfo_rootx() + app.winfo_width()
        assert app.store.practice_items(aid)[0]["prompt"].startswith("Question")
        assert app.store.practice_attempt(aid)["subject_name"] == "Математика – skúška"
        later(timed_test)

    def timed_test():
        assert page.results.winfo_ismapped()
        page.show_config()
        page.subject.set("Physics")
        page.subject_changed()
        page.difficulty.set("All difficulties")
        page.update_available()
        page.count.set("1")
        page.limit.set("5 minutes")
        page.start_button.invoke()
        aid = page.active_id
        correct = page.items[0]["correct_option"]
        page.radios[correct].invoke()
        deadline = datetime.fromisoformat(page.attempt["deadline_at"])
        future = deadline + timedelta(seconds=1)
        with patch("practice_page.utc_now", return_value=future), patch("storage.utc_now", return_value=future), patch.object(page, "after"):
            with patch.object(app.store, "complete_practice", side_effect=sqlite3.OperationalError("disk full")):
                page.tick()
            assert page.finishing and app.store.active_practice()["answered"] == 1
            assert page.next_button.cget("state") == "disabled"
            page.tick()
        result = app.store.practice_attempt(aid)
        assert result["status"] == "completed" and result["correct"] == 1
        assert page.mochi_reaction.cget("text") == app.translator.text(
            "Mochi celebrates with you. All answers are correct!")
        assert result["completed_at"] == deadline.isoformat()
        later(background_completion)

    def background_completion():
        page.show_config()
        page.start_button.invoke()
        page.radios[page.items[0]["correct_option"]].invoke()
        aid = page.active_id
        future = datetime.fromisoformat(page.attempt["deadline_at"]) + timedelta(seconds=1)
        subject = page.attempt["subject_id"]
        for index in range(8):
            app.store.create_question(subject, f"Long bank question {index}: " + "context " * 30, ["a", "b", "c", "d"], 0)
        app.open_question_bank(subject)
        app.question_bank.show_question_form()
        app.question_bank.prompt_entry.insert("1.0", "Unfinished authoring draft")
        app.update_idletasks()
        canvas = app.scroll._parent_canvas
        canvas.yview_moveto(0.5)
        before = canvas.yview()
        assert before[0] > 0
        with patch("practice_page.utc_now", return_value=future), patch("storage.utc_now", return_value=future), patch.object(page, "after"):
            page.tick()
        app.update_idletasks()
        assert app.current_page == "Question Bank" and not page.winfo_ismapped()
        assert canvas.yview() == before, (before, canvas.yview())
        assert app.question_bank.prompt_entry.get("1.0", "end-1c") == "Unfinished authoring draft"
        assert app.store.practice_attempt(aid)["status"] == "completed"
        # Retry the wrong and unanswered questions of a result; the original stays unchanged.
        app.question_bank.hide_question_form()
        source_id = app.store.start_practice(subject, 3)
        source_question = app.store.practice_items(source_id)[0]
        app.store.save_practice_answer(source_id, 0, (source_question["correct_option"] + 1) % 4)  # Wrong.
        app.store.complete_practice(source_id)
        source_items = app.store.practice_items(source_id)
        app.navigate("Practice Tests")
        page.view_result(source_id)
        assert page.retry_button.cget("state") == "normal" and "(3)" in page.retry_button.cget("text")
        page.retry_button.invoke()
        retry_id = page.active_id
        assert retry_id not in (None, source_id) and page.run.grid_info() and len(page.items) == 3
        assert "Retry started" in page.status.cget("text")
        assert app.store.practice_items(source_id) == source_items
        # While the retry is unfinished, the result offers no second retry.
        page.view_result(source_id)
        assert "unfinished" in page.retry_note.cget("text")
        page.retry_button.invoke()  # Storage refuses while the retry is unfinished.
        assert app.store.active_practice()["id"] == retry_id and "current test" in page.status.cget("text")
        app.store.discard_practice(retry_id)
        page.load()
        # Leave an untimed attempt for a fresh process to resume.
        app.navigate("Practice Tests")
        page.show_config()
        page.limit.set("Untimed")
        page.start_button.invoke()
        page.radios[page.items[0]["correct_option"]].invoke()
        assert app.store.active_practice()["answered"] == 1
        app.close()

    def resumed():
        app.navigate("Practice Tests")
        assert page.active_id is not None
        assert page.choice.get() == page.items[0]["correct_option"]
        assert page.attempt["current_index"] == 0
        assert page.answer_rows[page.choice.get()].cget('fg_color') == C['selected']
        assert page.answer_progress.get() > 0
        page.finish_button.invoke()
        page.confirm_button.invoke()
        assert app.store.active_practice() is None
        assert len(app.store.practice_history()) == 5  # Includes the retried source test.
        assert app.store.practice_history()[0]["correct"] == 1
        assert app.store.seconds() == 0  # Practice results do not invent focus-session time.
        app.close()

    def callback_error(kind, value, tb):
        errors.append(str(value))
        traceback.print_exception(kind, value, tb)
        app.destroy()

    def timeout():
        errors.append("Practice UI check timed out")
        app.destroy()

    app.report_callback_exception = callback_error
    app.after(900, guarded(resumed if resume else initial))
    app.after(15000, timeout)
    try:
        app.mainloop()
    finally:
        app.store.close()
    assert not errors, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    ctk.set_appearance_mode("dark")
    if args.resume:
        run_check(args.resume, resume=True)
    else:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "practice.sqlite3"
            run_check(path)
            reopened = Store(path)
            try:
                assert reopened.active_practice()["answered"] == 1
                assert len(reopened.practice_history()) == 4  # Includes the retried source test.
            finally:
                reopened.close()
            subprocess.run([sys.executable, "-u", str(Path(__file__).resolve()), "--resume", str(path)], check=True, timeout=25)
            print("PASS: practice setup/filtering, answer save/retry, navigation/resume, scoring, immutable history, timed completion/retry, compact layout, background completion without scroll/draft changes and fresh-process resume", flush=True)
