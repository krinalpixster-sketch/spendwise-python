"""
Main SpendWise Dashboard Screen (Python / Kivy Edition).
Modern Neo-Bank UI with:
- Eye/Eye-Off icon privacy toggle & Month picker
- Hero Balance Card + Daily Safe Limit
- Micro-Spends & Zero-Spend Days metrics
- Quick Action icon tiles & Search bar
- Swipe-left to Delete transaction rows (with 5s Undo banner) & Tap for Receipt
- Modern Floating Pill Bottom Navigation with VectorIcons
"""

import calendar
import random
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView

from screens.widgets import (
    FintechSpinner,
    FintechTextInput,
    IconPillButton,
    PillButton,
    RoundedCard,
    SleekProgressBar,
    SwipeableTransactionRow,
    VectorIcon,
    show_fintech_modal,
)
from sms_parser import CATEGORIES, extract_bank_source, get_category_tag, parse_sms
from ui_theme import format_inr, get_palette


class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selected_month = datetime.now().strftime("%Y-%m")
        self.selected_category = "All"
        self.search_query = ""
        self.last_deleted = None
        self._undo_event = None

    def on_enter(self, *_):
        self.refresh_ui()

    def refresh_ui(self):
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

        scroll = ScrollView(do_scroll_x=False, bar_width=0)
        body = BoxLayout(orientation="vertical", padding=[dp(16), dp(14), dp(16), dp(18)], spacing=dp(14), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        # --- 1. TOP HEADER (With Eye Icon Privacy Toggle) ---
        header = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        title_box = BoxLayout(orientation="vertical", spacing=dp(1))
        lbl_app = Label(text="SpendWise", color=p["text_primary"], font_size=dp(21), bold=True, halign="left", valign="middle")
        lbl_app.bind(size=lbl_app.setter("text_size"))
        lbl_sub = Label(text="Smart Financial Ledger", color=p["text_secondary"], font_size=dp(11), halign="left", valign="middle")
        lbl_sub.bind(size=lbl_sub.setter("text_size"))
        title_box.add_widget(lbl_app)
        title_box.add_widget(lbl_sub)

        btn_priv = IconPillButton(
            icon_name="eye_off" if priv else "eye",
            bg_color=p["amber_soft"] if priv else p["surface"],
            icon_color=p["accent_amber"] if priv else p["text_primary"],
            border_color=p["accent_amber"] if priv else p["border"],
            radius_dp=14,
            icon_size_dp=19,
            size_hint=(None, 1),
            width=dp(44),
        )
        btn_priv.bind(on_release=lambda *_: self._toggle_privacy())

        month_label = "All Time" if self.selected_month == "ALL" else datetime.strptime(self.selected_month, "%Y-%m").strftime("%b %Y")
        btn_month = IconPillButton(
            icon_name="chevron_down",
            text=month_label,
            bg_color=p["surface"],
            icon_color=p["accent_indigo"],
            text_color=p["text_primary"],
            border_color=p["border"],
            radius_dp=14,
            icon_size_dp=13,
            font_size_dp=12,
            size_hint=(None, 1),
            width=dp(106),
        )
        btn_month.bind(on_release=lambda *_: self._show_month_picker())

        header.add_widget(title_box)
        header.add_widget(btn_priv)
        header.add_widget(btn_month)
        body.add_widget(header)

        # --- Fetch Real Data ---
        expenses = db.get_expenses_by_month(self.selected_month)
        spent = db.get_total_spent_by_month(self.selected_month)
        budget = db.get_budget()
        remaining = budget - spent
        pct_left = max(0, round(((budget - spent) / budget) * 100)) if budget > 0 else 0
        progress = min(1.0, spent / budget) if budget > 0 else 0.0

        # --- 2. HERO BALANCE CARD ---
        hero = RoundedCard(
            bg_color=p["hero_start"],
            border_color=p["border"],
            radius_dp=24,
            orientation="vertical",
            padding=dp(18),
            spacing=dp(8),
            size_hint_y=None,
            height=dp(212),
        )
        hero_top = BoxLayout(size_hint_y=None, height=dp(26))
        lbl_cap = Label(text="TOTAL SPENT THIS MONTH", color=p["text_secondary"], font_size=dp(10), bold=True, halign="left")
        lbl_cap.bind(size=lbl_cap.setter("text_size"))

        status_text = "On Track" if remaining >= 0 else "Over Budget"
        status_col = p["accent_emerald"] if remaining >= 0 else p["accent_rose"]
        status_bg = p["emerald_soft"] if remaining >= 0 else p["rose_soft"]
        status_pill = RoundedCard(bg_color=status_bg, border_color=None, radius_dp=12, size_hint=(None, 1), width=dp(94))
        status_pill.add_widget(Label(text=status_text, color=status_col, font_size=dp(11), bold=True))

        hero_top.add_widget(lbl_cap)
        hero_top.add_widget(status_pill)
        hero.add_widget(hero_top)

        lbl_spent = Label(text=format_inr(spent, priv, 2), color=p["text_primary"], font_size=dp(30), bold=True, halign="left", size_hint_y=None, height=dp(40))
        lbl_spent.bind(size=lbl_spent.setter("text_size"))
        hero.add_widget(lbl_spent)

        lbl_target = Label(text=f"Monthly budget: {format_inr(budget, priv, 0)}", color=p["text_secondary"], font_size=dp(12), halign="left", size_hint_y=None, height=dp(18))
        lbl_target.bind(size=lbl_target.setter("text_size"))
        hero.add_widget(lbl_target)

        pb = SleekProgressBar(
            track_color=p["track"],
            fill_color=p["accent_rose"] if remaining < 0 else p["accent_indigo"],
            progress=progress,
            size_hint_y=None,
            height=dp(9),
        )
        hero.add_widget(pb)

        bal_row = BoxLayout(size_hint_y=None, height=dp(22))
        bal_color = p["accent_emerald"] if remaining >= 0 else p["accent_rose"]
        bal_txt = f"Left: {format_inr(max(0, remaining), priv, 0)}" if remaining >= 0 else f"Over by: {format_inr(abs(remaining), priv, 0)}"
        lbl_bal = Label(text=bal_txt, color=bal_color, font_size=dp(13), bold=True, halign="left")
        lbl_bal.bind(size=lbl_bal.setter("text_size"))
        lbl_pct = Label(text=f"{pct_left}% left", color=p["text_primary"], font_size=dp(13), bold=True, halign="right")
        lbl_pct.bind(size=lbl_pct.setter("text_size"))
        bal_row.add_widget(lbl_bal)
        bal_row.add_widget(lbl_pct)
        hero.add_widget(bal_row)

        now = datetime.now()
        total_days = calendar.monthrange(now.year, now.month)[1]
        days_left = max(1, total_days - now.day + 1)
        daily_safe = (remaining / days_left) if remaining > 0 else 0.0
        safe_strip = RoundedCard(bg_color=p["cyan_soft"], border_color=None, radius_dp=12, padding=[dp(10), dp(4)], size_hint_y=None, height=dp(30))
        lbl_safe = Label(
            text=f"Daily Safe Limit: {format_inr(daily_safe, priv, 0)} / day  ({days_left}d left)",
            color=p["accent_cyan"],
            font_size=dp(11),
            bold=True,
            halign="left",
        )
        lbl_safe.bind(size=lbl_safe.setter("text_size"))
        safe_strip.add_widget(lbl_safe)
        hero.add_widget(safe_strip)
        body.add_widget(hero)

        # --- 3. METRICS + BEHAVIORAL INSIGHTS ---
        micro_total = sum(e.amount for e in expenses if e.amount <= 150)
        micro_count = sum(1 for e in expenses if e.amount <= 150)
        spend_dates = {e.date[:10] for e in expenses if e.date and len(e.date) >= 10}
        target_ym = now.strftime("%Y-%m") if self.selected_month == "ALL" else self.selected_month
        check_days = now.day if target_ym == now.strftime("%Y-%m") else 30
        zero_days = sum(1 for d in range(1, check_days + 1) if f"{target_ym}-{d:02d}" not in spend_dates)

        row_stats = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        c_micro = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=18, orientation="vertical", padding=dp(12))
        c_micro.add_widget(Label(text="MICRO-SPENDS (<=150)", color=p["text_secondary"], font_size=dp(10), bold=True))
        c_micro.add_widget(Label(text=f"{format_inr(micro_total, priv, 0)} ({micro_count})", color=p["accent_amber"], font_size=dp(14), bold=True))

        c_streak = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=18, orientation="vertical", padding=dp(12))
        c_streak.add_widget(Label(text="ZERO-SPEND DAYS", color=p["text_secondary"], font_size=dp(10), bold=True))
        c_streak.add_widget(Label(text=f"{zero_days} Days", color=p["accent_emerald"], font_size=dp(15), bold=True))

        row_stats.add_widget(c_micro)
        row_stats.add_widget(c_streak)
        body.add_widget(row_stats)

        # --- 4. QUICK ACTION ICON TILES ---
        actions = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(8))
        for icon_n, label, primary, fn in (
            ("plus", "Add", True, self._show_add_expense_modal),
            ("target", "Budget", False, self._show_budget_modal),
            ("bell", "Test SMS", False, self._simulate_sms),
            ("ledger", "Bills", False, lambda: setattr(app.sm, "current", "recurring")),
        ):
            btn = IconPillButton(
                icon_name=icon_n,
                text=label,
                bg_color=p["accent_indigo"] if primary else p["surface"],
                icon_color=p["white"] if primary else p["accent_indigo"],
                text_color=p["white"] if primary else p["text_primary"],
                border_color=None if primary else p["border"],
                radius_dp=16,
                icon_size_dp=17,
                font_size_dp=11,
                vertical=True,
            )
            btn.bind(on_release=lambda _, f=fn: f())
            actions.add_widget(btn)
        body.add_widget(actions)

        # --- 5. SEARCH & CATEGORY CHIPS ---
        search_box = FintechTextInput(
            palette=p,
            text=self.search_query,
            hint_text="Search merchant, category, or bank...",
            leading_icon="search",
            height_dp=44,
            on_text_change=self._set_search_live,
            on_validate=self._set_search,
        )
        body.add_widget(search_box)

        chip_scroll = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(36), bar_width=0)
        chip_row = BoxLayout(size_hint_x=None, spacing=dp(8))
        chip_row.bind(minimum_width=chip_row.setter("width"))
        for cat in ["All"] + CATEGORIES:
            active = self.selected_category == cat
            chip = PillButton(
                text=cat,
                bg_color=p["accent_indigo"] if active else p["surface"],
                text_color=p["white"] if active else p["text_secondary"],
                border_color=None if active else p["border"],
                size_hint=(None, 1),
                width=dp(max(64, len(cat) * 8 + 22)),
                font_size=dp(11),
                radius_dp=14,
            )
            chip.bind(on_release=lambda _, c=cat: self._select_category(c))
            chip_row.add_widget(chip)
        chip_scroll.add_widget(chip_row)
        body.add_widget(chip_scroll)

        # --- 6. TRANSACTION LIST (Swipe Left to Delete + Tap for Receipt) ---
        filtered = [
            e for e in expenses
            if (self.selected_category == "All" or e.category == self.selected_category)
            and (
                not self.search_query
                or self.search_query.lower() in e.title.lower()
                or self.search_query.lower() in e.category.lower()
                or self.search_query.lower() in e.raw_sms.lower()
            )
        ]

        hdr_tx = BoxLayout(size_hint_y=None, height=dp(22))
        lbl_list_hdr = Label(
            text=f"RECENT TRANSACTIONS ({len(filtered)})",
            color=p["text_secondary"],
            font_size=dp(11),
            bold=True,
            halign="left",
        )
        lbl_list_hdr.bind(size=lbl_list_hdr.setter("text_size"))
        lbl_hint = Label(
            text="Swipe left to delete",
            color=p["text_muted"],
            font_size=dp(10),
            halign="right",
            size_hint_x=None,
            width=dp(120),
        )
        lbl_hint.bind(size=lbl_hint.setter("text_size"))
        hdr_tx.add_widget(lbl_list_hdr)
        hdr_tx.add_widget(lbl_hint)
        body.add_widget(hdr_tx)

        if not filtered:
            empty_card = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=18, padding=dp(20), size_hint_y=None, height=dp(80))
            empty_card.add_widget(Label(text="No transactions found. Tap '+ Add' or 'Test SMS'!", color=p["text_secondary"], font_size=dp(13)))
            body.add_widget(empty_card)
        else:
            for exp in filtered:
                fg_card = RoundedCard(
                    bg_color=p["surface"],
                    border_color=p["border"],
                    radius_dp=18,
                    padding=[dp(12), dp(10)],
                    spacing=dp(10),
                )

                tag_pill = RoundedCard(
                    bg_color=p["accent_soft"],
                    border_color=None,
                    radius_dp=12,
                    size_hint=(None, None),
                    size=(dp(44), dp(44)),
                    pos_hint={"center_y": 0.5},
                )
                tag_pill.add_widget(Label(text=get_category_tag(exp.category), color=p["accent_indigo"], bold=True, font_size=dp(10)))

                info = BoxLayout(orientation="vertical", spacing=dp(2))
                t_lbl = Label(text=exp.title, color=p["text_primary"], bold=True, font_size=dp(14), halign="left", valign="bottom")
                t_lbl.bind(size=t_lbl.setter("text_size"))
                s_lbl = Label(text=f"{exp.date}  |  {exp.category}", color=p["text_secondary"], font_size=dp(11), halign="left", valign="top")
                s_lbl.bind(size=s_lbl.setter("text_size"))
                info.add_widget(t_lbl)
                info.add_widget(s_lbl)

                amt_lbl = Label(
                    text=f"- {format_inr(exp.amount, priv, 2)}",
                    color=p["accent_rose"],
                    bold=True,
                    font_size=dp(13),
                    halign="right",
                    size_hint_x=None,
                    width=dp(96),
                )
                amt_lbl.bind(size=amt_lbl.setter("text_size"))

                chev = VectorIcon("chevron_right", p["text_muted"], icon_size_dp=14, size_hint=(None, 1), width=dp(16))

                fg_card.add_widget(tag_pill)
                fg_card.add_widget(info)
                fg_card.add_widget(amt_lbl)
                fg_card.add_widget(chev)

                swipe_row = SwipeableTransactionRow(
                    palette=p,
                    foreground_card=fg_card,
                    on_tap=lambda e=exp: self._show_receipt_modal(e),
                    on_swipe_delete=lambda e=exp: self._delete_with_undo(e),
                    height_dp=68,
                )
                body.add_widget(swipe_row)

        scroll.add_widget(body)
        root.add_widget(scroll)

        # --- 7. UNDO BANNER (Hidden unless recently deleted) ---
        if self.last_deleted is not None:
            undo_wrap = BoxLayout(padding=[dp(14), dp(4)], size_hint_y=None, height=dp(54))
            undo_bar = RoundedCard(bg_color=p["surface_elevated"], border_color=p["accent_indigo"], radius_dp=16, padding=[dp(14), dp(6)], spacing=dp(8))
            undo_bar.add_widget(VectorIcon("trash", p["accent_rose"], icon_size_dp=16, size_hint=(None, 1), width=dp(20)))
            undo_lbl = Label(text=f"Deleted: {self.last_deleted.title}", color=p["text_primary"], bold=True, font_size=dp(12), halign="left")
            undo_lbl.bind(size=undo_lbl.setter("text_size"))
            btn_undo = PillButton(text="UNDO", bg_color=p["accent_indigo"], text_color=p["white"], size_hint=(None, 1), width=dp(72), font_size=dp(11), radius_dp=12)
            btn_undo.bind(on_release=lambda *_: self._undo_delete())
            undo_bar.add_widget(undo_lbl)
            undo_bar.add_widget(btn_undo)
            undo_wrap.add_widget(undo_bar)
            root.add_widget(undo_wrap)

        # --- 8. FLOATING PILL BOTTOM NAV (With VectorIcons) ---
        nav_wrap = BoxLayout(padding=[dp(14), dp(6), dp(14), dp(10)], size_hint_y=None, height=dp(72))
        nav_pill = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=24, padding=[dp(6), dp(6)], spacing=dp(6))
        for icon_n, tab_name, screen_id, is_active in (
            ("ledger", "Ledger", "dashboard", True),
            ("chart", "Insights", "insights", False),
            ("target", "Budget", "budget", False),
            ("settings", "Settings", "settings", False),
        ):
            btn_tab = IconPillButton(
                icon_name=icon_n,
                text=tab_name,
                bg_color=p["accent_indigo"] if is_active else p["surface"],
                icon_color=p["white"] if is_active else p["text_secondary"],
                text_color=p["white"] if is_active else p["text_secondary"],
                radius_dp=18,
                icon_size_dp=16,
                font_size_dp=10,
                vertical=True,
            )
            if screen_id == "budget":
                btn_tab.bind(on_release=lambda *_: self._show_budget_modal())
            else:
                btn_tab.bind(on_release=lambda _, s=screen_id: setattr(app.sm, "current", s))
            nav_pill.add_widget(btn_tab)
        nav_wrap.add_widget(nav_pill)
        root.add_widget(nav_wrap)

        self.add_widget(root)

    def _toggle_privacy(self):
        app = App.get_running_app()
        app.set_privacy_mode(not app.privacy_mode)
        self.refresh_ui()

    def _set_search(self, text: str):
        self.search_query = text.strip()
        self.refresh_ui()

    def _set_search_live(self, text: str):
        self.search_query = text.strip()

    def _select_category(self, cat: str):
        self.selected_category = cat
        self.refresh_ui()

    def _show_month_picker(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        curr_ym = datetime.now().strftime("%Y-%m")
        months = [curr_ym] + [m for m in app.db.get_available_months() if m != curr_ym] + ["ALL"]

        box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        modal_ref = [None]
        for ym in months:
            label = "All Time" if ym == "ALL" else datetime.strptime(ym, "%Y-%m").strftime("%B %Y")
            active = ym == self.selected_month
            btn = IconPillButton(
                icon_name="check" if active else "chevron_right",
                text=label,
                bg_color=p["accent_soft"] if active else p["surface_elevated"],
                icon_color=p["accent_indigo"] if active else p["text_muted"],
                text_color=p["accent_indigo"] if active else p["text_primary"],
                border_color=p["accent_indigo"] if active else p["border"],
                radius_dp=14,
                icon_size_dp=14,
                font_size_dp=13,
                size_hint_y=None,
                height=dp(42),
            )
            btn.bind(on_release=lambda _, val=ym: (modal_ref[0].dismiss(), setattr(self, "selected_month", val), self.refresh_ui()))
            box.add_widget(btn)

        modal_ref[0] = show_fintech_modal(
            p,
            "Spending Period",
            box,
            [("Close", "secondary", None)],
            icon_name="chart",
            subtitle="Filter transactions by month",
        )

    def _show_receipt_modal(self, exp):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        bank = extract_bank_source(exp.raw_sms)

        box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, height=dp(178))
        amt_card = RoundedCard(bg_color=p["rose_soft"], border_color=None, radius_dp=14, padding=dp(12), size_hint_y=None, height=dp(52))
        amt_card.add_widget(Label(text=f"- {format_inr(exp.amount, app.privacy_mode, 2)}", color=p["accent_rose"], bold=True, font_size=dp(22)))
        box.add_widget(amt_card)

        details = RoundedCard(bg_color=p["surface_elevated"], border_color=p["border"], radius_dp=14, orientation="vertical", padding=dp(12), spacing=dp(4), size_hint_y=None, height=dp(116))
        for k, v in (
            ("Merchant", exp.title),
            ("Category", exp.category),
            ("Source", bank),
            ("Date & Time", exp.date),
        ):
            r = BoxLayout(size_hint_y=None, height=dp(22))
            lk = Label(text=k, color=p["text_muted"], font_size=dp(11), halign="left", size_hint_x=0.38)
            lk.bind(size=lk.setter("text_size"))
            lv = Label(text=str(v), color=p["text_primary"], font_size=dp(12), bold=True, halign="right", size_hint_x=0.62)
            lv.bind(size=lv.setter("text_size"))
            r.add_widget(lk)
            r.add_widget(lv)
            details.add_widget(r)
        box.add_widget(details)

        show_fintech_modal(
            p,
            "Transaction Receipt",
            box,
            [
                ("Delete", "danger", lambda: self._delete_with_undo(exp)),
                ("Edit", "secondary", lambda: self._show_edit_expense_modal(exp)),
                ("Done", "primary", None),
            ],
            icon_name="ledger",
            subtitle="Verified local record",
        )

    def _delete_with_undo(self, exp):
        app = App.get_running_app()
        self.last_deleted = exp
        app.db.delete_expense(exp.id)
        if self._undo_event:
            self._undo_event.cancel()
        self._undo_event = Clock.schedule_once(lambda *_: self._expire_undo(), 5.0)
        self.refresh_ui()

    def _undo_delete(self):
        if self._undo_event:
            self._undo_event.cancel()
            self._undo_event = None
        if self.last_deleted is not None:
            exp = self.last_deleted
            self.last_deleted = None
            App.get_running_app().db.insert_expense(exp.date, exp.title, exp.category, exp.amount, exp.raw_sms)
            self.refresh_ui()

    def _expire_undo(self):
        self.last_deleted = None
        self.refresh_ui()

    def _show_add_expense_modal(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        box = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None, height=dp(152))
        et_title = FintechTextInput(p, hint_text="Merchant (e.g. Swiggy, Chai)")
        et_amt = FintechTextInput(p, hint_text="Amount in Rs.", input_filter="float")
        sp_cat = FintechSpinner(p, text=CATEGORIES[0], values=CATEGORIES)
        box.add_widget(et_title)
        box.add_widget(et_amt)
        box.add_widget(sp_cat)

        def _save():
            title = et_title.text.strip()
            try:
                amt = float(et_amt.text.strip())
            except ValueError:
                return
            if title and amt > 0:
                dt = datetime.now().strftime("%Y-%m-%d %I:%M %p")
                app.db.insert_expense(dt, title, sp_cat.text, amt, "Manual Cash Entry")
                self.refresh_ui()

        show_fintech_modal(
            p,
            "Log Expense",
            box,
            [("Cancel", "secondary", None), ("Save", "primary", _save)],
            icon_name="plus",
            subtitle="Add a manual transaction",
        )

    def _show_edit_expense_modal(self, exp):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        box = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None, height=dp(152))
        et_title = FintechTextInput(p, text=exp.title, hint_text="Merchant")
        et_amt = FintechTextInput(p, text=f"{exp.amount:.2f}", hint_text="Amount in Rs.", input_filter="float")
        sp_cat = FintechSpinner(p, text=exp.category if exp.category in CATEGORIES else "Others", values=CATEGORIES)
        box.add_widget(et_title)
        box.add_widget(et_amt)
        box.add_widget(sp_cat)

        def _save():
            title = et_title.text.strip()
            try:
                amt = float(et_amt.text.strip())
            except ValueError:
                return
            if title and amt > 0:
                app.db.update_expense(exp.id, title, sp_cat.text, amt)
                self.refresh_ui()

        show_fintech_modal(
            p,
            "Edit Transaction",
            box,
            [("Cancel", "secondary", None), ("Save Changes", "primary", _save)],
            icon_name="edit",
            subtitle="Update merchant, amount, or category",
        )

    def _show_budget_modal(self):
        app = App.get_running_app()
        p = get_palette(app.theme_mode)
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(48))
        et = FintechTextInput(p, text=str(int(app.db.get_budget())), hint_text="Monthly budget in Rs.", input_filter="float")
        box.add_widget(et)

        def _save():
            try:
                val = float(et.text.strip())
                if val > 0:
                    app.db.set_budget(val)
                    self.refresh_ui()
            except ValueError:
                pass

        show_fintech_modal(
            p,
            "Monthly Target Budget",
            box,
            [("Cancel", "secondary", None), ("Save", "primary", _save)],
            icon_name="target",
            subtitle="Set your monthly spending limit",
        )

    def _simulate_sms(self):
        samples = [
            "Dear SBI User, your A/c XX1234 debited by Rs 340.00 on 10-Dec-2026 by UPI to SWIGGY. Ref 432521.",
            "HDFC Bank: Sent Rs.1499.00 From HDFC Bank A/C *5678 To AMAZON PAY on 10-12-2026.",
            "ICICI Bank: Acct XX999 debited with INR 220.00. Info: UPI/ZEPTO/9876543.",
            "Paytm: Paid Rs 50.00 to CHAI POINT via UPI. Ref 908123.",
        ]
        sms = random.choice(samples)
        parsed = parse_sms(sms)
        if parsed:
            app = App.get_running_app()
            app.db.insert_expense(parsed.date, parsed.title, parsed.category, parsed.amount, sms)
            self.refresh_ui()
