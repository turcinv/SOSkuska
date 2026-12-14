"""Verify the quiet view against the real focus timer and a disposable store."""
import sqlite3
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from app import Dashboard
from focus_room import BREAK_SECONDS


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
    app.running_since -= 30
    room.pause.invoke()
    assert room.phase == 'paused' and app.running_since is None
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
    assert room.pause.cget('state') == 'disabled' and room.break_until is None
    with patch.object(app, 'schedule_focus_reveal') as reveal:
        app.show_focus_retry()
        reveal.assert_called_once_with(room.finish, idle=True)
    room.finish.invoke()
    room.finish_focus()  # A repeat callback cannot save again.
    assert room.phase == 'saved' and len(app.store.recent_sessions()) == 1
    assert app.store.recent_sessions()[0]['subject_id'] == subject

    room.start.invoke()
    target = app.focus_target
    app.running_since -= target + 1
    with patch.object(app, 'after'), patch('focus_room.time', wraps=time) as clock:
        clock.monotonic.return_value = time.monotonic()
        app.tick()
    assert room.phase == 'break' and not app.session_open
    assert 0 < room.break_until - time.monotonic() <= BREAK_SECONDS
    assert room.clock.time_label.cget('text') == '05:00'
    assert app.store.pending_focus() is None
    assert app.store.recent_sessions()[0]['seconds'] == target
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
    assert room.phase == 'saved' and room.break_until is None
    assert len(app.store.recent_sessions()) == 3


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        workspace = Dashboard(Path(temp) / 'focus.sqlite3')
        try:
            check(workspace)
        finally:
            workspace.close()
    print('PASS: Focus Room shares the saved session, surfaces errors, and keeps breaks out of study history.')
