"""Verify the quiet view against the real focus timer and a disposable store."""
import sqlite3
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from app import Dashboard
from focus_room import BREAK_SECONDS, CELEBRATION_STEP


def check(app):
    app.geometry('1024x700')
    app.update()  # Let the window manager apply the requested size before measuring.
    assert app.focus_room is None
    app.query.set('Keep the Dashboard search')
    app.focus_room_button.invoke()
    app.update_idletasks()
    room = app.focus_room
    assert room.winfo_ismapped() and not app.content.winfo_ismapped()
    assert room.phase == 'ready' and room.clock.time_label.cget('text') == '15:00'
    assert room.status.cget('text') == 'Mochi suggests adding a subject for your first focus session.'
    assert room.start.winfo_rootx() + room.start.winfo_width() <= app.winfo_rootx() + app.winfo_width(), (
        app.winfo_geometry(), app.winfo_rootx(), room.winfo_geometry(), room.winfo_rootx(),
        room.start.winfo_geometry(), room.start.winfo_rootx())
    app.focus_search()
    app.clear_search()  # Escape exits the room without changing the hidden search.
    assert app.query.get() == 'Keep the Dashboard search'
    assert not app.focus_room_visible() and app.content.winfo_manager()
    app.query.set('')

    subject = app.store.create_subject('Focus room demo')
    app.refresh_data()
    app.open_focus_room()
    with patch.object(app.store, 'start_focus_checkpoint', side_effect=sqlite3.OperationalError('busy')):
        room.start.invoke()
    assert not app.session_open and room.start_notice.winfo_manager()
    assert 'Could not access saved focus' in room.start_notice.cget('text')
    room.start.invoke()
    checkpoint = app.focus_run_id
    assert room.phase == 'active' and checkpoint is not None
    assert not room.start_notice.winfo_manager()
    assert room.status.cget('text') == 'Mochi is studying with you. Give this task your full attention.'
    with patch.object(app, 'elapsed', return_value=app.focus_target - 15):
        room.render()
        assert room.status.cget('text') == 'Almost there! Mochi suggests noting where to pick up next time.'
    app.running_since -= 30
    room.pause.invoke()
    assert room.phase == 'paused' and app.running_since is None
    assert room.status.cget('text') == 'Mochi is here when you’re ready. Resume anytime, or finish to save your time.'
    assert room.clock.percent > 0
    app.navigate('Statistics')
    assert not app.focus_room_visible() and app.focus_run_id == checkpoint
    app.navigate('Dashboard')
    app.open_focus_room()
    assert room.phase == 'paused'
    room.pause.invoke()
    assert room.phase == 'active' and app.running_since is not None

    with patch.object(app.store, 'add_session', side_effect=sqlite3.OperationalError('busy')):
        room.finish.invoke()
    assert room.phase == 'failed' and app.session_open
    assert 'Press Finish' in room.status.cget('text')
    assert room.celebration_started is None
    assert room.pause.cget('state') == 'disabled' and room.break_until is None
    with patch.object(app, 'schedule_focus_reveal') as reveal:
        app.show_focus_retry()
        reveal.assert_called_once_with(room.finish, idle=True)
    with patch('focus_room.time', wraps=time) as clock:
        clock.monotonic.return_value = time.monotonic()
        room.finish.invoke()
        assert room.avatar.cget('image') is room.celebration_frames[0]
    room.finish_focus()  # A repeat callback cannot save again.
    assert room.phase == 'saved' and len(app.store.recent_sessions()) == 1
    assert app.store.recent_sessions()[0]['subject_id'] == subject

    room.start.invoke()
    assert room.celebration_started is None
    target = app.focus_target
    app.running_since -= target + 1
    with patch.object(app, 'after'), patch('focus_room.time', wraps=time) as clock:
        # Adding 300 to this clock value rounds the difference slightly above 300.
        clock.monotonic.return_value = 65535.00000000002
        app.tick()
        assert room.break_until == clock.monotonic.return_value + BREAK_SECONDS
    assert room.phase == 'break' and not app.session_open
    assert room.clock.time_label.cget('text') == '05:00'
    assert room.avatar.cget('image') is room.celebration_frames[0]
    assert app.store.pending_focus() is None
    assert app.store.recent_sessions()[0]['seconds'] == target
    with patch('focus_room.time', wraps=time) as clock:
        started = room.celebration_started
        clock.monotonic.return_value = started + CELEBRATION_STEP * 1.5
        room.render()
        assert room.avatar.cget('image') is room.celebration_frames[1]
        clock.monotonic.return_value = started + CELEBRATION_STEP * 5
        room.render()
        assert room.phase == 'break' and room.celebration_started is None
        assert room.avatar.cget('image') is room.mochi_images['sleeping']
        assert room.status.cget('text') == 'Mochi is resting too. Take a moment to stretch or look away from the screen.'
    room.break_until = time.monotonic() - 1
    room.render()
    assert room.phase == 'saved' and app.store.pending_focus() is None
    assert len(app.store.recent_sessions()) == 2  # A break never saves study minutes.

    room.start.invoke()
    app.running_since -= target + 1
    with patch.object(app, 'after'):
        app.tick()
    assert room.phase == 'break'
    room.skip.invoke()
    assert room.phase == 'saved' and room.break_until is None and room.celebration_started is None
    assert room.avatar.cget('image') is room.mochi_images['success']
    assert len(app.store.recent_sessions()) == 3

    room.start.invoke()
    app.running_since -= target + 1
    with patch.object(app, 'after'):
        app.tick()
    assert room.celebration_started is not None
    app.navigate('Statistics')
    assert room.celebration_started is None and room.break_until is None
    app.navigate('Dashboard')
    app.open_focus_room()
    assert room.phase == 'ready' and room.avatar.cget('image') is room.mochi_images['waiting']

    app.navigate('Settings')
    settings = app.settings_page
    settings.mochi_checkbox.deselect()
    assert settings.dirty() and app.preferences['mochi_animations'] == 1
    app.navigate('Dashboard')
    app.navigate('Settings')
    assert settings.mochi_animations.get() == 0
    settings.save_button.invoke()
    assert not settings.dirty()
    assert app.preferences['mochi_animations'] == app.store.preferences()['mochi_animations'] == 0
    app.navigate('Dashboard')
    app.open_focus_room()
    room.start.invoke()
    app.running_since -= target + 1
    with patch.object(app, 'after'):
        app.tick()
    assert room.phase == 'break' and room.celebration_started is None
    assert room.avatar.cget('image') is room.mochi_images['sleeping']
    room.skip.invoke()
    assert room.avatar.cget('image') is room.mochi_images['success']
    assert len(app.store.recent_sessions()) == 5

    app.navigate('Settings')
    settings.mochi_checkbox.select()
    settings.save_button.invoke()
    app.navigate('Dashboard')
    app.open_focus_room()
    room.start.invoke()
    app.running_since -= target + 1
    with patch.object(app, 'after'):
        app.tick()
    assert room.phase == 'break' and room.celebration_started is not None


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        workspace = Dashboard(Path(temp) / 'focus.sqlite3')
        try:
            check(workspace)
        finally:
            workspace.close()
    print('PASS: Focus Room shares the saved session, surfaces errors, and keeps breaks out of study history.')
