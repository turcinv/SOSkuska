"""Real-window local history, offline reopen, persistence errors and close/restart."""
import argparse
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from app import Dashboard
from storage import Store
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from ollama_fixture import FakeOllama


def check(path,reopen=False):
    fixture=None if reopen else FakeOllama()
    app=Dashboard(path);page=app.tutor_page;errors=[];patcher=None;cid=None
    def guarded(callback):
        def run():
            try:callback()
            except Exception as exc:
                errors.append(str(exc));traceback.print_exc();app.destroy()
        return run
    def wait(predicate,callback,remaining=160):
        def poll():
            assert remaining>0,callback.__name__
            if predicate():callback()
            else:wait(predicate,callback,remaining-1)
        app.after(50,guarded(poll))
    def choose(cid):
        page.history_choice.set(next(k for k,v in page.history_rows.items() if v['id']==cid));page.open_button.invoke()
    def assert_deleted(cid):
        try:
            app.store.tutor_conversation(cid)
        except ValueError:
            return
        raise AssertionError(f'Chat {cid} still exists after confirmed deletion')
    def initial():
        nonlocal cid
        app.geometry('1024x700');app.navigate('AI Tutor');app.update()
        if reopen:
            saved=app.store.tutor_conversations();assert len(saved)==2
            completed=next(v for v in saved if v['title']=='First question 日本語')
            choose(completed['id']);assert page.models==[] and page.connected_endpoint is None
            assert page.turns[-1]['status']=='interrupted' and page.turns[-1]['answer']=='Hello '
            assert 'First question 日本語' in page.transcript.get('1.0','end')
            app.store.begin_tutor_turn(completed['id'], page.conversation_endpoint, page.conversation_model,
                                       'Pending elsewhere', 'English', expected_revision=page.conversation_revision)
            page.refresh_history()
            choose(completed['id'])
            page.recover_button.invoke()
            assert page.pending_recover
            chat_cards = page.chat_cards
            assert list(chat_cards.replies) == ['Reply 1 · First question 日本語', 'Reply 2 · Continue']
            assert chat_cards.choice.get() == 'Reply 2 · Continue'
            chat_cards.reply_menu.selected('Reply 1 · First question 日本語')
            chat_cards.draft_button.invoke()
            draft = chat_cards.draft
            assert draft.front.get('1.0', 'end-1c') == 'First question 日本語'
            assert draft.back.get('1.0', 'end-1c') == page.turns[0]['answer']
            assert not page.pending_recover and page.recover_button.cget('state') == 'disabled'
            page.recover_pending()
            assert not page.pending_recover and page.turns[-1]['status'] == 'pending'
            page.toggle_exam()
            draft.cancel()
            assert chat_cards.draft is draft
            page.toggle_exam()
            assert chat_cards.draft is draft
            subject = app.store.create_subject('Offline study')
            deck_id = app.store.create_deck(subject, 'From history')
            draft.refresh()
            draft.deck_menu.selected('From history')
            draft.front.insert('end', ' (edited offline)')
            draft.save_button.invoke()
            stored_card, = app.store.flashcards(deck_id)
            assert chat_cards.draft is None
            assert stored_card['front'] == 'First question 日本語 (edited offline)'
            assert stored_card['back'] == page.turns[0]['answer']
            assert page.connected_endpoint is None and page.models == []
            assert app.store.tutor_conversation(completed['id'])['turns'][-1]['status'] == 'pending'
            pending=next(v for v in saved if v['id']!=completed['id'])
            other_pending=app.store.begin_tutor_turn(None,'http://127.0.0.1:11434','study-model:latest','Another interrupted chat','English')
            for index in range(20):
                app.store.begin_tutor_turn(None,'http://127.0.0.1:11434','study-model:latest',f'Newer chat {index}','English')
            page.refresh_history()
            page.history_next.invoke()
            assert page.history_offset == 20
            choose(pending['id']);assert page.turns[-1]['status']=='pending'
            assert '[pending]' in page.transcript.get('1.0','end-1c')
            assert not chat_cards.winfo_manager()
            recovered_choice = page.history_choice.get()
            page.recover_button.invoke()
            other_choice = next(key for key, row in page.history_rows.items() if row['id'] == other_pending['id'])
            page.history_menu.selected(other_choice)
            page.delete_button.invoke()
            assert page.pending_delete[0] == other_pending['id']
            with patch.object(app.store,'finish_tutor_turn',side_effect=sqlite3.OperationalError('full')):
                page.recover_button.invoke()
            assert page.unsaved_reply
            assert page.pending_delete is None and page.delete_button.cget('text') == 'Delete'
            assert '[pending]' in page.transcript.get('1.0','end-1c')
            assert app.store.tutor_conversation(pending['id'])['turns'][-1]['status']=='pending'
            assert page.history_menu.cget('state') == 'disabled'
            page.retry_button.invoke()
            assert '[interrupted]' in page.transcript.get('1.0','end-1c')
            assert '[pending]' not in page.transcript.get('1.0','end-1c')
            assert app.store.tutor_conversation(pending['id'])['turns'][-1]['status']=='interrupted'
            assert page.history_offset == 20
            assert page.history_choice.get() == other_choice, 'Retry changed the selected chat'
            selected = page.history_rows[page.history_choice.get()]
            assert (selected['id'], selected['revision']) == (other_pending['id'], other_pending['revision'])
            assert page.history_menu.cget('state') == 'normal'
            page.history_menu.selected(recovered_choice)
            page.delete_button.invoke();page.delete_button.invoke()
            assert_deleted(pending['id'])

            choose(other_pending['id'])
            page.recover_button.invoke()
            page.recover_button.invoke();assert page.turns[-1]['status']=='interrupted'
            assert '[interrupted]' in page.transcript.get('1.0','end-1c')
            assert page.history_offset == 20
            assert page.history_rows[page.history_choice.get()]['id'] == other_pending['id']
            page.delete_button.invoke();page.delete_button.invoke()
            assert_deleted(other_pending['id'])

            pending_export = app.store.begin_tutor_turn(
                None, 'http://127.0.0.1:11434', 'study-model:latest', 'Delete this completed chat', 'English')
            export_id = pending_export['id']
            app.store.finish_tutor_turn(export_id, pending_export['turn_id'], 'A reply to delete',
                                        'completed', expected_revision=pending_export['revision'])
            page.refresh_history(offset=0)
            choose(export_id)
            assert chat_cards.replies and chat_cards.winfo_manager()
            page.prompt.insert('1.0', 'Keep this draft')
            page.delete_button.invoke()
            with patch.object(app.store, 'tutor_conversations', side_effect=sqlite3.OperationalError('busy')):
                page.delete_button.invoke()
            assert_deleted(export_id)
            assert page.conversation_id is None and not page.turns
            assert all(row['id'] != export_id for row in page.history_rows.values())
            assert not page.pending_delete and 'Retry Refresh' in page.status.cget('text')
            assert page.prompt.get('1.0', 'end-1c') == 'Keep this draft'
            assert not chat_cards.replies and not chat_cards.winfo_manager()
            chat_cards.open_draft()
            assert chat_cards.draft is None
            page.history_refresh_button.invoke()
            assert page.status.cget('text') == 'History refreshed.'
            assert all(row['id'] != export_id for row in page.history_rows.values())
            app.close();return
        assert fixture.requests==[] and page.history_rows=={}
        app.scroll._parent_canvas.yview_moveto(1);app.update_idletasks()
        assert app.scroll._parent_canvas.yview()[0]>0
        assert page.recover_button.winfo_rooty()+page.recover_button.winfo_height()<=app.winfo_rooty()+app.winfo_height()
        app.scroll._parent_canvas.yview_moveto(0)
        assert page.delete_button.winfo_rootx()+page.delete_button.winfo_width()<=app.winfo_rootx()+app.winfo_width()
        page.endpoint.delete(0,'end');page.endpoint.insert(0,fixture.url);page.connect()
        wait(lambda:page.task is None,connected)
    def connected():
        page.prompt.insert('1.0','First question 日本語');page.send()
        wait(lambda:page.task is None,first_done)
    def first_done():
        nonlocal cid
        cid=page.conversation_id
        assert not page.unsaved_reply and len(page.history_rows)==1
        assert app.store.tutor_conversation(cid)['turns'][0]['status']=='completed'
        page.new_chat();page.new_chat();assert page.turns==[] and len(app.store.tutor_conversations())==1
        before=len(fixture.requests)
        with patch.object(app.store,'tutor_conversations',side_effect=sqlite3.OperationalError('busy')):
            page.history_page(1)
        assert page.history_offset==0
        choose(cid)
        assert len(fixture.requests)==before and page.models==[] and page.model.get()=='study-model:latest'
        page.prompt.insert('1.0','Keep this draft');page.open_history();assert page.prompt.get('1.0','end-1c')=='Keep this draft'
        assert 'opened offline' in page.status.cget('text')
        page.prompt.delete('1.0','end');page.connect();wait(lambda:page.task is None,owner_check)
    def owner_check():
        nonlocal patcher
        page.models.append('other-model');page.model.set('other-model');page.prompt.insert('1.0','Continue')
        before=len(fixture.requests);page.send();assert page.task is None and len(fixture.requests)==before
        assert 'New chat' in page.status.cget('text')
        page.model.set('study-model:latest')
        with patch.object(app.store,'begin_tutor_turn',side_effect=sqlite3.OperationalError('full')):
            page.send()
        assert page.task is None and page.prompt.get('1.0','end-1c')=='Continue'
        assert len(fixture.requests)==before
        patcher=patch.object(app.store,'finish_tutor_turn',side_effect=sqlite3.OperationalError('full'));patcher.start()
        page.send();wait(lambda:page.task is None,failed_save)
    def failed_save():
        nonlocal patcher
        assert page.unsaved_reply and page.retry_button.cget('state')=='normal'
        assert page.chat_cards.draft_button.cget('state') == 'disabled'
        assert page.mochi_state == 'waiting'
        assert all(button.cget('state') == 'disabled' for button in page.quick_buttons)
        assert page.open_button.cget('state')=='disabled'
        app.navigate("Dashboard");app.close();assert app.winfo_exists() and page.unsaved_reply
        assert app.current_page=="AI Tutor"
        patcher.stop();patcher=None
        page.retry_button.invoke();assert not page.unsaved_reply
        assert page.mochi_state == 'success'
        assert len(app.store.tutor_conversation(cid)['turns'])==2
        page.retry_button.invoke();assert len(app.store.tutor_conversation(cid)['turns'])==2
        sent=fixture.requests[-1][2]['messages'];assert any(m['content']=='First question 日本語' for m in sent)
        fixture.mode='slow';fixture.gate.clear();page.prompt.insert('1.0','Close during reply');page.send()
        wait(lambda:page.turns[-1]['answer']=='Hello ',closing)
    def closing():
        pending=app.store.begin_tutor_turn(None,fixture.url,'study-model:latest','Unfinished previous process','English')
        assert pending['id']!=cid
        task=page.task;app.close();task.thread.join(2);assert not task.thread.is_alive()
    def error(kind,value,tb):
        errors.append(str(value));traceback.print_exception(kind,value,tb);app.destroy()
    app.report_callback_exception=error
    app.after(700,guarded(initial))
    app.after(35000,guarded(lambda:(_ for _ in ()).throw(AssertionError('History check timed out'))))
    try:app.mainloop()
    finally:
        if patcher:patcher.stop()
        app.store.close()
        if fixture:fixture.close()
    assert not errors,errors


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reopen',type=Path);args=parser.parse_args()
    ctk.set_appearance_mode('dark')
    if args.reopen:check(args.reopen,True)
    else:
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'history.db';check(path)
            subprocess.run([sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--reopen',str(path)],check=True,timeout=20)
        print('PASS: local history, compact controls, offline opening, prompt retention, server/model ownership, initial/final save failures, idempotent retry, context continuation, interrupted close, fresh-process recovery and confirmed deletion',flush=True)
