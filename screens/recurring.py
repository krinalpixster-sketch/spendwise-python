"""
Recurring Bills & Subscriptions Screen (Python / Kivy Edition).
Tracks fixed monthly bills and auto-suggests repeat merchants from SQLite history.
"""

from collections import defaultdict
from datetime import datetime

from kivy.app import App
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from screens.widgets import PillButton, RoundedCard, show_fintech_modal
from sms_parser import CATEGORIES
from ui_theme import format_inr, get_palette


class RecurringScreen(Screen):
    def on_enter(self, *_):
        self.render()

    def render(self):
        self.clear_widgets()
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        priv = app.privacy_mode
        db = app.db

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p["bg"])
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda _, v: setattr(self._bg, "pos", v), size=lambda _, v: setattr(self._bg, "size", v))

        bar = BoxLayout(size_hint_y=None, height=dp(54), padding=[dp(16), dp(8)], spacing=dp(10))
        btn_back = PillButton(text="< Back", bg_color=p["surface"], text_color=p["text_primary"], border_color=p["border"], size_hint=(None, 1), width=dp(78), font_size=dp(12))
        btn_back.bind(on_release=lambda *_: setattr(app.sm, "current", "dashboard"))
        lbl_title = Label(text="Recurring Bills", color=p["text_primary"], font_size=dp(20), bold=True, halign="left")
        lbl_title.bind(size=lbl_title.setter("text_size"))
        btn_add = PillButton(text="+ Add Bill", bg_color=p["accent_indigo"], text_color=p["white"], size_hint=(None, 1), width=dp(96), font_size=dp(12))
        btn_add.bind(on_release=lambda *_: self._prompt_add_bill())
        bar.add_widget(btn_back)
        bar.add_widget(lbl_title)
        bar.add_widget(btn_add)
        root.add_widget(bar)

        scroll = ScrollView(do_scroll_x=False, bar_width=0)
        body = BoxLayout(orientation="vertical", padding=[dp(18), dp(10), dp(18), dp(24)], spacing=dp(12), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        bills = db.get_all_recurring_bills()
        total = db.get_total_recurring_bills()

        hero = RoundedCard(bg_color=p["hero_start"], border_color=p["border"], radius_dp=22, orientation="vertical", padding=dp(18), spacing=dp(6), size_hint_y=None, height=dp(104))
        hero.add_widget(Label(text="MONTHLY FIXED BILLS", color=p["text_secondary"], font_size=dp(11), bold=True))
        hero.add_widget(Label(text=format_inr(total, priv, 0), color=p["text_primary"], font_size=dp(26), bold=True))
        hero.add_widget(Label(text=f"{len(bills)} active subscriptions & bills", color=p["text_secondary"], font_size=dp(12)))
        body.add_widget(hero)

        if not bills:
            empty = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=18, padding=dp(18), size_hint_y=None, height=dp(72))
            empty.add_widget(Label(text="No recurring bills added yet. Tap '+ Add Bill' above!", color=p["text_secondary"], font_size=dp(13)))
            body.add_widget(empty)
        else:
            today_day = datetime.now().day
            for b in bills:
                row = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=18, padding=[dp(14), dp(10)], spacing=dp(10), size_hint_y=None, height=dp(64))
                info = BoxLayout(orientation="vertical")
                info.add_widget(Label(text=b.title, color=p["text_primary"], bold=True, font_size=dp(14)))
                days_left = b.due_day - today_day
                due_txt = "Due Today!" if days_left == 0 else (f"Due in {days_left}d (Day {b.due_day})" if 0 < days_left <= 3 else f"Monthly Day {b.due_day}")
                info.add_widget(Label(text=f"{due_txt}  |  {b.category}", color=p["accent_amber"] if 0 <= days_left <= 3 else p["text_secondary"], font_size=dp(11)))
                row.add_widget(info)
                row.add_widget(Label(text=format_inr(b.amount, priv, 0), color=p["text_primary"], bold=True, font_size=dp(14), size_hint_x=None, width=dp(90)))
                btn_del = PillButton(text="X", bg_color=p["bg"], text_color=p["accent_rose"], border_color=p["border"], size_hint=(None, None), size=(dp(34), dp(34)), pos_hint={"center_y": 0.5})
                btn_del.bind(on_release=lambda _, bid=b.id: (db.delete_recurring_bill(bid), self.render()))
                row.add_widget(btn_del)
                body.add_widget(row)

        # Auto-detected repeat merchants
        grouped = defaultdict(list)
        for e in db.get_expenses_by_month("ALL"):
            if e.title.strip():
                grouped[e.title.strip().lower()].append(e)
        existing_names = {b.title.lower() for b in bills}
        repeats = [grp[0] for k, grp in grouped.items() if len(grp) >= 2 and k not in existing_names][:5]
        if repeats:
            body.add_widget(Label(text="DETECTED REPEAT MERCHANTS", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(24)))
            for exp in repeats:
                s_row = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=16, padding=[dp(14), dp(8)], spacing=dp(8), size_hint_y=None, height=dp(56))
                s_row.add_widget(Label(text=f"{exp.title} (~{format_inr(exp.amount, priv, 0)})", color=p["text_primary"], font_size=dp(13), bold=True))
                btn_track = PillButton(text="+ Track", bg_color=p["bg"], text_color=p["accent_indigo"], border_color=p["border"], size_hint=(None, 1), width=dp(76), font_size=dp(12))
                btn_track.bind(on_release=lambda _, e=exp: self._prompt_add_bill(e.title, e.category, e.amount))
                s_row.add_widget(btn_track)
                body.add_widget(s_row)

        scroll.add_widget(body)
        root.add_widget(scroll)
        self.add_widget(root)

    def _prompt_add_bill(self, title_val="", cat_val=CATEGORIES[4], amt_val=0.0):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, height=dp(190))
        et_title = TextInput(text=title_val, hint_text="Bill name (Netflix, Wi-Fi, Rent)", multiline=False, size_hint_y=None, height=dp(40))
        et_amt = TextInput(text=str(int(round(amt_val))) if amt_val > 0 else "", hint_text="Amount (Rs.)", input_filter="float", multiline=False, size_hint_y=None, height=dp(40))
        et_day = TextInput(text="5", hint_text="Due day (1-31)", input_filter="int", multiline=False, size_hint_y=None, height=dp(40))
        sp_cat = Spinner(text=cat_val if cat_val in CATEGORIES else CATEGORIES[4], values=CATEGORIES, size_hint_y=None, height=dp(40))
        for w in (et_title, et_amt, et_day, sp_cat):
            box.add_widget(w)

        def _save():
            t = et_title.text.strip()
            try:
                a = float(et_amt.text.strip())
                d = max(1, min(31, int(et_day.text.strip() or "1")))
            except ValueError:
                return
            if t and a > 0:
                app.db.insert_recurring_bill(t, sp_cat.text, a, d)
                self.render()

        show_fintech_modal(p, "Add Recurring Bill", box, [("Cancel", "secondary", None), ("Save", "primary", _save)])
