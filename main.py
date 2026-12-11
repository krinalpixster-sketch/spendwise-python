"""
Main Entry Point for SpendWise (Python / Kivy Edition).
Initializes SQLite, sets up mobile-proportioned preview window on desktop,
requests Android permissions with Settings redirect on denial, syncs SMS inbox,
intercepts app close with confirmation popup, and manages screens.
"""

from kivy.app import App
from kivy.config import Config
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.utils import platform

if platform != "android":
    Config.set("graphics", "width", "410")
    Config.set("graphics", "height", "820")
    if Window is not None:
        Window.size = (410, 820)

from android_bridge import (
    is_android,
    open_app_settings,
    read_recent_sms_inbox,
    request_sms_and_notif_permissions,
    show_android_notification,
)
from database import SpendWiseDB
from screens.dashboard import DashboardScreen
from screens.insights import InsightsScreen
from screens.lock import LockScreen
from screens.onboarding import OnboardingScreen
from screens.recurring import RecurringScreen
from screens.settings import SettingsScreen
from screens.widgets import show_fintech_modal
from sms_parser import parse_sms
from ui_theme import get_palette


class SpendWiseApp(App):
    def build(self):
        self.title = "SpendWise"
        self.db = SpendWiseDB()
        self.theme_mode = self.db.get_setting("theme_mode", "dark")
        self.privacy_mode = self.db.get_setting("privacy_mode", "0") == "1"
        self.app_lock_enabled = self.db.get_setting("app_lock", "0") == "1"
        self.session_unlocked = not self.app_lock_enabled
        self._allow_close = False
        self._exit_modal = None

        self.sm = ScreenManager(transition=SlideTransition(duration=0.2))
        self.sm.add_widget(DashboardScreen(name="dashboard"))
        self.sm.add_widget(OnboardingScreen(name="onboarding"))
        self.sm.add_widget(InsightsScreen(name="insights"))
        self.sm.add_widget(RecurringScreen(name="recurring"))
        self.sm.add_widget(SettingsScreen(name="settings"))
        self.sm.add_widget(LockScreen(name="lock"))

        if Window is not None:
            Window.bind(on_keyboard=self._on_keyboard)
            Window.bind(on_request_close=self._on_request_close)

        if self.db.get_setting("onboarding_done", "0") != "1":
            self.sm.current = "onboarding"
        elif self.app_lock_enabled and not self.session_unlocked:
            self.sm.current = "lock"
        else:
            self.request_permissions_and_sync()
            self.sm.current = "dashboard"

        return self.sm

    def request_permissions_and_sync(self):
        request_sms_and_notif_permissions(
            on_denied=lambda denied: self.show_permission_settings_modal(denied),
            on_granted=self._on_permissions_granted,
        )

    def _on_permissions_granted(self):
        self.start_background_service()
        self.sync_inbox_sms()
        if hasattr(self, "sm") and self.sm.current == "dashboard":
            self.sm.get_screen("dashboard").refresh_ui()

    def show_permission_settings_modal(self, denied_perms=None, force=False):
        p = get_palette(self.theme_mode)
        msg = Label(
            text=(
                "SpendWise needs SMS & Notification permissions to automatically detect "
                "bank & UPI expenses in real time.\n\nPlease enable them in App Settings."
            ),
            color=p["text_secondary"],
            font_size=dp(13),
            size_hint_y=None,
            height=dp(76),
            halign="left",
            valign="top",
        )
        msg.bind(size=msg.setter("text_size"))
        show_fintech_modal(
            p,
            "Permission Required",
            msg,
            [
                ("Later", "secondary", None),
                ("Open Settings", "primary", lambda: open_app_settings()),
            ],
            icon_name="shield",
            icon_color=p["accent_amber"],
            subtitle="Allow SMS & Notifications",
        )

    def _on_keyboard(self, window, key, *args):
        # Android hardware/gesture Back (27 or 1073742106)
        if key in (27, 1073742106):
            if hasattr(self, "sm") and self.sm.current in ("insights", "recurring", "settings"):
                self.sm.current = "dashboard"
                return True
            self.show_exit_confirmation()
            return True
        return False

    def _on_request_close(self, *args, **kwargs):
        if self._allow_close:
            return False
        self.show_exit_confirmation()
        return True

    def show_exit_confirmation(self):
        if self._exit_modal is not None:
            return
        p = get_palette(self.theme_mode)
        msg = Label(
            text="Are you sure you want to close SpendWise? Your local ledger is safely saved.",
            color=p["text_secondary"],
            font_size=dp(13),
            size_hint_y=None,
            height=dp(48),
            halign="left",
            valign="top",
        )
        msg.bind(size=msg.setter("text_size"))

        def _clear_ref(*_):
            self._exit_modal = None

        def _exit_now():
            self._exit_modal = None
            self._allow_close = True
            self.stop()

        self._exit_modal = show_fintech_modal(
            p,
            "Exit SpendWise?",
            msg,
            [
                ("Stay", "secondary", _clear_ref),
                ("Exit App", "danger", _exit_now),
            ],
            icon_name="exit",
            icon_color=p["accent_rose"],
            subtitle="Confirm before closing",
        )
        self._exit_modal.bind(on_dismiss=_clear_ref)

    def start_background_service(self):
        if not is_android():
            return
        try:
            from jnius import autoclass
            service = autoclass("com.spendwise.py.spendwise.ServiceSmsmonitor")
            mActivity = autoclass("org.kivy.android.PythonActivity").mActivity
            service.start(mActivity, "")
        except Exception:
            pass

    def set_theme_mode(self, mode: str):
        self.theme_mode = mode
        self.db.set_setting("theme_mode", mode)

    def set_privacy_mode(self, enabled: bool):
        self.privacy_mode = enabled
        self.db.set_setting("privacy_mode", "1" if enabled else "0")

    def set_app_lock(self, enabled: bool):
        self.app_lock_enabled = enabled
        self.db.set_setting("app_lock", "1" if enabled else "0")

    def sync_inbox_sms(self):
        messages = read_recent_sms_inbox(hours=48)
        for body, ts in messages:
            if self.db.has_raw_sms(body):
                continue
            parsed = parse_sms(body, timestamp_sec=ts)
            if parsed:
                self.db.insert_expense(parsed.date, parsed.title, parsed.category, parsed.amount, body)
                show_android_notification(
                    f"SpendWise: Logged Rs.{parsed.amount:.0f} at {parsed.title}",
                    f"{parsed.category} - Auto-tracked from SMS",
                )


if __name__ == "__main__":
    SpendWiseApp().run()
