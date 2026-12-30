"""Compact daily focus chart rendered from a Statistics report snapshot."""

import tkinter as tk

import customtkinter as ctk

from theme import COLORS as C

PLOT_HEIGHT = 132


class DailyFocusChart(tk.Frame):
    def __init__(self, parent, app, days, selected_day, on_select):
        # A native focus target gives the entire chart one stop in the Tab order.
        super().__init__(parent, takefocus=True, borderwidth=0, highlightthickness=0)
        self.app = app
        self.days = days
        self.on_select = on_select
        self.selected = None
        self.outline = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=0)
        self.outline.pack(fill="both", expand=True)
        plot = ctk.CTkFrame(self.outline, height=PLOT_HEIGHT, fg_color=C["card"], corner_radius=0)
        plot.pack(fill="x", padx=4, pady=(4, 0))
        plot.grid_propagate(False)
        plot.grid_rowconfigure(0, weight=1)
        maximum = max((day["seconds"] for day in days), default=0) or 1
        self.columns = []
        for index, day in enumerate(days):
            plot.grid_columnconfigure(index, weight=1, uniform="day")
            column = ctk.CTkFrame(plot, width=0, fg_color=C["raised"], corner_radius=0)
            column.grid(row=0, column=index, sticky="nsew", padx=1)
            self.columns.append(column)
            column.bind("<Button-1>", lambda event, index=index: self.click(index))
            if day["seconds"]:
                bar = ctk.CTkFrame(column, fg_color=C["accent"], corner_radius=0)
                # Keep very short focus sessions visible even beside a much longer day.
                visible_height = max(1 / PLOT_HEIGHT, day["seconds"] / maximum)
                bar.place(relx=0.5, rely=1, relwidth=0.64, relheight=visible_height, anchor="s")
                bar.bind("<Button-1>", lambda event, index=index: self.click(index))
        axis = ctk.CTkFrame(self.outline, height=1, fg_color=C["border"], corner_radius=0)
        axis.pack(fill="x", padx=4)
        dates = ctk.CTkFrame(self.outline, fg_color=C["card"], corner_radius=0)
        dates.pack(fill="x", padx=6, pady=(2, 4))
        first_date = app.label(dates, days[0]["day"], 11, color="secondary")
        last_date = app.label(dates, days[-1]["day"], 11, color="secondary")
        self.date_labels = (first_date, last_date)
        first_date.pack(side="left")
        last_date.pack(side="right")
        self.bind("<Left>", lambda event: self.select(self.selected - 1))
        self.bind("<Right>", lambda event: self.select(self.selected + 1))
        self.bind("<FocusIn>", self.show_focus)
        self.bind("<FocusOut>", lambda event: self.outline.configure(border_width=0))
        selected = next((index for index, day in enumerate(days) if day["day"] == selected_day), len(days) - 1)
        self.select(selected)

    def click(self, index):
        self.focus_set()
        self.select(index)

    def show_focus(self, event):
        self.outline.configure(border_width=2, border_color=C["outline"])
        self.app.scroll.reveal_if_outside(self.master)

    def select(self, index):
        if 0 <= index < len(self.days) and index != self.selected:
            if self.selected is not None:
                self.columns[self.selected].configure(fg_color=C["raised"], border_width=0)
            self.selected = index
            self.columns[index].configure(fg_color=C["selected"], border_color=C["accent"], border_width=2)
            self.on_select(self.days[index])
        return "break"
