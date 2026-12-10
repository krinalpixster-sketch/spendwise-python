"""
Main Entry Point for SpendWise (Python / Kivy Edition).
Initializes SQLite, sets up mobile-proportioned preview window on desktop,
requests Android permissions, syncs SMS inbox, and manages screens.
"""

from kivy.app import App
from kivy.config import Config
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.utils import platform

if platform != "android":
    Config.set("graphics", "width", "410")
    Config.set("graphics", "height", "820")
    if Window is not None:
        Window.size = (410, 820)

from android_bridge import is_android, read_recent_sms_inbox, request_sms_and_notif_permissions, show_android_notification
from database import SpendWiseDB
from screens.dashboard import DashboardScreen
from screens.insights import InsightsScreen
from screens.lock import LockScreen
from screens.onboarding import OnboardingScreen
from screens.recurring import RecurringScreen
from screens.settings import SettingsScreen
from sms_parser import parse_sms


class SpendWiseApp(App):
    def build(self):
        self.title = "SpendWise"
        self.db = SpendWiseDB()
        self.theme_mode = self.db.get_setting("theme_mode", "dark")
        self.privacy_mode = self.db.get_setting("privacy_mode", "0") == "1"
        self.app_lock_enabled = self.db.get_setting("app_lock", "0") == "1"
        self.session_unlocked = not self.app_lock_enabled

        self.sm = ScreenManager(transition=SlideTransition(duration=0.2))
        self.sm.add_widget(LockScreen(name="lock"))
        self.sm.add_widget(OnboardingScreen(name="onboarding"))
        self.sm.add_widget(DashboardScreen(name="dashboard"))
        self.sm.add_widget(InsightsScreen(name="insights"))
        self.sm.add_widget(RecurringScreen(name="recurring"))
        self.sm.add_widget(SettingsScreen(name="settings"))

        if self.db.get_setting("onboarding_done", "0") != "1":
            self.sm.current = "onboarding"
        elif self.app_lock_enabled and not self.session_unlocked:
            self.sm.current = "lock"
        else:
            request_sms_and_notif_permissions()
            self.start_background_service()
            self.sync_inbox_sms()
            self.sm.current = "dashboard"

        return self.sm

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
