"""
3-Step Meaningful Onboarding Screen for SpendWise (Python Edition).
"""

from kivy.app import App
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from screens.widgets import IconPillButton, PillButton, RoundedCard, VectorIcon
from ui_theme import get_palette


SLIDES = [
    (
        "STEP 1 OF 3",
        "ZERO MANUAL WORK",
        "Automatic Spend Tracking\nvia Bank & UPI SMS",
        "Never type an expense again. SpendWise automatically detects and logs bank & UPI debits while ignoring OTPs, promos, and policy notices.",
        "Real-Time SMS + 48h Inbox Sync  |  Smart Auto-Categorization",
    ),
    (
        "STEP 2 OF 3",
        "INTELLIGENT DISCIPLINE",
        "Know Exactly What You\nCan Spend Today",
        "Avoid running out of money before month-end. SpendWise tracks your Daily Safe Limit, Micro-Spends (<= Rs.150), and Zero-Spend Day streaks.",
        "Daily Safe Limit = Remaining Budget / Days Left",
    ),
    (
        "STEP 3 OF 3",
        "100% PRIVATE & OFFLINE",
        "Bank-Grade Privacy.\nData Stays on Device.",
        "All records stay strictly in your local SQLite database. No cloud tracking, no ads, plus Privacy Mode (Rs. ******) and 1-tap CSV export.",
        "100% Local SQLite Storage  |  Zero Cloud Tracking",
    ),
]


class OnboardingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.step = 0

    def on_enter(self, *_):
        self.render()

    def render(self):
        self.clear_widgets()
        app = App.get_running_app()
        p = get_palette(app.theme_mode)

        root = BoxLayout(orientation="vertical", padding=dp(22), spacing=dp(16))
        with root.canvas.before:
            Color(*p["bg"])
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda _, v: setattr(self._bg, "pos", v), size=lambda _, v: setattr(self._bg, "size", v))

        step_lbl, badge, heading, body, highlight = SLIDES[self.step]

        # Top row: step badge + skip
        top = BoxLayout(size_hint_y=None, height=dp(36))
        lbl_step = Label(text=step_lbl, color=p["accent_indigo"], bold=True, font_size=dp(12), halign="left", valign="middle")
        lbl_step.bind(size=lbl_step.setter("text_size"))
        btn_skip = PillButton(text="Skip", bg_color=p["surface"], text_color=p["text_secondary"], border_color=p["border"], size_hint=(None, 1), width=dp(72), font_size=dp(12))
        btn_skip.bind(on_release=lambda *_: self.finish_onboarding())
        top.add_widget(lbl_step)
        top.add_widget(btn_skip)
        root.add_widget(top)

        # Center card
        slide_icons = ("bell", "target", "shield")
        card = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=24, orientation="vertical", padding=dp(24), spacing=dp(14))
        icon_badge = RoundedCard(bg_color=p["accent_soft"], border_color=None, radius_dp=18, size_hint=(None, None), size=(dp(56), dp(56)), pos_hint={"center_x": 0.5})
        icon_badge.add_widget(VectorIcon(slide_icons[self.step], p["accent_indigo"], icon_size_dp=26))
        card.add_widget(icon_badge)
        lbl_badge = Label(text=badge, color=p["accent_emerald"], bold=True, font_size=dp(12), size_hint_y=None, height=dp(24))
        lbl_head = Label(text=heading, color=p["text_primary"], bold=True, font_size=dp(22), halign="center", valign="middle", size_hint_y=None, height=dp(72))
        lbl_head.bind(size=lbl_head.setter("text_size"))
        lbl_body = Label(text=body, color=p["text_secondary"], font_size=dp(14), halign="center", valign="top")
        lbl_body.bind(size=lbl_body.setter("text_size"))
        lbl_hl = Label(text=highlight, color=p["accent_indigo"], bold=True, font_size=dp(12), halign="center", size_hint_y=None, height=dp(36))
        lbl_hl.bind(size=lbl_hl.setter("text_size"))

        card.add_widget(lbl_badge)
        card.add_widget(lbl_head)
        card.add_widget(lbl_body)
        card.add_widget(lbl_hl)
        root.add_widget(card)

        # Bottom nav buttons
        nav = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(12))
        if self.step > 0:
            btn_prev = PillButton(text="Back", bg_color=p["surface"], text_color=p["text_primary"], border_color=p["border"], size_hint_x=0.35)
            btn_prev.bind(on_release=lambda *_: self._go(self.step - 1))
            nav.add_widget(btn_prev)

        next_text = "Get Started" if self.step == 2 else "Continue"
        btn_next = PillButton(text=next_text, bg_color=p["accent_indigo"], text_color=p["white"])
        btn_next.bind(on_release=lambda *_: self._go(self.step + 1) if self.step < 2 else self.finish_onboarding())
        nav.add_widget(btn_next)
        root.add_widget(nav)

        self.add_widget(root)

    def _go(self, idx: int):
        self.step = idx
        self.render()

    def finish_onboarding(self):
        app = App.get_running_app()
        app.db.set_setting("onboarding_done", "1")
        app.request_permissions_and_sync()
        app.sm.current = "dashboard"
        app.check_for_app_update()
