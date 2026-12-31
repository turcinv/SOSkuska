"""SOSkúška native Dashboard. Run: python soskuska/app.py."""
from localization_widgets import LocalizedOptionMenu
from localization import tr, Translator
import argparse
import platform
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import tkinter

# Apple's bundled Tk 8.5 can display an empty window on recent macOS.
# Fail before creating the root so the user gets an actionable error instead.
if sys.platform == "darwin" and tkinter.TkVersion < 8.6:
    raise SystemExit(
        "SOSkúška cannot use macOS system Tk 8.5.\n"
        "From the project directory, run: .venv-macos/bin/python soskuska/app.py\n"
        "Alternatively use Python with Tk 8.6 or newer."
    )

import customtkinter as ctk
from storage import Store, user_database_path
import main_thread_gc
from scrolling import DashboardScrollFrame
from subjects import SubjectPage
from question_bank import QuestionBankPage
from practice_page import PracticePage
from flashcard_page import FlashcardPage
from empty_states import EmptyState
from button_feedback import FeedbackButton
from focus_room import FocusRoom
from statistics_page import StatisticsPage
from tutor_page import TutorPage
from settings_page import SettingsPage
from help_page import HelpPage
from preferences import AI_KEYS
from startup_errors import report_startup_error
from appearance import apply_appearance
from studio_widgets import (FocusClock, MonthAgenda, MONTHS, nav_icon, paw_icon, stat_icon,
                            cat_avatar, study_scene, sidebar_decor)
from panel_layout import wrap_labels
from text_search import matches
from study_today import plan as study_plan
from branding import sidebar_logo, install_window_icon
from ai_generation_panel import generation_busy, refresh_generator_destinations, shutdown_generators

APP_VERSION = '0.36.0'

from theme import COLORS as C

SAVE_RETRY_NOTICE = "This session could not be saved. Press Finish to retry saving it."
REFRESH_RETRY_NOTICE = "Could not refresh the Dashboard. Retrying automatically."

NAV = [("Dashboard", "▦"), ("My Subjects", "▤"), ("Flashcards", "▱"),
       ("Practice Tests", "☑"), ("AI Tutor", "◇"), ("Statistics", "▥")]
TAB_HIGHLIGHT = (C['primary_hover'], C['primary'], C['nav_selected'])
TAB_HIGHLIGHT_STEP_MS = 48


class Dashboard(ctk.CTk):
    def __init__(self, database=None):
        ctk.set_appearance_mode("Dark")  # Disable implicit OS polling before constructing Tk.
        super().__init__()
        self.sidebar_transition_job = None
        # Before any worker thread exists: Tk objects are finalized only on this thread.
        main_thread_gc.install(self)
        self._gc_installed = True
        self.title(tr(self, 'SOSkúška'))
        install_window_icon(self)
        self.geometry("1440x900")
        self.minsize(1024, 700)
        self.configure(fg_color=C["bg"])
        self.family = "Segoe UI" if platform.system() == "Windows" else "Helvetica" if sys.platform == "darwin" else "Noto Sans"
        # Editorial serif for the wordmark only; Tk falls back if it is missing.
        self.serif_family = "Georgia" if sys.platform in ("darwin", "win32") else "DejaVu Serif"
        self.store = Store(database or user_database_path())
        self.preferences = self.store.preferences()
        apply_appearance(self.preferences["appearance_mode"])
        self.translator = Translator(self.preferences["ui_language"])
        self.saved_today_seconds = 0
        self.data_restoring = False
        self.running_since = None
        self.session_seconds = 0.0
        self.focus_run_id = None
        self.last_checkpoint = 0.0
        self.recovery_record = None
        self.pending_focus_discard = False
        self.session_open = False
        self.session_save_failed = False
        self.refresh_pending = False
        self.session_subject_id = None
        self.session_subject_name = None
        self.current_page = "Dashboard"
        self.selected_subject_id = None
        self.active_day = date.today()
        self.focus_target = self.preferences["focus_minutes"] * 60
        self.collapsed = False
        self.layout_mode = None
        self.resize_job = None
        self.notice_job = None
        self.focus_reveal_job = None
        self.focus_room = None  # The quiet view is built only when requested.
        self.sidebar_selection = "Dashboard"
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.build_sidebar()
        self.build_content()
        self.backup_notice=self.label(self,'',12,'hover',wraplength=900)
        self.subject_page = SubjectPage(self.scroll, self)
        self.subject_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.subject_page.grid_remove()
        self.question_bank = QuestionBankPage(self.scroll, self)
        self.question_bank.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.question_bank.grid_remove()
        self.practice_page = PracticePage(self.scroll, self)
        self.practice_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.practice_page.grid_remove()
        self.flashcard_page = FlashcardPage(self.scroll, self)
        self.flashcard_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.flashcard_page.grid_remove()
        self.statistics_page = StatisticsPage(self.scroll, self)
        self.statistics_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.statistics_page.grid_remove()
        self.tutor_page = TutorPage(self.scroll, self)
        self.tutor_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.tutor_page.grid_remove()
        self.settings_page = SettingsPage(self.scroll, self)
        self.settings_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
        self.settings_page.grid_remove()
        self.help_page = None  # Built on first use: startup time is budgeted in CI.
        self.help_origin = None
        self.bind("<Configure>", self.on_resize)
        self.bind("<Control-k>", self.focus_search)
        self.bind("<Command-k>", self.focus_search)
        self.bind_class("SOSkuskaSearch", "<Control-k>", self.focus_search)
        self.bind_class("SOSkuskaSearch", "<Command-k>", self.focus_search)
        self.bind("<Map>", self.bind_editor_search, add="+")
        self.bind("<Escape>", self.clear_search)
        self.bind("<F1>", self.open_help)
        self.protocol("WM_DELETE_WINDOW", self.close)
        if self.tk.call("tk", "windowingsystem") == "aqua":
            # The native application-menu Quit does not send WM_DELETE_WINDOW.
            self.createcommand("::tk::mac::Quit", self.close)
            # Cmd+? and the native Help menu item open the same in-app Help.
            self.bind("<Command-question>", self.open_help)
            self.createcommand("::tk::mac::ShowHelp", self.open_help)
        self.refresh_data()
        self.refresh_focus_recovery()
        self.after(100, self.reflow)
        self.after(250, self.tick)

    def display_date(self, day):
        if self.translator.language=='English':return day.strftime('%A, %B %d, %Y')
        return day.strftime('%d.%m.%Y')

    def font(self, size=14, bold=False):
        return ctk.CTkFont(family=self.family, size=size, weight="bold" if bold else "normal")

    def label(self, parent, text, size=14, color="text", bold=False, **kwargs):
        return ctk.CTkLabel(parent, text=text, font=self.font(size, bold),
                            text_color=C[color], anchor="w", **kwargs)

    def frame(self, parent, card=False, **kwargs):
        return ctk.CTkFrame(parent, fg_color=C["card"] if card else "transparent",
                            corner_radius=16 if card else 0,
                            border_width=0, border_color=C["border"], **kwargs)

    def button(self, parent, text, command, primary=False, **kwargs):
        if self.translator.language!='English' and 'width' in kwargs:
            kwargs['width']=max(kwargs['width'],self.font(14,primary).measure(text)+24)
        # Pill-shaped controls: deep-lavender primary, outlined soft-violet secondary.
        return FeedbackButton(parent, text=text, command=command, height=38,
                             corner_radius=18, font=self.font(14, primary),
                             fg_color=C["primary"] if primary else C["raised"],
                             hover_color=C["primary_hover"] if primary else C["secondary_hover"],
                             press_color=C["primary_press"] if primary else C["secondary_press"],
                             text_color=C["on_primary"] if primary else C["text"],
                             text_color_disabled=C["disabled_on_primary"] if primary else C["secondary"], border_width=0 if primary else 1,
                             border_color=C["outline"], **kwargs)

    def build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=216, corner_radius=0, fg_color=C['nav_bg'])
        self.sidebar.grid(row=0,column=0,sticky='nsew')
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0,weight=1)
        self.sidebar.grid_rowconfigure(3,weight=1)
        brand=self.frame(self.sidebar)
        brand.grid(row=0,column=0,padx=18,pady=(28,36),sticky='ew')
        brand.grid_columnconfigure(1,weight=1)
        self.brand_logo = sidebar_logo()
        self.brand_tile = ctk.CTkLabel(brand, text='', image=self.brand_logo,
                                     width=40, height=40, fg_color='transparent', text_color=C['nav_text'])
        self.brand_tile.grid(row=0,column=0,padx=(0,10))
        self.brand=ctk.CTkLabel(brand,text='SOSkúška',font=ctk.CTkFont(family=self.serif_family,size=17,weight='bold'),
                                text_color=C['nav_text'],anchor='w')
        self.brand.grid(row=0,column=1,sticky='w')
        self.collapse_btn=FeedbackButton(brand,text='‹',width=24,height=30,corner_radius=8,
            fg_color='transparent',hover_color=C['nav_hover'],press_color=C['nav_press'],
            text_color=C['nav_secondary'],command=self.toggle_sidebar)
        self.collapse_btn.grid(row=0,column=2)
        nav=self.frame(self.sidebar)
        nav.grid(row=1,column=0,padx=12,sticky='ew')
        self.nav_buttons=[]
        self.nav_icons={(name,active):nav_icon(name,active) for name,_ in [*NAV,('Settings',''),('Help','')] for active in (False,True)}
        for index,(name,_) in enumerate(NAV):
            button=FeedbackButton(nav,text=tr(self,name),image=self.nav_icons[name,index==0],compound='left',
                anchor='w',height=44,corner_radius=14,font=self.font(13,index==0),border_width=0,
                fg_color=C['nav_selected'] if index==0 else 'transparent',
                hover_color=C['nav_selected'] if index==0 else C['nav_hover'],
                press_color=C['nav_selected_press'] if index==0 else C['nav_press'],
                text_color=C['nav_accent'] if index==0 else C['nav_secondary'],command=lambda name=name:self.navigate(name))
            button.pack(fill='x',pady=4)
            self.nav_buttons.append(button)
        # Settings and an icon-only Help share one row: the 1024 x 700 sidebar has no spare height.
        self.sidebar_tools=self.frame(self.sidebar)
        self.sidebar_tools.grid(row=4,column=0,padx=12,pady=(12,20),sticky='ew')
        self.sidebar_tools.grid_columnconfigure(0,weight=1)
        self.settings_btn=FeedbackButton(self.sidebar_tools,text=tr(self,'Settings'),image=self.nav_icons['Settings',False],
            compound='left',anchor='w',height=44,corner_radius=14,font=self.font(13),
            fg_color='transparent',hover_color=C['nav_hover'],press_color=C['nav_press'],
            text_color=C['nav_secondary'],command=lambda:self.navigate('Settings'))
        self.settings_btn.grid(row=0,column=0,sticky='ew')
        self.help_btn=FeedbackButton(self.sidebar_tools,text='',image=self.nav_icons['Help',False],width=44,height=44,
            corner_radius=14,fg_color='transparent',hover_color=C['nav_hover'],press_color=C['nav_press'],
            text_color=C['nav_secondary'],
            command=lambda:self.navigate('Help'))
        self.help_btn.grid(row=0,column=1,padx=(6,0))
        self.sidebar_art=sidebar_decor()
        self.sidebar_decor=ctk.CTkLabel(self.sidebar,text='',image=self.sidebar_art,fg_color='transparent',text_color=C['nav_text'])
        self.sidebar_decor.grid(row=3,column=0,sticky='s',padx=12,pady=(12,0))
        # Purely decorative: show it only when the flexible row can hold it whole.
        self.sidebar.bind('<Configure>',lambda _e:self.after_idle(self.fit_sidebar_decor),add='+')
        self.footer=self.frame(self.sidebar)
        self.footer.grid(row=5,column=0,sticky='ew',padx=22,pady=(8,24))
        self.label(self.footer,tr(self,'LOCAL WORKSPACE'),10,'nav_secondary').pack(anchor='w',pady=(0,10))
        self.label(self.footer,tr(self,'Local student'),13,'nav_text',bold=True).pack(anchor='w')
        self.label(self.footer,tr(self,'Offline · Stored on this device'),11,'nav_secondary',wraplength=170).pack(anchor='w',pady=(3,18))
        self.ai_status=self.label(self.footer,tr(self,'○  AI not connected'),11,'nav_secondary',wraplength=170)
        self.ai_status.pack(anchor='w')
        self.label(self.footer,tr(self,'Study workspace · {v0}',v0=f'v{APP_VERSION}'),10,'nav_secondary').pack(anchor='w',pady=(8,0))
        self.focus_alert=self.button(self.sidebar,tr(self,'Focus needs saving'),self.show_focus_retry,width=40)

    def build_content(self):
        self.scroll=DashboardScrollFrame(self,fg_color=C['bg'],corner_radius=0,
            scrollbar_button_color=C['border'],scrollbar_button_hover_color=C['secondary'])
        self.scroll.grid(row=0,column=1,sticky='nsew')
        self.scroll.grid_columnconfigure(0,weight=1)
        self.content=self.frame(self.scroll)
        self.content.grid(row=0,column=0,sticky='ew',padx=28,pady=28)
        self.content.grid_columnconfigure(0,weight=1)
        head=self.frame(self.content)
        head.grid(row=0,column=0,sticky='ew',pady=(0,24))
        head.grid_columnconfigure(0,weight=1)
        greeting=self.frame(head)
        greeting.grid(row=0,column=0,sticky='ew')
        greeting.grid_columnconfigure(1,weight=1)
        self.greeting_paw=paw_icon(24)
        self.dashboard_title=self.label(greeting,tr(self,'Good to see you back!'),30,bold=True,wraplength=1000)
        self.dashboard_title.grid(row=0,column=0,sticky='w')
        self.greeting_paw_label=ctk.CTkLabel(greeting,text='',image=self.greeting_paw,fg_color='transparent',text_color=C['text'])
        self.greeting_paw_label.grid(row=0,column=1,sticky='w',padx=(10,0))
        self.dashboard_subtitle=self.label(greeting,tr(self,'Ready for another study session?'),14,'secondary',wraplength=1000)
        self.dashboard_subtitle.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(4,0))
        profile=self.frame(head)
        profile.grid(row=0,column=1,sticky='ne',padx=(16,0))
        self.avatar_image=cat_avatar(46)
        self.avatar=ctk.CTkLabel(profile,text='',image=self.avatar_image,fg_color='transparent',text_color=C['text'])
        self.avatar.grid(row=0,column=1,rowspan=2,padx=(12,0))
        self.label(profile,tr(self,'YOUR STUDY SPACE'),10,'secondary',bold=True).grid(row=0,column=0,sticky='e')
        self.date_label=self.label(profile,self.display_date(date.today()),11,'secondary')
        self.date_label.grid(row=1,column=0,sticky='e')
        self.metrics=self.frame(self.content)
        self.metrics.grid(row=1,column=0,sticky='ew',pady=(0,24))
        self.metric_cards,self.metric_values=[],[]
        self.metric_icons=[]
        for kind,name,val in [('time','Total study time','0h 00m'),('sessions','Study sessions','0'),
                              ('streak','Current streak','0 days'),('subjects','Subjects','0')]:
            card=self.frame(self.metrics,card=True)
            card.grid_columnconfigure(1,weight=1)
            icon_image=stat_icon(kind);self.metric_icons.append(icon_image)
            ctk.CTkLabel(card,text='',image=icon_image,fg_color='transparent',text_color=C['text']).grid(
                row=0,column=0,rowspan=2,padx=(16,12),pady=12)
            value=self.label(card,val,22,bold=True)
            value.grid(row=0,column=1,sticky='sw',padx=(0,14),pady=(10,0))
            caption=self.label(card,tr(self,name),11,'secondary',wraplength=150)
            caption.grid(row=1,column=1,sticky='nw',padx=(0,14),pady=(0,10))
            self.metric_cards.append(card);self.metric_values.append(value)
        self.columns=self.frame(self.content)
        self.columns.grid(row=2,column=0,sticky='ew')
        self.columns.grid_columnconfigure(0,weight=1)
        self.main=self.frame(self.columns);self.main.grid_columnconfigure(0,weight=1)
        self.rail=self.frame(self.columns);self.rail.grid_columnconfigure(0,weight=1)
        self.build_focus();self.build_today();self.build_subjects();self.build_rail()
        self.notice=self.label(self.content,tr(self,'Your subjects and study time are stored on this device.'),11,'secondary',wraplength=650)
        self.notice.grid(row=3,column=0,sticky='ew',pady=(20,0))

    def build_focus(self):
        self.study_panel=ctk.CTkFrame(self.main,fg_color=C['focus_bg'],corner_radius=24)
        self.study_panel.grid(row=0,column=0,sticky='ew')
        self.study_panel.grid_columnconfigure(0,weight=1)
        # Banner: copy on the left, illustrated window scene fading in on the right.
        self.focus_hero=ctk.CTkFrame(self.study_panel,fg_color='transparent')
        self.focus_hero.grid(row=0,column=0,columnspan=2,sticky='ew',padx=(24,10),pady=(4,0))
        self.focus_hero.grid_columnconfigure(0,weight=1)
        hero_copy=self.frame(self.focus_hero)
        hero_copy.grid(row=0,column=0,sticky='ew',pady=(10,0))
        hero_copy.grid_columnconfigure(0,weight=1)
        self.label(hero_copy,tr(self,'FOCUS ROOM'),10,'focus_secondary',bold=True).grid(row=0,column=0,sticky='w',pady=(0,6))
        self.focus_room_button=self.button(hero_copy,tr(self,'Open Focus Room'),self.open_focus_room)
        self.focus_room_button.grid(row=0,column=1,sticky='e',pady=(0,6))
        self.hero_title=self.label(hero_copy,tr(self,'Continue studying'),21,'focus_text',bold=True,wraplength=360)
        self.hero_title.grid(row=1,column=0,columnspan=2,sticky='ew')
        self.hero_subject=self.label(hero_copy,'',12,'focus_secondary',wraplength=360)
        self.hero_subject.grid(row=2,column=0,columnspan=2,sticky='ew',pady=(6,0))
        self.scene_image=study_scene('focus_bg',size=(264,110))  # Compact room, same artwork.
        self.focus_scene=ctk.CTkLabel(self.focus_hero,text='',image=self.scene_image,fg_color='transparent',text_color=C['focus_text'])
        self.focus_scene.grid(row=0,column=1,sticky='e')
        self.scene_visible=True
        self.focus_controller=self.frame(self.study_panel)
        self.focus_controller.grid(row=1,column=0,sticky='new',padx=24,pady=(8,20))
        focus=self.focus_controller
        focus.grid_columnconfigure(0,weight=1)
        self.label(focus,tr(self,'Choose a subject'),11,'focus_secondary').grid(row=2,column=0,sticky='w',pady=(0,6))
        self.study_actions=self.frame(focus)
        self.study_actions.grid(row=3,column=0,sticky='ew')
        self.study_actions.grid_columnconfigure(0,weight=1)
        self.subject_selection=ctk.StringVar(value='Add a subject first')
        self.subject_picker=LocalizedOptionMenu(self.study_actions,owner=self,translate_values=False,
            empty_text='Add a subject first',variable=self.subject_selection,values=[],command=self.select_subject,
            font=self.font(13),height=38,width=180,dynamic_resizing=False)
        self.subject_picker.grid(row=0,column=0,sticky='ew',pady=(0,10))
        self.start_button=self.button(self.study_actions,tr(self,'Start Studying  →'),self.start_focus,primary=True,width=160)
        self.start_button.grid(row=1,column=0,sticky='ew')
        self.study_hint=self.label(focus,tr(self,'Focus sessions are saved against the selected subject.'),11,'focus_secondary',wraplength=400)
        self.study_hint.grid(row=4,column=0,sticky='ew',pady=(8,12))
        self.timer_frame=self.frame(focus)
        self.timer_frame.grid(row=5,column=0,sticky='ew',pady=(0,12))
        self.timer_frame.grid_columnconfigure(1,weight=1)
        self.pause_button=self.button(self.timer_frame,tr(self,'Pause'),self.pause_focus,width=90)
        self.pause_button.grid(row=0,column=0,sticky='ew',padx=(0,8))
        self.finish_button=self.button(self.timer_frame,tr(self,'Finish'),self.finish_focus,primary=True,width=100)
        self.finish_button.grid(row=0,column=1,sticky='ew')
        self.focus_subject_label=self.label(self.timer_frame,'',11,'focus_secondary',wraplength=350)
        self.focus_subject_label.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(6,0))
        self.focus_retry_label=self.label(self.timer_frame,'',12,'warning',wraplength=350)
        self.focus_retry_label.grid(row=2,column=0,columnspan=2,sticky='ew',pady=(6,0))
        self.timer_frame.grid_remove()
        self.recovery_panel=self.frame(focus)
        self.recovery_panel.grid(row=6,column=0,sticky='ew',pady=(0,14))
        self.recovery_panel.grid_columnconfigure(0,weight=1)
        self.label(self.recovery_panel,tr(self,'Saved focus session'),15,'focus_text',bold=True).grid(row=0,column=0,sticky='ew',pady=(0,6))
        self.recovery_status=self.label(self.recovery_panel,'',12,'focus_secondary',wraplength=350)
        self.recovery_status.grid(row=1,column=0,sticky='ew',pady=(0,10))
        recovery_actions=self.frame(self.recovery_panel)
        recovery_actions.grid(row=2,column=0,sticky='ew');recovery_actions.grid_columnconfigure(0,weight=1)
        self.recover_focus_button=self.button(recovery_actions,tr(self,'Recover paused'),self.recover_focus,primary=True,width=155)
        self.recover_focus_button.grid(row=0,column=0,sticky='ew',pady=(0,8))
        self.discard_focus_button=self.button(recovery_actions,tr(self,'Discard checkpoint'),self.discard_focus,width=175)
        self.discard_focus_button.grid(row=1,column=0,sticky='ew',pady=(0,8))
        self.button(recovery_actions,tr(self,'Refresh'),self.refresh_focus_recovery,width=110).grid(row=2,column=0,sticky='ew')
        self.recovery_panel.grid_remove()
        goal_row=self.frame(focus)
        goal_row.grid(row=7,column=0,sticky='ew',pady=(0,6));goal_row.grid_columnconfigure(0,weight=1)
        self.label(goal_row,tr(self,'Daily goal'),11,'focus_secondary').grid(row=0,column=0,sticky='w')
        self.goal=self.label(goal_row,tr(self,'0 / 60 min'),12,'focus_text',bold=True)
        self.goal.grid(row=0,column=1,sticky='e')
        self.goal_bar=ctk.CTkProgressBar(focus,height=5,fg_color=C['focus_track'],progress_color=C['focus_accent'])
        self.goal_bar.grid(row=8,column=0,sticky='ew',pady=(0,14))
        self.task_vars={}
        self.checklist=self.frame(focus)
        self.checklist.grid(row=9,column=0,sticky='w')
        for column,(key,text,default) in enumerate([('review_subject','Review a subject',False),('focus','Complete a focus session',False)]):
            var=ctk.BooleanVar(value=self.store.task(key,default));self.task_vars[key]=var
            check=ctk.CTkCheckBox(self.checklist,text=tr(self,text),variable=var,font=self.font(11),
                text_color=C['focus_text'],checkmark_color=C['on_primary'],fg_color=C['primary'],
                hover_color=C['primary_hover'],border_color=C['border'],checkbox_width=16,checkbox_height=16,
                command=lambda k=key,v=var:self.save_task(k,v.get()))
            check.grid(row=0,column=column,sticky='w',padx=(0,18),pady=(0,4))
        self.focus_clock=FocusClock(self.study_panel,self,size=168)
        self.focus_clock.grid(row=1,column=1,sticky='n',padx=(0,24),pady=(8,16))
        self.timer_label=self.focus_clock.time_label
        self.focus_clock.set(self.focus_target,self.focus_target,tr(self,'Focus session'))
        self.focus_layout=None
        for parent in (hero_copy,focus,self.timer_frame,self.recovery_panel):wrap_labels(parent,self,inset=0)

    def build_today(self):
        """"What to study today": up to three suggestions under the focus room (study_today.py)."""
        self.today_panel=self.frame(self.main,card=True)
        self.today_panel.grid(row=1,column=0,sticky='ew',pady=(20,0))
        self.today_panel.grid_columnconfigure(0,weight=1)
        self.today_title=self.label(self.today_panel,tr(self,'What to study today'),16,bold=True)
        self.today_title.grid(row=0,column=0,sticky='w',padx=18,pady=(14,8))
        self.today_items=self.frame(self.today_panel)
        self.today_items.grid(row=1,column=0,sticky='ew',padx=18,pady=(0,16))
        self.today_cards=[];self.today_labels=[];self.today_buttons=[];self.today_columns=None
        # One binding on the persistent container; item cards are rebuilt on refresh.
        self.today_items.bind('<Configure>',lambda _event:self.layout_today(),add='+')

    def refresh_today(self):
        items=study_plan(self.store.study_today())  # Read first: a failed read keeps the old panel.
        for card in self.today_cards:card.destroy()
        self.today_cards=[];self.today_labels=[];self.today_buttons=[];self.today_columns=None
        self.today_entries=items
        if not items:
            card=self.frame(self.today_items)
            label=self.label(card,tr(self,'Nothing is due right now. Add questions, cards or an exam date to get suggestions here.'),12,'secondary')
            label.grid(row=0,column=0,sticky='ew');card.grid_columnconfigure(0,weight=1)
            self.today_cards.append(card);self.today_labels.append(label)
        for item in items:
            title,reason,action=self.today_text(item)
            card=ctk.CTkFrame(self.today_items,fg_color=C['bg'],corner_radius=14)
            card.grid_columnconfigure(0,weight=1)
            heading=self.label(card,title,14,bold=True);heading.grid(row=0,column=0,sticky='ew',padx=14,pady=(12,2))
            detail=self.label(card,reason,12,'secondary');detail.grid(row=1,column=0,sticky='ew',padx=14,pady=(0,10))
            button=self.button(card,action,lambda item=item:self.open_today(item),width=120)
            button.grid(row=2,column=0,sticky='w',padx=14,pady=(0,14))
            self.today_cards.append(card);self.today_labels+= [heading,detail];self.today_buttons.append(button)
        self.layout_today()

    def today_text(self,item):
        """Title, reason and button text for one suggestion."""
        kind=item['kind']
        if kind=='cards':
            reason=(tr(self,'1 card due in {v0}',v0=item['deck']) if item['due']==1
                    else tr(self,'{v0} cards due in {v1}',v0=item['due'],v1=item['deck']))
            if item['decks']>1:
                reason+='\n'+tr(self,'{v0} cards due across {v1} decks',v0=item['total_due'],v1=item['decks'])
            return tr(self,'Review flashcards'),reason,tr(self,'Study now')
        if kind=='mistakes':
            reason=(tr(self,'{v0}: the only question was wrong or unanswered',v0=item['subject']) if item['total']==1
                    else tr(self,'{v0}: {v1} of {v2} questions wrong or unanswered',v0=item['subject'],v1=item['missed'],v2=item['total']))
            return tr(self,'Go over your last test'),reason,tr(self,'Review mistakes')
        days=item['days']
        when=(tr(self,'{v0} exam today',v0=item['subject']) if days==0 else tr(self,'{v0} exam tomorrow',v0=item['subject'])
              if days==1 else tr(self,'{v0} exam in {v1} days',v0=item['subject'],v1=days))
        material=tr(self,'Questions: {v0} · cards: {v1} ({v2} due)',v0=item['questions'],v1=item['cards'],v2=item['due'])
        return tr(self,'Prepare for your exam'),when+'\n'+material,tr(self,'Practice' if item['questions'] else 'Add questions')

    def layout_today(self):
        """Regrid only when the column count changes; wrap from the shared container width."""
        cards=self.today_cards
        if not cards:return
        width=self.scroll.logical_pixels(self.today_items.winfo_width())
        columns=min(len(cards),3) if width>=600 else 1
        if columns!=self.today_columns:
            self.today_columns=columns
            for col in range(3):
                self.today_items.grid_columnconfigure(col,weight=1 if col<columns else 0,uniform='today' if col<columns else '')
            for index,card in enumerate(cards):
                col=index%columns
                card.grid(row=index//columns,column=col,sticky='nsew',padx=(0,12) if columns>1 and col<columns-1 else 0,
                          pady=(0,0) if columns>1 else (0,10))
        wrap=max(140,int(width/columns)-(12 if columns>1 else 0)-32)
        for label in self.today_labels:
            if label.cget('wraplength')!=wrap:label.configure(wraplength=wrap)

    def open_today(self,item):
        kind=item['kind']
        if kind=='exam' and not item['questions']:
            bank=self.question_bank;generator=getattr(bank,'_generator',None)
            # Opening another subject's bank resets its editors and AI drafts; never do that silently.
            if bank.subject_id not in (None,item['subject_id']) and (
                    bank.question_form.winfo_manager() or bank.topic_form.winfo_manager()
                    or (generator is not None and (generator.busy or generator.reading or generator.preview))):
                self.open_question_bank(bank.subject_id)
                bank.status.configure(text=tr(self,'Save or cancel the open draft here first, then open the suggestion again.'))
                return
            self.open_question_bank(item['subject_id'])  # Nothing to practise yet: add questions.
            return
        if kind=='cards':
            self.navigate('Flashcards')
            page=self.flashcard_page
            if self.current_page!='Flashcards':return
            generator=page._generator
            # Reviewing clears the deck view; never discard a form or unsaved/running AI drafts.
            if page.view in ('deck_form','card_form') or (generator is not None and (generator.busy or generator.reading or generator.preview)):
                page.status.configure(text=tr(self,'Save or cancel the current draft before studying.'))
                return
            page.start_review(item['deck_id'])
            return
        self.navigate('Practice Tests')
        practice=self.practice_page
        if self.current_page!='Practice Tests' or not practice.load_ok:
            return  # Navigation was refused, or the page's read failed and already says so.
        if practice.active_id is not None:
            # The unfinished test stays in front, as on any visit to Practice Tests.
            practice.status.configure(text=tr(self,'Your unfinished test is shown first. Finish or discard it, then open the suggestion again.'))
        elif kind=='mistakes':
            practice.view_result(item['attempt_id'])
        else:
            practice.prepare_for(item['subject_id'])

    def build_subjects(self):
        self.subject_header=self.frame(self.main)
        header=self.subject_header
        header.grid(row=2,column=0,sticky='ew',pady=(24,14));header.grid_columnconfigure(0,weight=1)
        self.subject_heading=self.label(header,tr(self,'My subjects'),20,bold=True)
        self.subject_heading.grid(row=0,column=0,rowspan=2,sticky='w')
        self.subject_search_label=self.label(header,tr(self,'Search subjects…'),10,'secondary')
        self.subject_search_label.grid(row=0,column=1,sticky='w',padx=(12,10))
        self.query=ctk.StringVar();self.query.trace_add('write',lambda *_:self.filter_subjects())
        self.search=ctk.CTkEntry(header,placeholder_text=tr(self,'Search subjects…'),width=180,height=36,corner_radius=18,
            textvariable=self.query,fg_color=C['card'],border_width=1,border_color=C['outline'],text_color=C['text'],font=self.font(12),placeholder_text_color=C['secondary'])
        self.search.grid(row=1,column=1,padx=(12,10))
        self.manage_subjects_button=self.button(header,tr(self,'Manage subjects'),lambda:self.navigate('My Subjects'),width=140)
        self.manage_subjects_button.grid(row=0,column=2,rowspan=2)
        self.subject_grid=self.frame(self.main);self.subject_grid.grid(row=3,column=0,sticky='ew')
        self.subject_grid.grid_columnconfigure((0,1),weight=1,uniform='subject')
        self.subject_cards=[]
        self.add_subject_card=None
        self.empty = EmptyState(self, self.subject_grid)

    def build_rail(self):
        self.agenda=MonthAgenda(self.rail,self)
        self.agenda.grid(row=0,column=0,sticky='ew',pady=(0,22))
        self.label(self.rail,tr(self,'Upcoming exams'),16,bold=True).grid(row=1,column=0,sticky='w',pady=(0,12))
        self.exams=self.frame(self.rail)
        self.exams.grid(row=2,column=0,sticky='ew');self.exams.grid_columnconfigure(0,weight=1)
        self.label(self.rail,tr(self,'Recent study sessions'),16,bold=True).grid(row=3,column=0,sticky='w',pady=(22,12))
        self.activity=self.frame(self.rail,card=True)
        self.activity.grid(row=4,column=0,sticky='ew');self.activity.grid_columnconfigure(0,weight=1)

    def refresh_rail(self):
        today=date.today()
        exams=self.store.upcoming_exams();sessions=self.store.recent_sessions()
        for panel in (self.exams,self.activity):
            for widget in panel.winfo_children():widget.destroy()
        self.agenda.show(today,self.dashboard_subjects)
        if not exams:
            self.label(self.exams,tr(self,'No upcoming exams. Add a date in My Subjects.'),12,'secondary',wraplength=250).grid(row=0,column=0,sticky='ew',padx=8,pady=14)
        for index,exam in enumerate(exams):
            row=self.frame(self.exams,card=True);row.grid(row=index,column=0,sticky='ew',pady=(0,8));row.grid_columnconfigure(1,weight=1)
            day=date.fromisoformat(exam['exam_date']);days=(day-today).days
            badge=ctk.CTkLabel(row,text=f'{day.day:02d}\n{tr(self,MONTHS[day.month-1])[:3].upper()}',font=self.font(14,True),width=46,height=56,
                corner_radius=10,fg_color=C['selected'],text_color=C['hover'])
            badge.grid(row=0,column=0,rowspan=2,padx=(12,10),pady=12)
            title=self.label(row,exam['name'],13,bold=True,wraplength=180)
            title.grid(row=0,column=1,sticky='ew',padx=(0,12),pady=(13,0))
            when=tr(self,'Today') if days==0 else tr(self,'In {v0} days',v0=days)
            note=self.label(row,tr(self,'{v0} · {v1}',v0=exam['exam_date'],v1=when),11,'warning' if days<=7 else 'secondary',wraplength=180)
            note.grid(row=1,column=1,sticky='ew',padx=(0,12),pady=(0,12))
            row.bind('<Configure>',lambda event,labels=(title,note):[label.configure(
                wraplength=max(120,self.scroll.logical_pixels(event.width)-90)) for label in labels],add='+')
        if not sessions:
            self.label(self.activity,tr(self,'No saved sessions yet. Start with a short focus session.'),12,'secondary',wraplength=250).grid(row=0,column=0,sticky='ew',padx=16,pady=16)
        for index,session in enumerate(sessions):
            title=self.label(self.activity,session['subject_name'] or tr(self,'Unassigned session'),13,wraplength=250)
            title.grid(row=index*2,column=0,sticky='ew',padx=16,pady=(14,2))
            seconds=session['seconds']
            self.label(self.activity,tr(self,'{v0} · {v1}m {v2:02d}s',v0=session['day'],v1=seconds//60,v2=seconds%60),11,'secondary').grid(row=index*2+1,column=0,sticky='ew',padx=16,pady=(0,12))

    def on_resize(self, event):
        if event.widget is self or self.scroll.is_viewport(event.widget):
            if self.resize_job:
                self.after_cancel(self.resize_job)
            self.resize_job = self.after(120, self.reflow)

    def reflow(self):
        self.resize_job=None
        available=self.scroll.viewport_width()
        wide=available>=1100
        mode='wide' if wide else 'compact'
        main_width=available-56-(324 if wide else 0)
        self.dashboard_title.configure(wraplength=max(250,available-56-260))
        self.dashboard_subtitle.configure(wraplength=max(250,available-56-260))
        show_scene=wide and main_width>=720
        if show_scene!=self.scene_visible:
            self.scene_visible=show_scene
            self.focus_scene.grid() if show_scene else self.focus_scene.grid_remove()
        horizontal=main_width>=650
        if horizontal!=self.focus_layout:
            self.focus_layout=horizontal
            self.study_panel.grid_columnconfigure(1,minsize=self.scroll.native_pixels(196) if horizontal else 0)
            self.focus_controller.grid(row=1,column=0,columnspan=1,sticky='new',padx=24,pady=(8,20))
            self.focus_clock.grid(row=1 if horizontal else 2,column=1 if horizontal else 0,
                sticky='n',padx=(0,24) if horizontal else 24,pady=(8,16) if horizontal else (0,16))
            # Picker and the main action share a row when the controls are wide enough.
            self.study_actions.grid_columnconfigure(1,weight=0)
            self.subject_picker.grid(row=0,column=0,sticky='ew',padx=(0,10) if horizontal else 0,pady=0 if horizontal else (0,10))
            self.start_button.grid(row=0 if horizontal else 1,column=1 if horizontal else 0,sticky='ew')
        compact_header=main_width<650
        if compact_header:
            self.subject_heading.grid(row=0,column=0,rowspan=1,sticky='w')
            self.manage_subjects_button.grid(row=0,column=1,rowspan=1,sticky='e')
            self.subject_search_label.grid(row=1,column=0,columnspan=2,sticky='w',padx=0,pady=(10,4))
            self.search.grid(row=2,column=0,columnspan=2,sticky='ew',padx=0)
        else:
            self.subject_heading.grid(row=0,column=0,rowspan=2,sticky='w')
            self.subject_search_label.grid(row=0,column=1,columnspan=1,sticky='w',padx=(12,10),pady=0)
            self.search.grid(row=1,column=1,columnspan=1,sticky='ew',padx=(12,10))
            self.manage_subjects_button.grid(row=0,column=2,rowspan=2,sticky='e')
        if mode==self.layout_mode:return
        self.layout_mode=mode
        self.columns.grid_columnconfigure(1,weight=0,minsize=300 if wide else 0)
        self.main.grid(row=0,column=0,sticky='nsew',padx=(0,24 if wide else 0))
        self.rail.grid(row=0 if wide else 1,column=1 if wide else 0,sticky='new',pady=(0 if wide else 24,0))
        for index in range(4):self.metrics.grid_columnconfigure(index,weight=1 if wide or index<2 else 0,uniform='metric' if wide or index<2 else '')
        for index,card in enumerate(self.metric_cards):
            col,row=(index,0) if wide else (index%2,index//2)
            card.grid(row=row,column=col,sticky='ew',padx=(0,12) if col<(3 if wide else 1) else 0,pady=(0,0 if wide else 12))
        self.layout_subject_cards()

    def layout_subject_cards(self):
        columns = 1 if self.layout_mode == "compact" else 2
        self.subject_grid.grid_columnconfigure(1, weight=0 if columns == 1 else 1,
                                               uniform="" if columns == 1 else "subject")
        for i, (_, card) in enumerate(self.subject_cards):
            col = i % columns
            card.grid(row=i//columns, column=col, sticky="nsew",
                      padx=(0, 6) if columns == 2 and col == 0 else (6, 0) if columns == 2 else 0,
                      pady=(0, 12))
        if self.add_subject_card is not None:
            i = len(self.subject_cards); col = i % columns
            self.add_subject_card.grid(row=i//columns, column=col, sticky="nsew",
                padx=(0, 6) if columns == 2 and col == 0 else (6, 0) if columns == 2 else 0, pady=(0, 12))

    def open_new_subject(self):
        self.navigate("My Subjects")
        # Never replace an open subject editor draft; only open an empty form.
        if self.current_page == "My Subjects" and not self.subject_page.form.winfo_manager():
            self.subject_page.show_form()

    def sidebar_items(self):
        return zip([*self.nav_buttons,self.settings_btn,self.help_btn],[*NAV,('Settings',''),('Help','')])

    def update_sidebar_selection(self, name):
        previous = self.sidebar_selection
        if name == previous:
            return
        self.cancel_sidebar_transition()
        self.sidebar_selection = name
        for button, (item, _) in self.sidebar_items():
            if item == previous:
                button.configure(fg_color='transparent', hover_color=C['nav_hover'], press_color=C['nav_press'],
                                 text_color=C['nav_secondary'], image=self.nav_icons[item, False],
                                 font=self.font(13))
            elif item == name:
                color = TAB_HIGHLIGHT[0]
                button.configure(text_color=C['nav_accent'], image=self.nav_icons[item, True],
                                 font=self.font(13, True), fg_color=color, hover_color=color,
                                 press_color=C['nav_selected_press'])
                self.sidebar_transition_job = self.after_idle(self.start_sidebar_highlight, button)

    def start_sidebar_highlight(self, button):
        # Give the first tint a chance to paint after the destination has loaded.
        self.sidebar_transition_job = self.after(
            TAB_HIGHLIGHT_STEP_MS, self.paint_sidebar_highlight, button, time.monotonic())

    def paint_sidebar_highlight(self, button, started):
        # Tint the selected pill only. The page and controls are already usable.
        elapsed_ms = (time.monotonic() - started) * 1000
        frame = min(int(elapsed_ms / TAB_HIGHLIGHT_STEP_MS), len(TAB_HIGHLIGHT) - 1)
        color = TAB_HIGHLIGHT[frame]
        button.configure(fg_color=color, hover_color=color)
        self.sidebar_transition_job = None
        if frame + 1 < len(TAB_HIGHLIGHT):
            self.sidebar_transition_job = self.after(TAB_HIGHLIGHT_STEP_MS, self.paint_sidebar_highlight, button, started)

    def cancel_sidebar_transition(self):
        if self.sidebar_transition_job is not None:
            self.after_cancel(self.sidebar_transition_job)
            self.sidebar_transition_job = None

    def fit_sidebar_decor(self):
        """Grid the tail/paw art only if the weighted spacer row has room for all of it."""
        self.sidebar.update_idletasks()
        # The weighted row receives exactly the slack (or shrinks to it) whether or not
        # the decoration is gridded, so its bbox height is the free space either way.
        free = self.sidebar.grid_bbox(0, 3)[3]
        height = self.sidebar_decor.winfo_reqheight()
        needed = height + round(height * 12 / 70)  # art is 70 logical px with 12 px top padding
        fits = not self.collapsed and free >= needed
        if fits != bool(self.sidebar_decor.winfo_manager()):
            self.sidebar_decor.grid() if fits else self.sidebar_decor.grid_remove()

    def toggle_sidebar(self):
        self.collapsed=not self.collapsed
        self.sidebar.configure(width=76 if self.collapsed else 216)
        if self.collapsed:
            self.brand_tile.grid_remove();self.brand.grid_remove();self.collapse_btn.grid(column=0)
        else:
            self.brand_tile.grid();self.brand.grid();self.collapse_btn.grid(column=2)
        self.collapse_btn.configure(text='›' if self.collapsed else '‹')
        for button,(name,_) in self.sidebar_items():
            if button is self.help_btn:continue  # Icon-only in both widths.
            button.configure(text='' if self.collapsed else tr(self,name),anchor='center' if self.collapsed else 'w')
        # Collapsed, the narrow rail stacks Help under Settings; the footer is hidden then.
        self.help_btn.grid(row=1 if self.collapsed else 0,column=0 if self.collapsed else 1,
                           padx=0 if self.collapsed else (6,0),pady=(6,0) if self.collapsed else 0)
        self.footer.grid_remove() if self.collapsed else self.footer.grid()
        self.fit_sidebar_decor()
        self.focus_alert.configure(text='!' if self.collapsed else tr(self,'Focus needs saving'))
        self.after_idle(self.reflow)

    def open_saved_flashcard(self, saved_card, notice):
        if self.flashcard_page.has_unfinished_work():
            notice.configure(text=tr(self, 'Card saved. Finish your current work in Flashcards before opening this deck.'))
            self.scroll.reveal_if_outside(notice)
            return
        deck_id, card_id, name = saved_card
        notice.configure(text=tr(self, 'Card saved in “{v0}”.', v0=name))
        self.navigate('Flashcards', flashcard_location=(deck_id, card_id))

    def open_topic_flashcards(self, subject_id, topic_id):
        if self.question_bank.importer.saving or self.flashcard_page.importer.saving:
            raise ValueError('Wait for the CSV import to finish before navigating.')
        if self.flashcard_page.has_unfinished_work():
            raise ValueError('Finish your current work in Flashcards before opening decks from the Knowledge Map.')
        snapshot = self.store.topic_decks(subject_id, topic_id)
        self.navigate('Flashcards', flashcard_topic=snapshot)

    def navigate(self, name, *, flashcard_location=None, flashcard_topic=None):
        if self.question_bank.importer.saving or self.flashcard_page.importer.saving:
            (self.flashcard_page.importer if self.flashcard_page.importer.saving else self.question_bank.importer).status.configure(text=tr(self, 'Wait for the CSV import to finish before navigating.'))
            return
        if name == "Help" and (self.current_page == "Help" or self.data_restoring):
            return  # Reading Help keeps its place; restore owns the window until it closes.
        # Help is an ordinary page: leaving a page for Help cancels staged work and
        # confirmations exactly as any other navigation does, and says so.
        closed = self.staged_work_notice() if name == "Help" else None
        self.question_bank.importer.cancel()
        self.flashcard_page.importer.cancel()
        if name not in ("Dashboard", "My Subjects", "Practice Tests", "Flashcards", "Statistics", "AI Tutor", "Settings", "Help"):
            self.show_notice(tr(self, '{v0} will be available in a later version.', v0=name))
            return
        if name != 'Dashboard' and self.focus_room_visible():
            self.focus_room.hide()
        self.practice_page.cancel_explanation()
        self.cancel_focus_reveal()
        self.cancel_focus_discard()
        self.subject_page.cancel_delete()
        self.settings_page.backups.cancel_pending()
        previous = self.current_page
        if name == "Help":
            self.help_origin = previous
        self.current_page = name
        # Before any fallible page read, so a failed refresh never leaves the old page selected.
        self.update_sidebar_selection(name)
        # Keep the widget tree and switch views in the same Tk callback, before loading.
        # Selecting a tab again can refresh its data without unmapping its editors.
        views = {
            "Dashboard": self.focus_room if self.focus_room_visible() else self.content,
            "My Subjects": self.subject_page,
            "Practice Tests": self.practice_page,
            "Flashcards": self.flashcard_page,
            "Statistics": self.statistics_page,
            "AI Tutor": self.tutor_page,
            "Settings": self.settings_page,
        }
        if name == "Help":
            if self.help_page is None:
                self.help_page = HelpPage(self.scroll, self)
                self.help_page.grid(row=0, column=0, sticky="ew", padx=28, pady=28)
            self.show_page_view(self.help_page)
            # Help opens on the topic of the page it was opened from.
            self.help_page.open(previous, closed)
        else:
            self.show_page_view(views[name])
        if name == "Settings":
            self.settings_page.load()
        elif name == "AI Tutor":
            self.tutor_page.load()
        elif name == "Statistics":
            self.statistics_page.load()
        elif name == "Flashcards":
            if flashcard_topic is not None:
                topic, decks = flashcard_topic
                self.flashcard_page.render_decks(decks, topic=topic)
            elif flashcard_location is not None:
                deck_id, card_id = flashcard_location
                self.flashcard_page.open_deck(deck_id, first_card_id=card_id)
            else:
                self.flashcard_page.load()
        elif name == "Practice Tests":
            self.practice_page.load()
        elif name == "My Subjects":
            self.subject_page.render()
        elif name == "Dashboard":
            self.refresh_data()
        self.scroll.scroll_to_top()

    def show_page_view(self, view):
        """Switch persistent views. Leave the already visible view mapped."""
        if view is not self.flashcard_page:
            self.flashcard_page.cancel_flip()
        pages = (self.content, self.subject_page, self.question_bank, self.practice_page,
                 self.flashcard_page, self.statistics_page, self.tutor_page, self.settings_page,
                 self.help_page, self.focus_room)
        for page in pages:
            if page is not None and page is not view and page.winfo_manager():
                page.grid_remove()
        if not view.winfo_manager():
            view.grid()

    def open_question_bank(self, subject_id, *, topic="all"):
        if self.question_bank.importer.saving or self.flashcard_page.importer.saving:
            if topic != "all":
                raise ValueError("Wait for the CSV import to finish before navigating.")
            return
        if topic != "all":
            if self.question_bank.has_unfinished_work():
                # The draft can outlive its subject. Show the retained editor
                # without refreshing it so the user can still copy or cancel it.
                self.show_question_bank()
                self.question_bank.count_label.configure(text=tr(self, 'Finish the current work in Question Bank, then open the topic again.'))
                return
            # Validate and load the filtered snapshot before hiding Statistics.
            self.question_bank.load_subject(subject_id, topic=topic)
        self.flashcard_page.importer.cancel()
        self.cancel_focus_discard()
        if topic == "all":
            try:
                subject = self.store.subject(subject_id)
            except sqlite3.Error:
                if self.question_bank.subject_id != subject_id:
                    self.show_notice(tr(self, 'Could not refresh the question bank. Your draft is kept; reopen Questions to retry.'))
                    return
                # Reopen the retained editor; load_subject owns the read retry notice.
                subject = True
            if subject is None:
                self.navigate("My Subjects")
                self.show_notice(tr(self, 'This subject no longer exists.'))
                return
            self.question_bank.load_subject(subject_id)
        self.show_question_bank()

    def show_question_bank(self):
        self.subject_page.cancel_delete()
        if self.focus_room_visible():
            self.focus_room.hide()
        self.show_page_view(self.question_bank)
        self.current_page = "Question Bank"
        self.update_sidebar_selection("My Subjects")
        self.scroll.scroll_to_top()

    def show_notice(self, text):
        self.notice.configure(text=tr(self,text), text_color=C["hover"])
        if hasattr(self, "subject_page"):
            self.subject_page.status.configure(text=tr(self,text))
        if hasattr(self, "question_bank"):
            self.question_bank.status.configure(text=tr(self,text))

    def save_task(self, key, value):
        try:
            self.store.set_task(key, value)
        except sqlite3.Error:
            self.task_vars[key].set(not value)
            self.show_notice(tr(self, 'Could not save the checklist. Please try again.'))
            return
        self.show_notice(tr(self, 'Checklist saved on this device.'))

    def filter_subjects(self):
        for _, card in self.subject_cards:
            card.destroy()
        self.subject_cards = []
        if self.add_subject_card is not None:
            self.add_subject_card.destroy()
            self.add_subject_card = None
        query = self.query.get().strip()
        subjects = self.store.subjects()
        visible = [s for s in subjects if matches(query, s["name"])]
        self.empty.grid_remove()
        for i,subject in enumerate(visible):
            card=ctk.CTkFrame(self.subject_grid,fg_color=C['card'],corner_radius=18)
            card.grid_columnconfigure(1,weight=1)
            badge=ctk.CTkLabel(card,text=subject['name'][0].upper(),width=42,height=44,
                corner_radius=12,fg_color=C['selected'],text_color=C['hover'],font=self.font(21,True))
            badge.grid(row=0,column=0,rowspan=2,sticky='n',padx=(18,12),pady=(18,0))
            title=self.label(card,subject['name'],18,bold=True,wraplength=250)
            title.grid(row=0,column=1,sticky='ew',padx=(0,18),pady=(18,3))
            topics=tr(self,'{v0} topic' if subject['topic_count']==1 else '{v0} topics',v0=subject['topic_count'])
            questions=tr(self,'{v0} question' if subject['question_count']==1 else '{v0} questions',v0=subject['question_count'])
            meta=self.label(card,tr(self,'{v0} · {v1}',v0=topics,v1=questions),11,'secondary',wraplength=250)
            meta.grid(row=1,column=1,sticky='ew',padx=(0,18),pady=(0,12))
            card.bind('<Configure>',lambda event,labels=(title,meta):[label.configure(
                wraplength=max(120,self.scroll.logical_pixels(event.width)-100)) for label in labels],add='+')
            self.label(card,tr(self,'{v0} session · {v1} min' if subject['session_count']==1 else '{v0} sessions · {v1} min',
                v0=subject['session_count'],v1=subject['study_seconds']//60),12,'secondary').grid(row=2,column=0,columnspan=2,sticky='w',padx=18,pady=(3,14))
            actions=self.frame(card)
            actions.grid(row=3,column=0,columnspan=2,sticky='ew',padx=18,pady=(0,18))
            self.button(actions,tr(self,'Study'),lambda sid=subject['id']:self.start_focus(sid),width=85).pack(side='left',padx=(0,8))
            self.button(actions,tr(self,'Questions'),lambda sid=subject['id']:self.open_question_bank(sid),width=95).pack(side='left')
            self.subject_cards.append((subject['name'],card))
        if visible and not query:
            # Outlined shortcut card, as in the brand concept; opens the real subject form.
            self.add_subject_card=FeedbackButton(self.subject_grid,text='+\n'+tr(self,'Add subject'),
                command=self.open_new_subject,height=150,corner_radius=18,font=self.font(14,True),
                fg_color='transparent',hover_color=C['selected'],press_color=C['secondary_press'],text_color=C['hover'],
                border_width=2,border_color=C['outline'])
        self.layout_subject_cards()
        if not visible:
            message = ('No matching subjects. Try another name.' if subjects
                       else 'No subjects yet. Open My Subjects to create your first one.')
            self.empty.set_message(message, scene=None if subjects else "subjects")
            self.empty.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

    def refresh_data(self):
        subjects = self.store.subjects()
        self.dashboard_subjects = subjects
        self.subject_ids = {s["name"]: s["id"] for s in subjects}
        selected = next((s for s in subjects if s["id"] == self.selected_subject_id), None)
        selected = selected or (subjects[0] if subjects else None)
        self.selected_subject_id = selected["id"] if selected else None
        self.subject_picker.configure(values=list(self.subject_ids),
                                      state="disabled" if self.session_open or not subjects else "normal")
        self.subject_selection.set(selected["name"] if selected else "Add a subject first")
        self.start_button.configure(text=tr(self, 'Start Studying  →' if subjects else 'Create your first subject'))
        self.update_hero()
        self.update_metrics()
        self.filter_subjects()
        self.refresh_rail()
        self.refresh_today()
        if hasattr(self, "subject_page"):
            self.subject_page.render()

    def select_subject(self, name):
        self.selected_subject_id = self.subject_ids.get(name)
        self.update_hero()

    def update_hero(self):
        """Show which saved subject the banner's next focus session belongs to."""
        name = self.session_subject_name if self.session_open else next(
            (s["name"] for s in getattr(self, "dashboard_subjects", []) if s["id"] == self.selected_subject_id), None)
        self.hero_subject.configure(text=tr(self, '{v0} · {v1}', v0=name, v1=tr(self, 'Focus session'))
                                    if name else tr(self, 'Pick a subject to begin.'))

    def staged_work_notice(self):
        """Describe staged work that opening Help will cancel, or None."""
        # Only a preview (or a file still being read for one); template exports are not previews.
        importing = any(panel.preview is not None or (panel.process is not None and panel.kind == 'parse')
                        for panel in (self.question_bank.importer, self.flashcard_page.importer))
        backups = self.settings_page.backups
        # A validator already cancelled by earlier navigation is only draining; do not warn again.
        choosing = backups.pending is not None or (backups.kind == 'validate' and not backups.validation_cancelled)
        if importing and choosing:
            return tr(self, 'Opening Help closed the CSV import preview and the chosen backup. Nothing was imported or restored; choose the files again when you go back.')
        if importing:
            return tr(self, 'Opening Help closed the CSV import preview. Nothing was imported; choose the file again when you go back.')
        if choosing:
            return tr(self, 'Opening Help cancelled the chosen backup. Nothing was restored; choose it again in Settings.')
        return None

    def back_from_help(self):
        """Return to the page Help was opened from through the normal, reloading path."""
        if self.current_page != "Help" or self.data_restoring:
            return
        if self.help_origin == "Question Bank":
            if self.question_bank.subject_id is not None:
                self.open_question_bank(self.question_bank.subject_id)  # Rechecks that the subject still exists.
            else:
                self.navigate("My Subjects")
        elif self.help_origin in ("Dashboard", "My Subjects", "Practice Tests", "Flashcards", "Statistics", "AI Tutor", "Settings"):
            self.navigate(self.help_origin)

    def open_help(self, _event=None):
        """F1, Cmd+? or the macOS Help menu: Help for the page in use."""
        self.navigate("Help")
        return "break"

    def bind_editor_search(self, event):
        # Native Entry/Text shortcuts run before bindings on the root window.
        widget = event.widget
        if isinstance(widget, (tkinter.Entry, tkinter.Text)):
            tags = widget.bindtags()
            if "SOSkuskaSearch" not in tags:
                widget.bindtags(("SOSkuskaSearch", *tags))

    def focus_search(self, _event=None):
        self.cancel_focus_reveal()
        if self.focus_room_visible():
            return "break"
        if self.current_page == "Help":
            self.help_page.search.focus_set()
            self.scroll.reveal_if_outside(self.help_page.search)
            return "break"
        if self.current_page == "Flashcards":
            if self.flashcard_page.view == "deck":
                search = self.flashcard_page.search
                search.focus_set()
                self.scroll.reveal_if_outside(search)
            return "break"
        if self.current_page == "Statistics":
            knowledge = self.statistics_page.knowledge_map
            if knowledge is not None and knowledge.visible():
                knowledge.search.focus_set()
                self.scroll.reveal_if_outside(knowledge.search)
            return "break"
        if self.current_page in ("Practice Tests", "AI Tutor", "Settings"):
            return "break"
        if self.current_page == "Question Bank":
            self.question_bank.search.focus_set()
        else:
            (self.subject_page.search if self.current_page == "My Subjects" else self.search).focus_set()
            if self.current_page=='Dashboard':
                self.scroll.reveal_if_outside(self.subject_header)
        return "break"

    def clear_search(self, _event=None):
        if self.focus_room_visible():
            self.close_focus_room()
            return "break"
        if self.pending_focus_discard:
            self.cancel_focus_discard()
            return "break"
        if self.current_page == "Help":
            self.help_page.query.set("")
            return
        if self.current_page == "Statistics":
            knowledge = self.statistics_page.knowledge_map
            if knowledge is not None and knowledge.visible():
                knowledge.query.set("")
            return
        if self.current_page in ("Practice Tests", "Flashcards", "AI Tutor", "Settings"):
            return
        if self.current_page == "Question Bank":
            self.question_bank.query.set("")
        else:
            (self.subject_page.query if self.current_page == "My Subjects" else self.query).set("")

    def elapsed(self):
        return self.session_seconds + (time.monotonic() - self.running_since if self.running_since is not None else 0)

    def focus_room_visible(self):
        return (self.current_page == 'Dashboard' and self.focus_room is not None
                and bool(self.focus_room.winfo_manager()))

    def open_focus_room(self):
        if self.current_page != 'Dashboard' or self.data_restoring:
            return
        if self.focus_room is None:
            self.focus_room = FocusRoom(self)
        self.cancel_focus_reveal()
        self.cancel_focus_discard()
        self.content.grid_remove()
        self.focus_room.grid(row=0, column=0, sticky='ew', padx=28, pady=28)
        self.focus_room.render()
        self.scroll.scroll_to_top()

    def close_focus_room(self):
        if not self.focus_room_visible():
            return
        self.focus_room.hide()
        self.content.grid()
        self.scroll.scroll_to_top()
        if self.session_save_failed:
            self.schedule_focus_reveal(self.timer_frame, idle=True)
        elif self.recovery_panel.winfo_manager():
            self.schedule_focus_reveal(self.recovery_panel, idle=True)

    def focus_error(self,exc):
        return tr(self,'Could not access saved focus. Retry the action or Refresh recovery.') if isinstance(exc,(sqlite3.Error,OSError)) else tr(self,str(exc))

    def start_focus(self, subject_id=None):
        if self.session_open:
            self.navigate("Dashboard")
            self.show_notice(tr(self, 'A focus session is already open. Use Pause, Resume or Finish.'))
            return
        subject_id = subject_id if subject_id is not None else self.selected_subject_id
        if subject_id is None:
            self.open_new_subject()
            self.show_notice(tr(self, 'Create a subject before starting your first focus session.'))
            return
        try:
            row=self.store.start_focus_checkpoint(subject_id,self.preferences['focus_minutes']*60)
        except (sqlite3.Error,ValueError,OSError) as exc:
            self.refresh_focus_recovery()
            error = self.focus_error(exc)
            self.show_notice(error)
            if self.focus_room_visible():
                self.focus_room.show_start_error(error)
            return
        self.activate_focus(row,recovered=False)
        if self.refresh_pending:return
        self.show_notice(tr(self, 'Focus session started · {v0}',v0=row['subject_name']))

    def activate_focus(self,row,*,recovered):
        self.focus_run_id=row['id']
        self.session_subject_id=row['subject_id'];self.session_subject_name=row['subject_name']
        if row['subject_id'] is not None:self.selected_subject_id=row['subject_id']
        self.focus_target=row['target_seconds'];self.session_seconds=float(row['elapsed_seconds'])
        self.running_since=None if recovered else time.monotonic()
        self.last_checkpoint=time.monotonic();self.session_open=True;self.session_save_failed=False
        self.recovery_record=None;self.pending_focus_discard=False;self.recovery_panel.grid_remove()
        self.focus_retry_label.configure(text='')
        self.focus_alert.grid_remove()
        self.focus_subject_label.configure(text=tr(self,'Focus subject: {v0}',v0=row['subject_name']))
        self.update_hero()
        remaining=max(0,self.focus_target-int(self.elapsed()))
        self.focus_clock.set(remaining,self.focus_target,tr(self,'Paused' if recovered else 'Focus'))
        self.pause_button.configure(text=tr(self,'Resume' if recovered else 'Pause'),state='normal')
        self.timer_frame.grid();self.start_button.configure(state='disabled');self.subject_picker.configure(state='disabled')
        if self.focus_room_visible():
            self.focus_room.render()
        try:self.navigate('Dashboard')
        except sqlite3.Error:self.defer_refresh()

    def cancel_focus_discard(self):
        self.pending_focus_discard=False
        self.discard_focus_button.configure(text=tr(self,'Discard checkpoint'))
        if self.recovery_record is not None:
            row=self.recovery_record
            self.recovery_status.configure(text=tr(self,'{v0} · saved {v1}s of {v2}s. Recover paused or discard. Time while closed is not counted; another window may still own this session.',v0=row['subject_name'],v1=row['elapsed_seconds'],v2=row['target_seconds']))

    def refresh_focus_recovery(self):
        if self.session_open:return
        self.cancel_focus_discard()
        self.recovery_record=None
        self.recover_focus_button.configure(state='disabled')
        self.discard_focus_button.configure(state='disabled')
        self.start_button.configure(state='disabled')
        try:row=self.store.pending_focus()
        except sqlite3.Error:
            self.recovery_status.configure(text=tr(self,'Could not read saved focus. Retry Refresh; no checkpoint was discarded.'))
            self.recovery_panel.grid();self.schedule_focus_reveal(self.recovery_panel);return
        self.recovery_record=row
        if row is None:
            self.recovery_panel.grid_remove();self.start_button.configure(state='normal');return
        self.recover_focus_button.configure(state='normal')
        self.discard_focus_button.configure(state='normal')
        self.cancel_focus_discard()
        self.recovery_panel.grid()
        self.schedule_focus_reveal(self.recovery_panel)

    def recover_focus(self):
        if self.session_open:return
        self.cancel_focus_discard()
        if self.recovery_record is None:self.refresh_focus_recovery();return
        try:row=self.store.claim_focus_checkpoint(self.recovery_record['id'],self.recovery_record['revision'])
        except (sqlite3.Error,ValueError,OSError) as exc:
            self.recovery_status.configure(text=self.focus_error(exc));return
        self.activate_focus(row,recovered=True)
        if self.refresh_pending:return
        self.show_notice(tr(self,'Focus recovered paused. Resume or Finish when ready; app downtime was not counted.'))

    def discard_focus(self):
        if self.session_open:return
        if self.recovery_record is None:self.refresh_focus_recovery();return
        if not self.pending_focus_discard:
            self.pending_focus_discard=True
            self.discard_focus_button.configure(text=tr(self,'Confirm discard'))
            self.recovery_status.configure(text=tr(self,'Discard this saved focus checkpoint? Its uncompleted time will not enter Statistics. Click Confirm discard, or Refresh to cancel.'))
            return
        try:self.store.discard_focus_checkpoint(self.recovery_record['id'],self.recovery_record['revision'])
        except (sqlite3.Error,ValueError,OSError) as exc:
            self.pending_focus_discard=False;self.discard_focus_button.configure(text=tr(self,'Discard checkpoint'))
            self.recovery_status.configure(text=self.focus_error(exc));return
        self.recovery_record=None;self.refresh_focus_recovery()
        self.show_notice(tr(self,'Focus checkpoint discarded. Completed study history is unchanged.'))

    def show_focus_retry(self):
        try:self.navigate('Dashboard')
        except sqlite3.Error:self.defer_refresh()
        self.show_notice(SAVE_RETRY_NOTICE)
        controls = self.focus_room.finish if self.focus_room_visible() else self.timer_frame
        self.schedule_focus_reveal(controls,idle=True)

    def cancel_focus_reveal(self):
        if self.focus_reveal_job is not None:
            self.after_cancel(self.focus_reveal_job)
            self.focus_reveal_job=None

    def schedule_focus_reveal(self,panel,*,idle=False):
        self.cancel_focus_reveal()
        def reveal():
            self.focus_reveal_job=None
            self.reveal_focus_controls(panel)
        self.focus_reveal_job=self.after_idle(reveal) if idle else self.after(160,reveal)

    def reveal_focus_controls(self,panel):
        if self.current_page=='Dashboard' and panel.winfo_ismapped():
            self.scroll.scroll_to_widget(panel)

    def focus_save_failure(self):
        self.pause_button.configure(state='disabled')
        self.focus_retry_label.configure(text=tr(self,SAVE_RETRY_NOTICE))
        self.focus_alert.configure(text='!' if self.collapsed else tr(self,'Focus needs saving'))
        self.focus_alert.grid(row=2,column=0,sticky='ew',padx=12,pady=(8,0))
        self.fit_sidebar_decor()
        self.show_notice(SAVE_RETRY_NOTICE)
        if self.focus_room_visible():
            self.focus_room.render()

    def checkpoint_focus(self):
        elapsed=min(int(self.elapsed()),self.focus_target)
        try:self.store.checkpoint_focus(self.focus_run_id,elapsed)
        except (sqlite3.Error,ValueError):
            self.session_seconds=self.elapsed();self.running_since=None;self.session_save_failed=True
            self.focus_save_failure()
            return False
        self.last_checkpoint=time.monotonic();return True

    def pause_focus(self):
        if self.running_since is not None:
            self.session_seconds=self.elapsed();self.running_since=None
            self.pause_button.configure(text=tr(self,'Resume'))
            self.checkpoint_focus()
        elif self.session_save_failed:
            self.show_notice(SAVE_RETRY_NOTICE)
        elif self.session_open:
            if int(self.session_seconds)>=self.focus_target:self.finish_focus();return
            self.running_since=time.monotonic();self.last_checkpoint=time.monotonic()
            self.pause_button.configure(text=tr(self,'Pause'))
        if self.focus_room_visible():
            self.focus_room.render()

    def finish_focus(self):
        if not self.session_open:
            return False
        elapsed = min(int(self.elapsed()), self.focus_target)
        try:
            result=self.store.add_session(elapsed, self.session_subject_id, self.session_subject_name,focus_run_id=self.focus_run_id)
            elapsed=result["seconds"]
        except (sqlite3.Error,ValueError):
            self.session_seconds = self.elapsed()
            self.running_since = None
            self.session_save_failed = True
            self.focus_save_failure()
            return False
        self.focus_run_id = None
        self.running_since = None
        self.session_seconds = 0.0
        self.session_open = False
        self.session_save_failed = False
        self.session_subject_id = None
        self.session_subject_name = None
        self.timer_frame.grid_remove()
        self.focus_clock.set(self.preferences['focus_minutes']*60,self.preferences['focus_minutes']*60,tr(self,'Focus session'))
        self.focus_alert.grid_remove()
        self.focus_retry_label.configure(text="")
        self.start_button.configure(state="normal")
        if self.focus_room_visible():
            self.focus_room.session_saved(elapsed, self.focus_target)
        if elapsed:
            try:
                self.store.set_task("focus", True)
                self.task_vars["focus"].set(True)
            except sqlite3.Error:
                pass  # The session itself has already been committed successfully.
        self.show_notice(tr(self, 'Session saved · {v0}m {v1:02d}s of focused study.', v0=elapsed // 60, v1=elapsed % 60))
        try:
            self.refresh_data()
        except sqlite3.Error:
            self.defer_refresh()
        else:
            self.refresh_pending = False
        return True

    def defer_refresh(self):
        self.refresh_pending = True
        # A refresh retry must never obscure an unsaved session's required action.
        self.show_notice(SAVE_RETRY_NOTICE if self.session_save_failed else REFRESH_RETRY_NOTICE)

    def update_metrics(self):
        summary = self.store.summary()
        minutes = summary["seconds"] // 60
        values = [tr(self,'{v0}h {v1:02d}m',v0=minutes//60,v1=minutes%60), str(summary["sessions"]),
                  tr(self,'{v0} day' if summary['streak']==1 else '{v0} days',v0=summary['streak']), str(summary["subjects"])]
        for label, value in zip(self.metric_values, values):
            label.configure(text=value)
        self.saved_today_seconds = summary["today_seconds"]
        self.update_goal()

    def update_goal(self):
        goal = self.preferences["daily_goal_minutes"]
        self.goal.configure(text=tr(self, '{v0} / {v1} min', v0=self.saved_today_seconds // 60, v1=goal))
        self.goal_bar.set(min(self.saved_today_seconds / (goal * 60), 1))

    def validate_preferences_change(self, fields):
        tutor = self.tutor_page
        if any(fields[key] != self.preferences[key] for key in AI_KEYS) and tutor.task is not None:
            raise ValueError("Wait for or stop the Tutor request before changing AI preferences.")
        if any(fields[key] != self.preferences[key] for key in AI_KEYS) and generation_busy(self):
            raise ValueError("Wait for or stop AI generation before changing AI preferences.")
        if (fields["ollama_endpoint"] != self.preferences["ollama_endpoint"] and tutor.turns
                and fields["ollama_endpoint"] != (tutor.conversation_endpoint or tutor.connected_endpoint)):
            raise ValueError("Start a New chat in AI Tutor before saving a different server.")

    def apply_preferences(self, saved):
        previous = self.preferences
        self.preferences = dict(saved)
        if not self.session_open:
            self.focus_target = saved["focus_minutes"] * 60
            self.focus_clock.set(self.focus_target,self.focus_target,tr(self,'Focus session'))
        self.update_goal()
        self.tutor_page.apply_preferences(saved, previous)
        refresh_generator_destinations(self)
        if saved["appearance_mode"] != previous["appearance_mode"]:
            apply_appearance(saved["appearance_mode"])

    def tick(self):
        try:
            if self.data_restoring:
                return
            if self.session_open:
                remaining = max(0, self.focus_target - int(self.elapsed()))
                self.focus_clock.set(remaining,self.focus_target,tr(self,'Paused' if self.running_since is None else 'Focus'))
                if remaining == 0 and self.running_since is not None:
                    self.finish_focus()
                elif self.running_since is not None and time.monotonic()-self.last_checkpoint>=5:
                    self.checkpoint_focus()
            if self.focus_room_visible():
                self.focus_room.render()
            today = date.today()
            day_changed = today != self.active_day
            if day_changed or self.refresh_pending:
                # Daily state changes only after successful reads. Post-save refresh
                # retries are independent of the date and never repeat the write.
                retrying = self.refresh_pending
                tasks = {key: self.store.task(key) for key in self.task_vars} if day_changed else {}
                self.refresh_data()
                for key, value in tasks.items():
                    self.task_vars[key].set(value)
                self.date_label.configure(text=self.display_date(today))
                self.active_day = today
                self.refresh_pending = False
                if retrying and not self.session_save_failed:
                    self.show_notice(tr(self, 'Dashboard refreshed.'))
        except sqlite3.Error:
            self.defer_refresh()
        finally:
            self.after(250, self.tick)

    def close(self):
        if self.settings_page.schedule.busy:
            self.backup_notice.configure(text=tr(self,'Daily backup is running. Please wait before closing.'))
            self.backup_notice.grid(row=1,column=0,columnspan=2,sticky='ew',padx=12,pady=6)
            return
        if self.question_bank.importer.saving or self.flashcard_page.importer.saving:
            (self.flashcard_page.importer if self.flashcard_page.importer.saving else self.question_bank.importer).status.configure(text=tr(self, 'Wait for the CSV import to finish before closing.'))
            return
        if self.settings_page.backups.busy:
            self.settings_page.backups.status.configure(text=tr(self, 'Wait for the database operation to finish before closing.'))
            return
        self.settings_page.backups.cancel_pending()
        if self.session_open and not self.finish_focus():
            self.show_focus_retry()
            return
        if not self.tutor_page.prepare_close():
            self.navigate("AI Tutor")
            return
        self.tutor_page.shutdown()
        # Cancel AI drafting without joining its worker on the Tk thread.
        shutdown_generators(self)
        self.store.close()
        self.destroy()

    def destroy(self):
        try:
            self.cancel_sidebar_transition()
            super().destroy()
        finally:
            if getattr(self, '_gc_installed', False):
                self._gc_installed = False
                main_thread_gc.uninstall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SOSkúška native desktop Dashboard")
    parser.add_argument("--data", type=Path, help="Override the local SQLite database path")
    args = parser.parse_args()
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    try:
        Dashboard(args.data).mainloop()
    except (sqlite3.Error, ValueError) as exc:
        report_startup_error(exc)
        raise SystemExit(1) from None
