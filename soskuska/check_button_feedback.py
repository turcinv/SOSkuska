"""Verify button feedback without changing native click behavior."""

import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk

from app import Dashboard
from button_feedback import PRESS_FEEDBACK_MS
from theme import COLORS as C
import ui_kit


def label(button):
    return next(child for child in button.winfo_children() if isinstance(child, tk.Label))


def pointer_event(target, event, *, outside=False):
    x = target.winfo_rootx() + target.winfo_width() // 2
    y = target.winfo_rooty() + target.winfo_height() // 2
    target.event_generate(event, rootx=0 if outside else x, rooty=0 if outside else y)


def assert_fill(button, role, theme_index):
    actual = str(label(button).cget("background")).lower()
    expected = C[role][theme_index].lower()
    assert actual == expected, (role, actual, expected, button.press_job)


def assert_full_button_fill(button):
    canvas = next(child for child in button.winfo_children() if isinstance(child, tk.Canvas))
    # A child label's resize must not change the size of the painted button.
    inner_label = label(button)
    inner_label.event_generate("<Configure>", width=inner_label.winfo_width(), height=inner_label.winfo_height())
    _, _, right, bottom = canvas.bbox("inner_parts")
    assert right >= button.winfo_width() - 2 and bottom >= button.winfo_height() - 2, (right, bottom)


def wait_pixels(app):
    # Keep processing native input and redraws while the press tint settles.
    waiter = tk.Frame(app)
    waiter.after(PRESS_FEEDBACK_MS + 100, waiter.destroy)
    app.wait_window(waiter)


def verify(app):
    panel = app.frame(app)
    panel.place(relx=0.5, rely=0.5, anchor="center")
    activations = []
    primary = app.button(panel, "Save", lambda: activations.append("save"), primary=True)
    outlined = app.button(panel, "Cancel", lambda: activations.append("cancel"))
    danger = ui_kit.danger_button(app, panel, "Delete", lambda: activations.append("delete"))
    for button in (primary, outlined, danger):
        button.pack()
    app.update()

    pointer_event(label(primary), "<Enter>")
    assert_fill(primary, "primary_hover", 1)
    size = primary.winfo_width(), primary.winfo_height()
    pointer_event(label(primary), "<ButtonPress-1>")
    pointer_event(label(primary), "<ButtonRelease-1>")
    assert activations == ["save"]
    assert_fill(primary, "primary_press", 1)
    assert (primary.winfo_width(), primary.winfo_height()) == size
    # Leaving a text label for the canvas keeps the feedback on the same button.
    pointer_event(label(primary), "<Leave>")
    assert_fill(primary, "primary_press", 1)
    wait_pixels(app)
    assert_fill(primary, "primary_hover", 1)
    pointer_event(label(primary), "<Leave>", outside=True)
    assert_fill(primary, "primary", 1)

    ctk.set_appearance_mode("Light")
    app.update()
    pointer_event(label(outlined), "<Enter>")
    assert_fill(outlined, "secondary_hover", 0)
    pointer_event(label(outlined), "<ButtonPress-1>")
    assert_fill(outlined, "secondary_press", 0)
    ui_kit.set_emphasis(app, outlined, True)
    assert_fill(outlined, "primary_press", 0)
    outlined.configure(state="disabled")
    assert outlined.press_job is None
    assert_fill(outlined, "primary", 0)
    pointer_event(label(outlined), "<ButtonPress-1>")
    outlined.invoke()
    assert activations == ["save", "cancel"]
    outlined.configure(state="normal", text="")
    outlined.configure(text="Cancel")
    app.update_idletasks()
    pointer_event(label(outlined), "<ButtonPress-1>")
    assert_fill(outlined, "primary_press", 0)
    assert activations == ["save", "cancel", "cancel"]
    outlined.pack_forget()
    app.update()
    assert outlined.press_job is None and not outlined.pointer_inside

    pointer_event(label(primary), "<Enter>")
    pointer_event(label(primary), "<ButtonPress-1>")
    panel.place_forget()
    app.update()
    wait_pixels(app)
    assert primary.press_job is None and not primary.pointer_inside
    panel.place(relx=0.5, rely=0.5, anchor="center")
    app.update()
    assert_fill(primary, "primary", 0)

    pointer_event(label(danger), "<Enter>")
    assert_fill(danger, "danger_hover", 0)
    pointer_event(label(danger), "<ButtonPress-1>")
    assert_fill(danger, "danger_press", 0)
    assert activations[-1] == "delete" and activations.count("delete") == 1
    pointer_event(label(danger), "<Leave>", outside=True)
    assert danger.press_job is None
    assert_fill(danger, "danger", 0)
    # Programmatic activation keeps its original return value and skips pointer feedback.
    danger.configure(command=lambda: "confirmed")
    assert danger.invoke() == "confirmed" and danger.press_job is None

    app.toggle_sidebar()
    app.update()
    nav = app.nav_buttons[1]  # Image-only while collapsed.
    navigate_to = app.navigate

    def navigate_from_press(name):
        assert_fill(nav, "nav_press", 0)
        navigate_to(name)

    with patch.object(app, "navigate", side_effect=navigate_from_press) as navigate:
        pointer_event(label(nav), "<ButtonPress-1>")
        navigate.assert_called_once_with("My Subjects")
    assert_fill(nav, "nav_selected_press", 0)
    wait_pixels(app)
    assert_fill(nav, "nav_selected", 0)
    assert_full_button_fill(nav)
    app.toggle_sidebar()
    app.update()
    assert_full_button_fill(nav)

    danger.press_started(None)
    assert danger.press_job is not None
    danger.destroy()
    assert danger.press_job is None


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        app = Dashboard(Path(directory) / "button-feedback.sqlite3")
        callback_errors = []
        app.report_callback_exception = lambda kind, value, tb: callback_errors.append(value)
        try:
            verify(app)
            assert not callback_errors, callback_errors
        finally:
            app.store.close()
            app.destroy()
    print("PASS: button hover, press, contrast, activation and cancellation", flush=True)
