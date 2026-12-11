"""
Biometric / PIN App Lock Screen for SpendWise (Python / Kivy Edition).
"""

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from android_bridge import authenticate_biometric
from screens.widgets import IconPillButton, PillButton, RoundedCard, VectorIcon
from ui_theme import get_palette


class LockScreen(Screen):
    def on_enter(self, *_):
        self.render()
        Clock.schedule_once(lambda *_: self.unlock(), 0.15)

    def render(self):
        self.clear_widgets()
        app = App.get_running_app()
        p = get_palette(app.theme_mode)

        root = BoxLayout(orientation="vertical", padding=dp(28), spacing=dp(18))
        with root.canvas.before:
            Color(*p["bg"])
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda _, v: setattr(self._bg, "pos", v), size=lambda _, v: setattr(self._bg, "size", v))

        card = RoundedCard(bg_color=p["surface"], border_color=p["border"], radius_dp=24, orientation="vertical", padding=dp(24), spacing=dp(14))
        icon_badge = RoundedCard(bg_color=p["accent_soft"], border_color=None, radius_dp=18, size_hint=(None, None), size=(dp(56), dp(56)), pos_hint={"center_x": 0.5})
        icon_badge.add_widget(VectorIcon("lock", p["accent_indigo"], icon_size_dp=26))
        card.add_widget(icon_badge)
        card.add_widget(Label(text="SpendWise is Locked", color=p["text_primary"], bold=True, font_size=dp(22), size_hint_y=None, height=dp(36)))
        card.add_widget(Label(text="Verify with Fingerprint, Face, or Device PIN to view your financial ledger.", color=p["text_secondary"], font_size=dp(13), halign="center"))

        btn_unlock = IconPillButton(icon_name="lock", text="Unlock Now", bg_color=p["accent_indigo"], icon_color=p["white"], text_color=p["white"], radius_dp=16, icon_size_dp=17, font_size_dp=15, size_hint_y=None, height=dp(48))
        btn_unlock.bind(on_release=lambda *_: self.unlock())
        card.add_widget(btn_unlock)
        root.add_widget(card)
        self.add_widget(root)

    def unlock(self):
        app = App.get_running_app()

        def _ok():
            app.session_unlocked = True
            app.sync_inbox_sms()
            app.sm.current = "dashboard"
            app.check_for_app_update()

        authenticate_biometric(_ok)
