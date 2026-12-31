"""Color-only hover and press feedback for the standard study controls."""

import tkinter as tk

import customtkinter as ctk


PRESS_FEEDBACK_MS = 90


class FeedbackButton(ctk.CTkButton):
    def __init__(self, master, *, fg_color, hover_color, press_color, hover=True, **kwargs):
        self.rest_color = fg_color
        self.hover_tint = hover_color
        self.press_tint = press_color
        self.feedback_enabled = hover
        self.pointer_inside = False
        self.press_job = None
        super().__init__(master, fg_color=fg_color, hover=False, **kwargs)
        # Use the button's own Tk binding tag on its drawing and label widgets.
        # Feedback runs before the existing click handler, which still owns activation.
        tk.Misc.bind(self, "<Enter>", self.pointer_entered)
        tk.Misc.bind(self, "<Leave>", self.pointer_left)
        tk.Misc.bind(self, "<Button-1>", self.press_started)
        tk.Misc.bind(self, "<Unmap>", self.unmapped)
        self.bind_feedback_children()

    def bind_feedback_children(self):
        tag = str(self)
        for child in self.winfo_children():
            tags = child.bindtags()
            if tag not in tags:
                child.bindtags((tag, *tags))

    def configure(self, require_redraw=False, **kwargs):
        children_changed = "text" in kwargs or "image" in kwargs
        style_changed = any(key in kwargs for key in ("fg_color", "hover_color", "press_color", "hover", "state"))
        self.rest_color = kwargs.pop("fg_color", self.rest_color)
        self.hover_tint = kwargs.pop("hover_color", self.hover_tint)
        self.press_tint = kwargs.pop("press_color", self.press_tint)
        self.feedback_enabled = kwargs.pop("hover", self.feedback_enabled)
        super().configure(require_redraw=require_redraw, **kwargs)
        if style_changed:
            if not self.feedback_enabled or self.cget("state") != "normal":
                self.cancel_press()
            self.paint_feedback()
        if children_changed:
            self.bind_feedback_children()

    def cget(self, name):
        # Report the configured style while the displayed fill changes temporarily.
        if name == "fg_color":
            return self.rest_color
        if name == "hover_color":
            return self.hover_tint
        if name == "hover":
            return self.feedback_enabled
        return super().cget(name)

    def paint_feedback(self):
        color = self.rest_color
        if self.feedback_enabled and self.cget("state") == "normal":
            if self.press_job is not None:
                color = self.press_tint
            elif self.pointer_inside:
                color = self.hover_tint or self.rest_color
        if super().cget("fg_color") != color:
            super().configure(fg_color=color)

    def pointer_entered(self, _event):
        self.pointer_inside = True
        self.paint_feedback()

    def pointer_left(self, event):
        target = self.winfo_containing(event.x_root, event.y_root)
        while target is not None:
            if target is self:
                return  # Moving between a label and canvas is still inside the button.
            target = target.master
        self.reset_feedback()

    def press_started(self, _event):
        if not self.feedback_enabled or self.cget("state") != "normal" or self.cget("command") is None:
            return
        self.cancel_press()
        self.press_job = self.after(PRESS_FEEDBACK_MS, self.press_finished)
        self.paint_feedback()

    def press_finished(self):
        self.press_job = None
        # A parent page can be hidden without unmapping this button directly.
        if not self.winfo_viewable():
            self.pointer_inside = False
        self.paint_feedback()

    def cancel_press(self):
        if self.press_job is not None:
            self.after_cancel(self.press_job)
            self.press_job = None

    def reset_feedback(self):
        self.pointer_inside = False
        self.cancel_press()
        self.paint_feedback()

    def unmapped(self, event):
        if event.widget is self:
            self.reset_feedback()

    def destroy(self):
        self.cancel_press()
        super().destroy()
