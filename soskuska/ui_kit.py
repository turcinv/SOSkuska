"""Shared page building blocks: header cards, section cards, fields, buttons and highlights.

Widget construction and color changes only (Tk main thread); no reads, writes or global bindings.
Colours come from the paired Light/Dark roles in theme.py, so appearance changes
apply to these widgets like any other.
"""
import tkinter
from types import SimpleNamespace

import customtkinter as ctk

from localization_widgets import LocalizedOptionMenu
from panel_layout import wrap_labels
from studio_widgets import header_icon
from theme import COLORS as C

TITLE_SIZE = 28
STATUS_SIZE = 13
SECTION_SIZE = 18
INSET = 18
PAGE_INSET = 28
PAGE_GAP = 16
FIELD_HEIGHT = 38
HIGHLIGHT_STEP_MS = 90


def mount_page(page):
    page.grid(row=0, column=0, sticky='ew', padx=PAGE_INSET, pady=PAGE_INSET)


def title_row(app, card, title, icon, *, size=TITLE_SIZE):
    row = app.frame(card)
    row.grid(row=0, column=0, sticky='ew', padx=INSET, pady=(16, 6))
    row.grid_columnconfigure(1, weight=1)
    badge = ctk.CTkLabel(row, text='', image=header_icon(icon), width=36, height=36,
                         corner_radius=10, fg_color=C['selected'], text_color=C['text'])
    badge.grid(row=0, column=0, sticky='nw', padx=(0, 12))
    text = app.frame(row)
    text.grid(row=0, column=1, sticky='ew')
    text.grid_columnconfigure(0, weight=1)
    label = app.label(text, title, size, bold=True)
    label.grid(row=0, column=0, sticky='ew')
    wrap_labels(text, app, inset=0)
    return label


def page_header(app, parent, title, status='', *, icon, row=0, pady=(0, PAGE_GAP)):
    """A page's header card: title (row 0), status line (row 1), free rows from 2.

    Pages add their own controls at rows >= 2 (usually `actions` from
    header_actions). Title and status wrap to the card width.
    """
    card = app.frame(parent, card=True)
    card.grid(row=row, column=0, sticky='ew', pady=pady)
    card.grid_columnconfigure(0, weight=1)
    title_label = title_row(app, card, title, icon)
    status_label = app.label(card, status, STATUS_SIZE, 'secondary')
    status_label.grid(row=1, column=0, sticky='ew', padx=INSET, pady=(0, 16))
    wrap_labels(card, app)
    return SimpleNamespace(card=card, title=title_label, status=status_label)


def header_actions(app, header, *, row=2):
    """A left-aligned action row inside a header card; the card ends below it."""
    header.status.grid_configure(pady=(0, 12))  # The action row adds the bottom inset.
    actions = app.frame(header.card)
    actions.grid(row=row, column=0, sticky='w', padx=INSET, pady=(0, 16))
    return actions


def section_card(app, parent, title, *, size=SECTION_SIZE):
    """A card with a bold section title in row 0; content goes in rows >= 1."""
    card = app.frame(parent, card=True)
    card.grid_columnconfigure(0, weight=1)
    label = app.label(card, title, size, bold=True)
    label.grid(row=0, column=0, sticky='w', padx=INSET, pady=(16, 12))
    return card


def entry(app, parent, *, placeholder=None, **kwargs):
    if placeholder is not None:
        kwargs['placeholder_text'] = placeholder
    return ctk.CTkEntry(parent, height=FIELD_HEIGHT, font=app.font(),
                        placeholder_text_color=C['secondary'], **kwargs)


def textbox(app, parent, height, **kwargs):
    """Multi-line editor; always bordered so it reads as a field in both modes."""
    kwargs.setdefault('wrap', 'word')
    return ctk.CTkTextbox(parent, height=height, font=app.font(),
                          border_width=1, border_color=C['border'], **kwargs)


def option_menu(app, parent, variable, values, **kwargs):
    kwargs.setdefault('height', FIELD_HEIGHT)
    kwargs.setdefault('font', app.font())
    kwargs.setdefault('text_color', C['text'])  # Readable on the raised fill in both modes.
    return LocalizedOptionMenu(parent, owner=app, variable=variable, values=values,
                               dynamic_resizing=False, fg_color=C['raised'],
                               button_color=C['border'], button_hover_color=C['selected'], **kwargs)


def search_entry(app, parent, variable=None, **kwargs):
    """Rounded search field. CTkEntry hides placeholders with a textvariable, so label it.

    Pass no variable for entries that are rebuilt repeatedly: CTk 5.2.2 keeps traces
    of destroyed entries on a shared StringVar (see docs/agents/STUDY.md).
    """
    if variable is not None:
        kwargs['textvariable'] = variable
    return ctk.CTkEntry(parent, height=FIELD_HEIGHT, corner_radius=18,
                        fg_color=C['card'], border_width=1, border_color=C['outline'],
                        text_color=C['text'], placeholder_text_color=C['secondary'],
                        font=app.font(13), **kwargs)


def set_emphasis(app, button, primary):
    """Switch a Dashboard.button between the filled main-action and outlined styles."""
    button.configure(font=app.font(14, primary),
                     fg_color=C['primary'] if primary else C['raised'],
                     hover_color=C['primary_hover'] if primary else C['secondary_hover'],
                     press_color=C['primary_press'] if primary else C['secondary_press'],
                     text_color=C['on_primary'] if primary else C['text'],
                     text_color_disabled=C['disabled_on_primary'] if primary else C['secondary'],
                     border_width=0 if primary else 1)


def highlight_steps(rest):
    """Colors for Highlight on a frame that rests on the fill `rest`.

    The outline carries the highlight; the fills differ too little to be noticed alone.
    In the last step it matches the fill, so it disappears at rest.
    """
    return (dict(fg_color=C['secondary_hover'], border_color=C['outline']),
            dict(fg_color=C['selected'], border_color=C['focus_track']),
            dict(fg_color=rest, border_color=rest))


class Highlight:
    """Draw attention to new content by stepping a widget's colors down to their resting values.

    Colors only: the content is complete and usable from the first step, and nothing is
    laid out again. The owner must call cancel() before it destroys the widget.
    """

    def __init__(self, app):
        self.app = app
        self.job = None

    def start(self, widget, steps):
        self.cancel()
        widget.configure(**steps[0])
        # Count from idle, so slow layout of the new content cannot use up the first step.
        self.job = self.app.after_idle(self._schedule, widget, steps, 1)

    def _schedule(self, widget, steps, index):
        self.job = self.app.after(HIGHLIGHT_STEP_MS, self._paint, widget, steps, index)

    def _paint(self, widget, steps, index):
        self.job = None
        widget.configure(**steps[index])
        if index + 1 < len(steps):
            self._schedule(widget, steps, index + 1)

    def cancel(self):
        if self.job is not None:
            self.app.after_cancel(self.job)
            self.job = None


def left_align_lines(button):
    """Align every line of a multi-line button; CTkButton's anchor only places the text as a block."""
    for child in button.winfo_children():
        if isinstance(child, tkinter.Label):
            child.configure(justify='left')


def danger_button(app, parent, text, command, **kwargs):
    """Final confirmation of a destructive action (delete, restore)."""
    button = app.button(parent, text, command, **kwargs)
    button.configure(fg_color=C['danger'], hover_color=C['danger_hover'], press_color=C['danger_press'],
                     text_color=C['on_primary'], text_color_disabled=C['disabled_on_primary'], border_width=0)
    return button
