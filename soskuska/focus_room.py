"""Quiet view of the existing focus session, with a window-local break."""
import math
import time

import customtkinter as ctk

from localization import tr
from panel_layout import wrap_labels
from studio_widgets import FocusClock
from theme import COLORS as C
from tutor_visuals import mochi_image
import ui_kit

BREAK_SECONDS = 5 * 60
CELEBRATION_STEP = 0.35
# Clock caption, Mochi artwork, and companion message for each visible phase.
STATES = {
    'ready': ('Focus session', 'waiting', 'Mochi suggests picking one task before you start.'),
    'active': ('Focus', 'studying', 'Mochi is studying with you. Give this task your full attention.'),
    'paused': ('Paused', 'resting', 'Mochi is here when you’re ready. Resume anytime, or finish to save your time.'),
    'failed': ('Paused', 'waiting', ''),
    'saved': ('Focus session', 'success', 'Mochi celebrates your saved session'),
    'break': ('Break', 'sleeping', 'Mochi is resting too. Take a moment to stretch or look away from the screen.'),
    'recovery': ('Focus session', 'waiting', 'Check the Dashboard for your saved session.'),
}


class FocusRoom(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app.scroll, fg_color=C['focus_bg'], corner_radius=24)
        self.app = app
        self.break_until = None
        self.saved = False
        self.celebration_started = None
        self.celebration_frames = ()
        self.phase = None
        self.clock_values = None
        self.subjects = ()
        self.grid_columnconfigure(0, weight=1)
        app.button(self, tr(app, 'Back to Dashboard'), app.close_focus_room).grid(
            row=0, column=0, sticky='w', padx=20, pady=(16, 8))
        app.label(self, tr(app, 'Focus Room'), 28, 'focus_text', bold=True).grid(
            row=1, column=0, sticky='w', padx=20)
        visual = app.frame(self)
        # Keep the controls above the clock so they remain in reach at high DPI.
        visual.grid(row=7, column=0, pady=(4, 12))
        self.clock = FocusClock(visual, app)
        self.clock.grid(row=0, column=0)
        self.mochi_images = {state: mochi_image(state)
                             for state in ('waiting', 'studying', 'resting', 'success', 'sleeping')}
        self.avatar = ctk.CTkLabel(visual, text='', text_color=C['focus_text'])
        self.avatar.grid(row=0, column=1, padx=(8, 0))
        self.status = app.label(self, '', 14, 'focus_text', justify='left')
        self.status.grid(row=6, column=0, sticky='ew', padx=20, pady=(4, 6))
        self.subject = app.label(self, '', 13, 'focus_secondary')
        self.subject.grid(row=2, column=0, sticky='ew', padx=20, pady=(8, 2))
        self.picker = ui_kit.option_menu(app, self, app.subject_selection, [],
                                         translate_values=False, empty_text='Add a subject first',
                                         command=app.select_subject)
        self.picker.grid(row=3, column=0, sticky='ew', padx=20, pady=(0, 12))
        controls = app.frame(self)
        controls.grid(row=4, column=0, sticky='w', padx=20, pady=(4, 8))
        self.start = app.button(controls, '', self.start_focus, primary=True)
        self.start.grid(row=0, column=0)
        self.pause = app.button(controls, '', self.pause_focus)
        self.pause.grid(row=0, column=0, padx=(0, 8))
        self.finish = app.button(controls, tr(app, 'Finish'), self.finish_focus, primary=True)
        self.finish.grid(row=0, column=1)
        self.skip = app.button(controls, tr(app, 'Skip break'), self.skip_break)
        self.skip.grid(row=0, column=0)
        self.start_notice = app.label(self, '', 13, 'warning')
        self.start_notice.grid(row=5, column=0, sticky='ew', padx=20, pady=(0, 6))
        self.start_notice.grid_remove()
        wrap_labels(self, app, inset=40)

    def hide(self):
        self.break_until = None
        self.saved = False
        self.celebration_started = None
        self.start_notice.grid_remove()
        self.grid_remove()

    def start_focus(self):
        if self.app.focus_room_visible() and self.phase in ('ready', 'saved'):
            self.start_notice.grid_remove()
            self.app.start_focus()

    def show_start_error(self, message):
        self.render()
        self.start_notice.configure(text=message)
        self.start_notice.grid()
        self.app.scroll.reveal_if_outside(self.start_notice)

    def pause_focus(self):
        if self.app.focus_room_visible() and self.phase in ('active', 'paused'):
            self.app.pause_focus()

    def finish_focus(self):
        if self.app.focus_room_visible() and self.app.session_open:
            self.app.finish_focus()

    def skip_break(self):
        if self.app.focus_room_visible() and self.phase == 'break':
            self.break_until = None
            self.celebration_started = None
            self.render()

    def session_saved(self, elapsed, target):
        self.saved = bool(elapsed)
        now = time.monotonic()
        self.celebration_started = None
        if self.saved and self.app.preferences['mochi_animations']:
            if not self.celebration_frames:
                self.celebration_frames = tuple(mochi_image('success', sparkle=size) for size in (5, 9, 12, 6))
            self.celebration_started = now
        if elapsed >= target:
            self.break_until = now + BREAK_SECONDS
        self.render()

    def render_mochi(self, phase, artwork, message, now):
        image = self.mochi_images[artwork]
        # Use the room's existing refresh and elapsed time so a delayed tick
        # skips old frames and cannot extend the break or replay the animation.
        if self.celebration_started is not None:
            frame = int((now - self.celebration_started) / CELEBRATION_STEP)
            if (self.app.preferences['mochi_animations'] and phase in ('saved', 'break')
                    and frame < len(self.celebration_frames)):
                image = self.celebration_frames[frame]
                message = 'Mochi celebrates your saved session'
            else:
                self.celebration_started = None
        text = self.app.focus_retry_label.cget('text') if phase == 'failed' else tr(self.app, message)
        if self.avatar.cget('image') is not image:
            self.avatar.configure(image=image)
        if self.status.cget('text') != text:
            self.status.configure(text=text)

    def render(self):
        app = self.app
        if not app.focus_room_visible():
            return
        now = time.monotonic()
        total = app.preferences['focus_minutes'] * 60
        remaining = total
        if app.session_open:
            total = app.focus_target
            remaining = max(0, total - int(app.elapsed()))
            phase = 'failed' if app.session_save_failed else ('active' if app.running_since is not None else 'paused')
        else:
            if self.break_until is not None:
                remaining_break = math.ceil(self.break_until - now)
                if remaining_break <= 0:
                    self.break_until = None
                else:
                    # A rounded monotonic deadline can sit a fraction above the full duration.
                    total, remaining = BREAK_SECONDS, min(BREAK_SECONDS, remaining_break)
            phase = ('break' if self.break_until is not None else
                     'recovery' if app.recovery_panel.winfo_manager() else
                     'saved' if self.saved else 'ready')
        caption, artwork, message = STATES[phase]
        if phase == 'ready' and not app.subject_ids:
            message = 'Mochi suggests adding a subject for your first focus session.'
        elif phase == 'active' and 0 < remaining <= min(60, total // 4):
            message = 'Almost there! Mochi suggests noting where to pick up next time.'
        self.render_mochi(phase, artwork, message, now)
        if phase != self.phase:
            self.phase = phase
            self.start.grid() if phase in ('ready', 'saved') else self.start.grid_remove()
            self.skip.grid() if phase == 'break' else self.skip.grid_remove()
            self.pause.grid() if app.session_open else self.pause.grid_remove()
            self.finish.grid() if app.session_open else self.finish.grid_remove()
            self.pause.configure(text=tr(app, 'Pause' if phase == 'active' else 'Resume'),
                                 state='disabled' if phase == 'failed' else 'normal')
            self.picker.grid() if phase in ('ready', 'saved') else self.picker.grid_remove()
        subjects = tuple(app.subject_ids)
        if self.subjects != subjects:
            self.subjects = subjects
            self.picker.configure(values=list(subjects), state='normal' if subjects else 'disabled')
        self.start.configure(text=app.start_button.cget('text'))
        self.subject.configure(text=app.focus_subject_label.cget('text') if app.session_open else
                               tr(app, 'Choose a subject') if phase in ('ready', 'saved') else '')
        values = (remaining, total, tr(app, caption))
        if self.clock_values != values:
            self.clock.set(*values)
            self.clock_values = values
