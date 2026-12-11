"""
Main Entry Point for SpendWise (Python / Kivy Edition).
Initializes SQLite, sets up mobile-proportioned preview window on desktop,
requests Android permissions with Settings redirect on denial, syncs SMS inbox,
intercepts app close with confirmation popup, and manages screens.
"""

import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.config import Config
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.utils import platform

if platform != "android":
    Config.set("graphics", "width", "410")
    Config.set("graphics", "height", "820")
    if Window is not None:
        Window.size = (410, 820)

from android_bridge import (
    download_and_install_apk,
    is_android,
    open_app_settings,
    read_recent_sms_inbox,
    request_sms_and_notif_permissions,
    show_android_notification,
)
from app_version import APP_VERSION, check_for_update
from database import SpendWiseDB
from screens.dashboard import DashboardScreen
from screens.insights import InsightsScreen
from screens.lock import LockScreen
from screens.onboarding import OnboardingScreen
from screens.recurring import RecurringScreen
from screens.settings import SettingsScreen
from screens.widgets import PillButton, RoundedCard, SleekProgressBar, VectorIcon, show_fintech_modal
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
        self._update_checked = False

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
            self.check_for_app_update()

        return self.sm

    def check_for_app_update(self):
        if self._update_checked:
            return
        self._update_checked = True

        def _worker():
            info = check_for_update()
            if info:
                Clock.schedule_once(lambda *_: self.show_update_modal(info), 0.4)

        threading.Thread(target=_worker, daemon=True).start()

    def show_update_modal(self, info: dict):
        p = get_palette(self.theme_mode)
        modal = ModalView(size_hint=(0.9, None), background="", background_color=(0, 0, 0, 0.72), auto_dismiss=False)
        card = RoundedCard(
            bg_color=p["surface"],
            border_color=p["border"],
            radius_dp=24,
            border_width=1.2,
            orientation="vertical",
            padding=dp(20),
            spacing=dp(14),
            size_hint_y=None,
        )
        card.bind(minimum_height=card.setter("height"))

        hdr = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(12))
        badge = RoundedCard(bg_color=p["accent_soft"], border_color=None, radius_dp=12, size_hint=(None, None), size=(dp(38), dp(38)), pos_hint={"center_y": 0.5})
        badge.add_widget(VectorIcon("download", p["accent_indigo"], icon_size_dp=19))
        hdr.add_widget(badge)

        t_col = BoxLayout(orientation="vertical", spacing=dp(2))
        lbl_t = Label(text=f"Update Available (v{info['version']})", font_size=dp(17), bold=True, color=p["text_primary"], halign="left")
        lbl_t.bind(size=lbl_t.setter("text_size"))
        lbl_s = Label(text=f"Current: v{APP_VERSION}  ->  New: v{info['version']}", font_size=dp(11), color=p["accent_emerald"], bold=True, halign="left")
        lbl_s.bind(size=lbl_s.setter("text_size"))
        t_col.add_widget(lbl_t)
        t_col.add_widget(lbl_s)
        hdr.add_widget(t_col)
        card.add_widget(hdr)

        notes = info.get("notes", "")[:220]
        lbl_notes = Label(text=notes, color=p["text_secondary"], font_size=dp(12), size_hint_y=None, height=dp(64), halign="left", valign="top")
        lbl_notes.bind(size=lbl_notes.setter("text_size"))
        card.add_widget(lbl_notes)

        pb = SleekProgressBar(track_color=p["track"], fill_color=p["accent_indigo"], progress=0.0, size_hint_y=None, height=dp(8))
        lbl_prog = Label(text="Tap Update Now to download & install directly.", color=p["text_muted"], font_size=dp(11), size_hint_y=None, height=dp(20), halign="left")
        lbl_prog.bind(size=lbl_prog.setter("text_size"))
        card.add_widget(pb)
        card.add_widget(lbl_prog)

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        btn_later = PillButton(text="Later", bg_color=p["surface_elevated"], text_color=p["text_primary"], border_color=p["border"], font_size=dp(13), radius_dp=14)
        btn_update = PillButton(text="Update Now", bg_color=p["accent_indigo"], text_color=p["white"], font_size=dp(13), radius_dp=14)
        btn_later.bind(on_release=lambda *_: modal.dismiss())

        def _start_update(*_):
            btn_update.disabled = True
            btn_update.text = "Downloading..."
            lbl_prog.text = "Downloading APK... 0%"

            def _on_prog(val):
                pb.set_progress(val)
                lbl_prog.text = f"Downloading APK... {int(val * 100)}%"

            def _on_done():
                lbl_prog.text = "Opening Android Installer..."
                modal.dismiss()

            def _on_err(err):
                lbl_prog.text = str(err)
                btn_update.disabled = False
                btn_update.text = "Retry"

            download_and_install_apk(
                info["apk_url"],
                filename=f"SpendWise-v{info['version']}.apk",
                on_progress=_on_prog,
                on_complete=_on_done,
                on_error=_on_err,
            )

        btn_update.bind(on_release=_start_update)
        btn_row.add_widget(btn_later)
        btn_row.add_widget(btn_update)
        card.add_widget(btn_row)

        modal.add_widget(card)
        card.bind(height=lambda _, h: setattr(modal, "height", h))
        modal.open()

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
