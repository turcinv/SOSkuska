"""Bounded Statistics/Tutor layout and state probes using disposable data, no live model."""
import argparse
import queue
import sqlite3
import subprocess
import sys
import tempfile
import tkinter
import traceback
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from check_ui_languages import widgets
from preferences import DEFAULTS
from localization import LANGUAGE_CODES
from storage import Store


def report_layout(app,scale):
    canvas=app.scroll._parent_canvas
    def horizontal(items):
        app.update_idletasks()
        for w in items:
            assert w.winfo_rootx()>=canvas.winfo_rootx(),(w,app.translator.language)
            assert w.winfo_rootx()+w.winfo_width()<=canvas.winfo_rootx()+canvas.winfo_width(),(w,app.translator.language,scale)
    def footer(items):
        app.update_idletasks();canvas.yview_moveto(1);app.update_idletasks()
        horizontal(items)
        for w in items:
            assert w.winfo_ismapped()
            assert w.winfo_rooty()>=canvas.winfo_rooty(),(w,scale)
            assert w.winfo_rooty()+w.winfo_height()<=canvas.winfo_rooty()+canvas.winfo_height(),(w,scale)
    app.navigate('Statistics');stats=app.statistics_page;app.update_idletasks()
    subject_picker = stats.subject_picker
    assert stats.report['focus_seconds']==0 and stats.report['practice_accuracy'] is None
    assert [int(c.grid_info()['column']) for c in stats.summary_cards]==[0,0,0]
    subject_name = ('Длинный предмет ' + 'математика ' * 9).strip()
    sid=app.store.create_subject(subject_name)
    app.store.add_session(1500,sid)
    with app.store.db:
        app.store.db.execute("INSERT INTO sessions(day,seconds) VALUES (?,?)",
                             ((date.today() - timedelta(days=1)).isoformat(), 1))
    stats.load();snapshot=stats.report;cards=tuple(stats.summary_cards);bars=tuple(stats.subject_bars)
    assert stats.subject_picker is subject_picker
    with patch.object(app.store,'statistics',side_effect=AssertionError('Geometry queried statistics')):
        app.geometry('1440x900');app.update()
        assert [int(c.grid_info()['column']) for c in stats.summary_cards]==[0,1,2]
        assert stats.report is snapshot and tuple(stats.summary_cards)==cards and tuple(stats.subject_bars)==bars
        app.geometry('1024x700');app.update()
    horizontal([stats.period_picker,stats.refresh_button,stats.subject_picker,*stats.summary_cards,*stats.subject_bars,
                stats.daily_chart,*stats.daily_chart.date_labels])
    picker_label = next(label for label in stats.subject_picker.winfo_children()
                        if isinstance(label, tkinter.Label))
    with patch.object(app.store, 'statistics', side_effect=AssertionError('Subject metric queried statistics')):
        for metric in ('Practice accuracy', 'Saved focus time'):
            stats.subject_picker.selected(app.translator.text(metric))
            app.update_idletasks()
            assert picker_label.winfo_reqwidth() <= picker_label.winfo_width()
    tiny_bar, = stats.daily_chart.columns[-2].winfo_children()
    full_bar, = stats.daily_chart.columns[-1].winfo_children()
    assert tiny_bar.winfo_ismapped() and 0 < tiny_bar.winfo_height() < full_bar.winfo_height()
    assert not stats.daily_chart.columns[-3].winfo_children()
    for label in widgets(stats.body):
        if isinstance(label,ctk.CTkLabel) and label not in stats.daily_chart.date_labels:
            assert label.cget('justify')=='left' and 0<label.cget('wraplength')<=label.master.winfo_width()/scale-30
    with patch.object(app.store,'statistics',side_effect=sqlite3.OperationalError('locked')):
        stats.load()
    assert stats.report is snapshot and tuple(stats.summary_cards)==cards
    assert app.translator.text('Could not refresh statistics. Previous report, if any, is unchanged. Press Refresh to retry.')==stats.status.cget('text')
    stats.load();assert stats.report['focus_seconds']==1501

    saved=app.store.begin_tutor_turn(None,'http://127.0.0.1:11434','study-model:latest','Длинная история '+ 'вопрос '*30,'Russian')
    code = '    ' + 'print("Длинная строка")' * 12 + '\n'
    answer='Подробный ответ для проверки чтения. '*100 + '\n~~~python\n' + code + '~~~'
    revision = app.store.finish_tutor_turn(saved['id'],saved['turn_id'],answer,'completed',expected_revision=saved['revision'])
    followup = app.store.begin_tutor_turn(saved['id'], 'http://127.0.0.1:11434',
                                         'study-model:latest', 'Follow-up?', 'Russian',
                                         expected_revision=revision)
    app.store.finish_tutor_turn(saved['id'], followup['turn_id'], 'Plain continuation.', 'completed',
                                expected_revision=followup['revision'])
    app.navigate('AI Tutor');page=app.tutor_page;app.update_idletasks()
    assert not page.connection_settings.winfo_manager()
    horizontal([page.connection_toggle, page.connection_destination, page.review_button])
    page.connection_toggle.invoke()
    horizontal([page.endpoint,page.connect_button,page.model_menu,page.language_menu,page.history_menu,page.open_button,page.history_refresh_button,page.delete_button,page.history_previous,page.history_next,*page.quick_buttons])
    assert page.task is None and page.connected_endpoint is None
    font = page.model_menu.cget('font')
    instruction = app.translator.text('Connect to load models')
    for size, panel_column in (('1024x700', 0), ('1440x900', 1)):
        app.geometry(size);app.update()
        assert int(page.setup.grid_info()['column']) == panel_column
        width = app.scroll.logical_pixels(page.model_menu.winfo_width())
        assert font.measure(instruction) + 45 <= width, (instruction, width)
    assert int(page.conversation.grid_info()['row']) == int(page.setup.grid_info()['row'])
    page.open_button.invoke();app.update_idletasks()
    assert page.conversation_id==saved['id'] and answer in page.transcript.get('1.0','end-1c')
    assert 'Plain continuation.' in page.transcript.get('1.0','end-1c')
    assert page.transcript.get(*page.transcript.tag_ranges('code_text')) == code
    assert page.transcript.tag_cget('code_text', 'font')
    assert page.task is None and page.connected_endpoint is None and page.model.get()=='study-model:latest'
    draft='Следующий вопрос — '+ 'сохранить черновик '*120
    page.prompt.insert('1.0',draft)
    transcript=page.transcript;prompt=page.prompt;turns=page.turns;history=page.history_choice.get()
    app.geometry('1024x700');app.update()
    class BusyTask:
        kind = 'chat'

        def __init__(self):self.events=queue.Queue();self.cancelled=False
        def cancel(self):self.cancelled=True
    task=BusyTask();page.task=task;page.controls()
    assert page.stop_button.cget('state')=='normal' and page.send_button.cget('state')=='disabled'
    with patch.object(app.store,'tutor_conversations',side_effect=AssertionError('Resize read history')):
        app.geometry('1440x900');app.update()
        assert int(page.setup.grid_info()['column']) == 1
        app.geometry('1024x700');app.update()
        assert int(page.setup.grid_info()['column']) == 0
    assert page.task is task and page.transcript is transcript and page.prompt is prompt and page.turns is turns
    assert page.history_choice.get()==history and page.prompt.get('1.0','end-1c')==draft
    assert page.stop_button.cget('state')=='normal'
    footer([page.send_button,page.stop_button,page.clear_button,page.feedback])
    app.navigate('Statistics');app.update_idletasks();canvas.yview_moveto(.4);app.update_idletasks();scroll=canvas.yview()
    task.events.put(('text','HIDDEN_STREAM_TEXT'))
    page.after_cancel(page.poll_job);page.poll();app.update_idletasks()
    assert 'HIDDEN_STREAM_TEXT' in transcript.get('1.0','end-1c')
    assert canvas.yview()==scroll and page.prompt.get('1.0','end-1c')==draft
    page.stop();assert task.cancelled
    page.task=None;page.controls();app.navigate('AI Tutor');app.update_idletasks()
    assert page.prompt.get('1.0','end-1c')==draft and page.conversation_id==saved['id']
    page.unsaved_reply=True;page.controls();page.discard_unsaved();app.update_idletasks()
    assert page.pending_discard and page.feedback.cget('text')==page.status.cget('text')
    assert page.feedback.cget('text')==app.translator.text('Copy the unsaved reply first. Click Confirm discard to clear it; saved history (possibly unfinished) is kept.')
    footer([page.retry_button,page.discard_button,page.recover_button,page.feedback])
    page.unsaved_reply=False;page.pending_discard=False;page.controls()
    assert app.store.tutor_conversation(saved['id'])['turns'][0]['answer']==answer

    topic = app.store.create_topic(sid, 'Последовательность ' + 'сложных вопросов ' * 4)
    name = app.store.topic(topic)['name']
    app.store.create_question(sid, 'Question?', ['A', 'B', 'C', 'D'], 0, topic_id=topic)
    attempt = app.store.start_practice(sid, 1)
    app.store.save_practice_answer(attempt, 0, 1)
    app.store.complete_practice(attempt)
    app.navigate('Statistics')
    with patch.object(app.store, 'statistics', side_effect=AssertionError('Subject metric queried statistics')):
        stats.subject_picker.selected(app.translator.text('Practice accuracy'))
        assert [bar.get() for bar in stats.subject_bars] == [0]
        horizontal([stats.subject_picker, *stats.subject_bars])
        assert any(isinstance(label, ctk.CTkLabel) and label.cget('text') == subject_name
                   for label in widgets(stats.subject_rows))
    stats.map_button.invoke()
    graph = stats.knowledge_map
    result, = stats.report['practice_by_topic']
    graph.update_report((dict(result, correct=199),))
    key = sid, result['subject_name'], name
    branch, _, node, _ = graph.nodes[key]
    with patch.object(app.store, 'statistics', side_effect=AssertionError('Graph interaction queried statistics')):
        node.invoke()
        assert graph.selection == key
        details = graph.detail
        actions = [item for item in details.winfo_children() if isinstance(item, ctk.CTkButton)]
        # A long name wraps; its lines share the left edge with the status mark.
        assert '\n' in node.cget('text') and [str(child.cget('justify')) for child in node.winfo_children()
                                              if isinstance(child, tkinter.Label)] == ['left']
        assert len(actions) == 4 and '99' in node.cget('text') and '100%' not in node.cget('text')
        for size in ('1440x900', '1024x700'):
            app.geometry(size)
            app.update()
            horizontal([graph.mistakes_checkbox, branch.subject, node, branch.links[0][1], details, *actions])
            assert graph.detail is details
        branch.subject.invoke()
        try:
            ctk.set_widget_scaling(scale * 1.1)
            app.update_idletasks()
            assert all(not widget.winfo_manager() for link in branch.links for widget in link)
        finally:
            ctk.set_widget_scaling(scale)
        branch.subject.invoke()
        assert node.winfo_manager()

        names = [name, 'Электроэнцефалография' * 3, *(f'Topic {index}' for index in range(3, 13))]
        graph.update_report([dict(result, topic_name=topic_name) for topic_name in names])
        nodes = [graph.nodes[(*key[:2], topic_name)][2] for topic_name in names]
        # A name without spaces must not push the status mark onto a line of its own.
        assert len(nodes[1].cget('text').split('\n')[0]) > 5, nodes[1].cget('text')
        # Closing the first topic's card must not move the third topic, at any scale.
        nodes[0].invoke()
        app.scroll.scroll_to_widget(nodes[2])
        app.update_idletasks()
        before = nodes[2].winfo_rooty()
        assert graph.detail.winfo_rooty() < before
        nodes[2].invoke()
        app.update_idletasks()
        assert abs(nodes[2].winfo_rooty() - before) <= 2, (nodes[2].winfo_rooty(), before)


def check(path, language, scale):
    store=Store(path)
    try:
        store.save_preferences(dict(DEFAULTS,ui_language=language),expected_revision=0)
    finally:
        store.close()
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)
    errors=[]
    with patch('socket.create_connection',side_effect=AssertionError('Unexpected network')):
        app=Dashboard(path)
        def run():
            try:
                app.geometry('1024x700');app.update()
                report_layout(app,scale)
                app.close()
            except Exception as exc:
                errors.append(repr(exc));traceback.print_exc();app.destroy()
        app.report_callback_exception=lambda kind,value,tb:(errors.append(repr(value)),traceback.print_exception(kind,value,tb),app.destroy())
        app.after(500,run)
        app.after(15000,lambda:(errors.append('Report/Tutor check timed out'),app.destroy()))
        try:
            app.mainloop()
        finally:
            app.store.close()
    assert not errors,errors


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language');parser.add_argument('--data',type=Path)
    parser.add_argument('--scale',type=float,choices=(1.0,1.5),default=1.0)
    args=parser.parse_args()
    if args.language:
        check(args.data,args.language,args.scale)
    else:
        with tempfile.TemporaryDirectory() as folder:
            for language in LANGUAGE_CODES:
                for scale in (1.0,1.5):
                    subprocess.run([sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),
                        '--language',language,'--data',str(Path(folder)/(language+str(scale)+'.db')),
                        '--scale',str(scale)],check=True,timeout=20)
        print('PASS: four-language Statistics/Tutor at 100/150 percent, report retry, geometry without reads, model instruction, offline history, busy controls, hidden stream, draft retention and recovery feedback',flush=True)
