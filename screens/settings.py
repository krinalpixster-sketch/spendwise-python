"""
Dedicated Full-Screen Settings Screen (Python / Kivy Edition).
Includes Light/Dark theme switcher, Privacy Mode, App Lock toggle,
Monthly Target Budget, CSV Export, Reset All Transactions, and footer version.
"""

import csv
import os

from kivy.app import App
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from screens.widgets import PillButton, RoundedCard, show_fintech_modal
from sms_parser import extract_bank_source
from ui_theme import format_inr, get_palette


class SettingsScreen(Screen):
    def on_enter(self, *_):
        self.render()

    def render(self):
        self.clear_widgets()
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        db = app.db

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p["bg"])
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda _, v: setattr(self._bg, "pos", v), size=lambda _, v: setattr(self._bg, "size", v))

        bar = BoxLayout(size_hint_y=None, height=dp(54), padding=[dp(16), dp(8)], spacing=dp(10))
        btn_back = PillButton(text="< Back", bg_color=p["surface"], text_color=p["text_primary"], border_color=p["border"], size_hint=(None, 1), width=dp(78), font_size=dp(12))
        btn_back.bind(on_release=lambda *_: setattr(app.sm, "current", "dashboard"))
        lbl_title = Label(text="Settings", color=p["text_primary"], font_size=dp(20), bold=True, halign="left")
        lbl_title.bind(size=lbl_title.setter("text_size"))
        bar.add_widget(btn_back)
        bar.add_widget(lbl_title)
        root.add_widget(bar)

        scroll = ScrollView(do_scroll_x=False, bar_width=0)
        body = BoxLayout(orientation="vertical", padding=[dp(18), dp(8), dp(18), dp(24)], spacing=dp(14), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        # 1. Appearance
        c_theme = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(10), size_hint_y=None, height=dp(106))
        c_theme.add_widget(Label(text="APP THEME", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))
        t_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(42))
        for mode_id, mode_lbl in (("light", "Light Mode"), ("dark", "Dark Mode")):
            active = app.theme_mode == mode_id
            btn_m = PillButton(
                text=mode_lbl,
                bg_color=p["accent_indigo"] if active else p["bg"],
                text_color=p["white"] if active else p["text_primary"],
                border_color=None if active else p["border"],
                font_size=dp(13),
            )
            btn_m.bind(on_release=lambda _, m=mode_id: (app.set_theme_mode(m), self.render()))
            t_row.add_widget(btn_m)
        c_theme.add_widget(t_row)
        body.add_widget(c_theme)

        # 2. Preferences & Privacy
        c_pref = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(10), size_hint_y=None, height=dp(212))
        c_pref.add_widget(Label(text="PREFERENCES & PRIVACY", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))

        btn_priv = PillButton(
            text=f"Privacy Mode: {'ON (Rs. ******)' if app.privacy_mode else 'OFF'}",
            bg_color=p["bg"],
            text_color=p["accent_emerald"] if app.privacy_mode else p["text_primary"],
            border_color=p["border"],
            size_hint_y=None,
            height=dp(42),
            font_size=dp(13),
        )
        btn_priv.bind(on_release=lambda *_: (app.set_privacy_mode(not app.privacy_mode), self.render()))
        c_pref.add_widget(btn_priv)

        btn_lock = PillButton(
            text=f"App Lock (Fingerprint / PIN): {'ON' if app.app_lock_enabled else 'OFF'}",
            bg_color=p["bg"],
            text_color=p["accent_indigo"] if app.app_lock_enabled else p["text_primary"],
            border_color=p["border"],
            size_hint_y=None,
            height=dp(42),
            font_size=dp(13),
        )
        btn_lock.bind(on_release=lambda *_: (app.set_app_lock(not app.app_lock_enabled), self.render()))
        c_pref.add_widget(btn_lock)

        btn_bgt = PillButton(
            text=f"Monthly Target Budget: {format_inr(db.get_budget(), False, 0)}  (Edit)",
            bg_color=p["bg"],
            text_color=p["text_primary"],
            border_color=p["border"],
            size_hint_y=None,
            height=dp(42),
            font_size=dp(13),
        )
        btn_bgt.bind(on_release=lambda *_: self._prompt_budget())
        c_pref.add_widget(btn_bgt)
        body.add_widget(c_pref)

        # 3. Data & Statements
        c_data = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(10), size_hint_y=None, height=dp(160))
        c_data.add_widget(Label(text="DATA & STATEMENTS", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))

        btn_csv = PillButton(text="Export Statement (CSV)", bg_color=p["bg"], text_color=p["accent_indigo"], border_color=p["border"], size_hint_y=None, height=dp(42), font_size=dp(13))
        btn_csv.bind(on_release=lambda *_: self._export_csv())
        c_data.add_widget(btn_csv)

        btn_rst = PillButton(text="Reset All Transactions", bg_color=p["bg"], text_color=p["accent_rose"], border_color=p["border"], size_hint_y=None, height=dp(42), font_size=dp(13))
        btn_rst.bind(on_release=lambda *_: self._confirm_reset())
        c_data.add_widget(btn_rst)
        body.add_widget(c_data)

        # 4. Version Footer (Clean centered v3.3.1-py)
        body.add_widget(Label(text="v3.3.1-py", color=p["text_muted"], bold=True, font_size=dp(13), size_hint_y=None, height=dp(40)))

        scroll.add_widget(body)
        root.add_widget(scroll)
        self.add_widget(root)

    def _prompt_budget(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(46))
        et = TextInput(text=str(int(app.db.get_budget())), input_filter="float", multiline=False, size_hint_y=None, height=dp(42))
        box.add_widget(et)

        def _save():
            try:
                val = float(et.text.strip())
                if val > 0:
                    app.db.set_budget(val)
                    self.render()
            except ValueError:
                pass

        show_fintech_modal(p, "Monthly Target Budget (Rs.)", box, [("Cancel", "secondary", None), ("Save", "primary", _save)])

    def _export_csv(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        expenses = app.db.get_expenses_by_month("ALL")
        out_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SpendWise_Statement.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Date", "Merchant", "Category", "Bank_Source", "Amount_INR", "Raw_SMS"])
            for e in expenses:
                writer.writerow([e.id, e.date, e.title, e.category, extract_bank_source(e.raw_sms), e.amount, e.raw_sms])
        msg = Label(text=f"Exported {len(expenses)} transactions to:\n{out_path}", color=p["text_secondary"], font_size=dp(12), size_hint_y=None, height=dp(60))
        msg.bind(size=msg.setter("text_size"))
        show_fintech_modal(p, "CSV Exported", msg, [("OK", "primary", None)])

    def _confirm_reset(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        msg = Label(text="Permanently clear all recorded transactions? This cannot be undone.", color=p["text_secondary"], font_size=dp(13), size_hint_y=None, height=dp(50))
        msg.bind(size=msg.setter("text_size"))
        show_fintech_modal(
            p,
            "Reset History?",
            msg,
            [
                ("Cancel", "secondary", None),
                ("Clear Everything", "danger", lambda: (app.db.clear_all_expenses(), self.render())),
            ],
        )
