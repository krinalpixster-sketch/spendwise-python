"""
Dedicated Insights Screen (Python / Kivy Edition).
Displays real SQLite data:
1. Month-vs-Month Comparison
2. Month-End Spending Forecast
3. Weekly Day-of-Week Bar Chart (Mon - Sun)
4. Top 5 Merchants Leaderboard
5. Recurring Bills & Subscriptions link
"""

import calendar
from collections import defaultdict
from datetime import datetime

from kivy.app import App
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from screens.widgets import IconPillButton, PillButton, RoundedCard, SleekProgressBar
from ui_theme import format_inr, get_palette


class InsightsScreen(Screen):
    def on_enter(self, *_):
        self.render()

    def render(self):
        self.clear_widgets()
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        priv = app.privacy_mode
        db = app.db

        dash = app.sm.get_screen("dashboard")
        curr_ym = datetime.now().strftime("%Y-%m")
        sel_ym = curr_ym if dash.selected_month == "ALL" else dash.selected_month

        root = BoxLayout(orientation="vertical")
        with root.canvas.before:
            Color(*p["bg"])
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda _, v: setattr(self._bg, "pos", v), size=lambda _, v: setattr(self._bg, "size", v))

        # Top Bar
        bar = BoxLayout(size_hint_y=None, height=dp(56), padding=[dp(16), dp(8)], spacing=dp(12))
        btn_back = IconPillButton(
            icon_name="back",
            bg_color=p["surface"],
            icon_color=p["text_primary"],
            border_color=p["border"],
            radius_dp=14,
            icon_size_dp=17,
            size_hint=(None, 1),
            width=dp(42),
        )
        btn_back.bind(on_release=lambda *_: setattr(app.sm, "current", "dashboard"))
        lbl_title = Label(text="Insights", color=p["text_primary"], font_size=dp(21), bold=True, halign="left")
        lbl_title.bind(size=lbl_title.setter("text_size"))
        month_lbl = datetime.strptime(sel_ym, "%Y-%m").strftime("%b %Y")
        pill_m = RoundedCard(bg_color=p["accent_soft"], border_color=None, radius_dp=12, size_hint=(None, 1), width=dp(84))
        pill_m.add_widget(Label(text=month_lbl, color=p["accent_indigo"], bold=True, font_size=dp(12)))
        bar.add_widget(btn_back)
        bar.add_widget(lbl_title)
        bar.add_widget(pill_m)
        root.add_widget(bar)

        scroll = ScrollView(do_scroll_x=False, bar_width=0)
        body = BoxLayout(orientation="vertical", padding=[dp(18), dp(8), dp(18), dp(24)], spacing=dp(14), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        # 1. Month-vs-Month
        dt_sel = datetime.strptime(sel_ym, "%Y-%m")
        prev_year = dt_sel.year - 1 if dt_sel.month == 1 else dt_sel.year
        prev_month = 12 if dt_sel.month == 1 else dt_sel.month - 1
        prev_ym = f"{prev_year}-{prev_month:02d}"

        curr_spent = db.get_total_spent_by_month(sel_ym)
        prev_spent = db.get_total_spent_by_month(prev_ym)
        prev_lbl = datetime.strptime(prev_ym, "%Y-%m").strftime("%b %Y")

        c_mom = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(8), size_hint_y=None, height=dp(135))
        c_mom.add_widget(Label(text=f"MONTH-VS-MONTH ({month_lbl} vs {prev_lbl})", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))
        c_mom.add_widget(Label(text=f"This Month: {format_inr(curr_spent, priv, 0)}   |   Last Month: {format_inr(prev_spent, priv, 0)}", color=p["text_primary"], font_size=dp(14), bold=True, size_hint_y=None, height=dp(24)))
        max_m = max(curr_spent, prev_spent, 1.0)
        c_mom.add_widget(SleekProgressBar(track_color=p["track"], fill_color=p["accent_indigo"], progress=curr_spent / max_m, size_hint_y=None, height=dp(8)))
        c_mom.add_widget(SleekProgressBar(track_color=p["track"], fill_color=p["text_muted"], progress=prev_spent / max_m, size_hint_y=None, height=dp(8)))
        if prev_spent <= 0:
            mom_msg = f"No expenses recorded in {prev_lbl} to compare against."
            mom_col = p["text_secondary"]
        else:
            diff = curr_spent - prev_spent
            pct = abs(diff / prev_spent * 100)
            if diff <= 0:
                mom_msg = f"{pct:.0f}% less than {prev_lbl} (Saved {format_inr(abs(diff), priv, 0)})"
                mom_col = p["accent_emerald"]
            else:
                mom_msg = f"{pct:.0f}% more than {prev_lbl} (+{format_inr(diff, priv, 0)})"
                mom_col = p["accent_rose"]
        c_mom.add_widget(Label(text=mom_msg, color=mom_col, font_size=dp(12), bold=True, size_hint_y=None, height=dp(22)))
        body.add_widget(c_mom)

        # 2. Month-End Forecast
        budget = db.get_budget()
        total_days = calendar.monthrange(dt_sel.year, dt_sel.month)[1]
        is_curr = sel_ym == curr_ym
        elapsed = max(1, datetime.now().day) if is_curr else total_days
        daily_pace = curr_spent / elapsed
        projected = daily_pace * total_days if is_curr else curr_spent

        c_fc = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(8), size_hint_y=None, height=dp(120))
        c_fc.add_widget(Label(text="MONTH-END SPENDING FORECAST", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))
        c_fc.add_widget(Label(text=f"Projected: {format_inr(projected, priv, 0)}  (Pace: {format_inr(daily_pace, priv, 0)}/day)", color=p["text_primary"], font_size=dp(15), bold=True, size_hint_y=None, height=dp(26)))
        fc_col = p["accent_emerald"] if projected <= budget else p["accent_rose"]
        c_fc.add_widget(SleekProgressBar(track_color=p["track"], fill_color=fc_col, progress=(projected / budget if budget > 0 else 0), size_hint_y=None, height=dp(8)))
        fc_msg = f"Within Budget by {format_inr(budget - projected, priv, 0)}" if projected <= budget else f"Projected Over Budget by {format_inr(projected - budget, priv, 0)}"
        c_fc.add_widget(Label(text=fc_msg, color=fc_col, font_size=dp(12), bold=True, size_hint_y=None, height=dp(22)))
        body.add_widget(c_fc)

        # 3. Mon-Sun Weekly Bar Chart
        expenses = db.get_expenses_by_month(sel_ym)
        day_totals = [0.0] * 7
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for e in expenses:
            if e.date and len(e.date) >= 10:
                try:
                    wd = datetime.strptime(e.date[:10], "%Y-%m-%d").weekday()
                    day_totals[wd] += e.amount
                except ValueError:
                    pass
        max_day = max(day_totals) if any(day_totals) else 1.0
        peak_idx = day_totals.index(max(day_totals))
        wd_sum = sum(day_totals[:5])
        we_sum = sum(day_totals[5:])
        tot_w = wd_sum + we_sum

        c_wk = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(8), size_hint_y=None, height=dp(185))
        c_wk.add_widget(Label(text=f"WEEKLY PATTERN (Peak: {day_names[peak_idx] if any(day_totals) else '-'})", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))
        bars_row = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(105))
        for i in range(7):
            col_box = BoxLayout(orientation="vertical", spacing=dp(4))
            ratio = (day_totals[i] / max_day) if any(day_totals) else 0.0
            bar_w = Widget()
            bar_col = p["accent_indigo"] if (i == peak_idx and any(day_totals)) else (p["accent_cyan"] if i >= 5 else p["accent_emerald"])
            if day_totals[i] <= 0:
                bar_col = p["track"]

            def _draw_bar(w, *_ , r=ratio, c=bar_col):
                w.canvas.clear()
                h = max(dp(6), w.height * r)
                with w.canvas:
                    Color(*c)
                    RoundedRectangle(pos=(w.x + dp(6), w.y), size=(max(dp(10), w.width - dp(12)), h), radius=[dp(5)])

            bar_w.bind(pos=_draw_bar, size=_draw_bar)
            col_box.add_widget(bar_w)
            col_box.add_widget(Label(text=day_names[i], color=p["text_primary"] if i == peak_idx else p["text_secondary"], font_size=dp(11), size_hint_y=None, height=dp(18)))
            bars_row.add_widget(col_box)
        c_wk.add_widget(bars_row)

        wd_pct = round(wd_sum / tot_w * 100) if tot_w > 0 else 0
        we_pct = 100 - wd_pct if tot_w > 0 else 0
        c_wk.add_widget(Label(text=f"Weekdays: {wd_pct}% ({format_inr(wd_sum, priv, 0)})   |   Weekends: {we_pct}% ({format_inr(we_sum, priv, 0)})", color=p["text_secondary"], font_size=dp(11), size_hint_y=None, height=dp(20)))
        body.add_widget(c_wk)

        # 4. Top 5 Merchants Leaderboard
        merch_map = defaultdict(lambda: [0.0, 0])
        for e in expenses:
            name = e.title.strip() or "Unknown"
            merch_map[name][0] += e.amount
            merch_map[name][1] += 1
        top_merchants = sorted(merch_map.items(), key=lambda kv: kv[1][0], reverse=True)[:5]

        c_top = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=20, orientation="vertical", padding=dp(16), spacing=dp(8), size_hint_y=None)
        c_top.bind(minimum_height=c_top.setter("height"))
        c_top.add_widget(Label(text="TOP MERCHANTS LEADERBOARD", color=p["text_secondary"], font_size=dp(11), bold=True, size_hint_y=None, height=dp(20)))
        if not top_merchants:
            c_top.add_widget(Label(text="No merchant data yet.", color=p["text_secondary"], font_size=dp(13), size_hint_y=None, height=dp(28)))
        else:
            top_val = top_merchants[0][1][0]
            for idx, (m_name, (m_total, m_cnt)) in enumerate(top_merchants, start=1):
                c_top.add_widget(Label(text=f"#{idx}  {m_name} ({m_cnt} txns)  -  {format_inr(m_total, priv, 0)}", color=p["text_primary"], font_size=dp(13), bold=True, size_hint_y=None, height=dp(22)))
                c_top.add_widget(SleekProgressBar(track_color=p["track"], fill_color=p["accent_indigo"] if idx == 1 else p["accent_cyan"], progress=m_total / max(1.0, top_val), size_hint_y=None, height=dp(6)))
        body.add_widget(c_top)

        # 5. Recurring Bills Link Card
        bills = db.get_all_recurring_bills()
        bills_total = db.get_total_recurring_bills()
        btn_rec = PillButton(
            text=f"Recurring Bills: {format_inr(bills_total, priv, 0)} / month ({len(bills)} active)  -  Manage >",
            bg_color=p["surface"],
            text_color=p["accent_indigo"],
            border_color=p["border"],
            size_hint_y=None,
            height=dp(48),
            font_size=dp(13),
        )
        btn_rec.bind(on_release=lambda *_: setattr(app.sm, "current", "recurring"))
        body.add_widget(btn_rec)

        scroll.add_widget(body)
        root.add_widget(scroll)
        self.add_widget(root)
