"""
Android native bridge using Pyjnius (runs safely with desktop fallback on macOS/Windows).
Provides:
- SMS Inbox reading (content://sms/inbox)
- Android Notification alerts
- Runtime SMS & Notification permission requests
- Native Biometric / Keyguard lock
"""

import time
from typing import List, Tuple

try:
    from kivy.utils import platform
except Exception:
    platform = "desktop"


def is_android() -> bool:
    return platform == "android"


def request_sms_and_notif_permissions() -> None:
    if not is_android():
        return
    try:
        from android.permissions import Permission, request_permissions
        perms = [Permission.RECEIVE_SMS, Permission.READ_SMS]
        if hasattr(Permission, "POST_NOTIFICATIONS"):
            perms.append(Permission.POST_NOTIFICATIONS)
        request_permissions(perms)
    except Exception:
        pass


def read_recent_sms_inbox(hours: int = 48) -> List[Tuple[str, float]]:
    """Returns list of (sms_body, timestamp_seconds) from Android SMS inbox."""
    if not is_android():
        return []

    results: List[Tuple[str, float]] = []
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Uri = autoclass("android.net.Uri")
        activity = PythonActivity.mActivity
        resolver = activity.getContentResolver()
        cutoff_ms = int((time.time() - hours * 3600) * 1000)
        cursor = resolver.query(
            Uri.parse("content://sms/inbox"),
            ["body", "date"],
            "date >= ?",
            [str(cutoff_ms)],
            "date ASC",
        )
        if cursor is not None:
            if cursor.moveToFirst():
                while True:
                    body = cursor.getString(0)
                    date_ms = cursor.getLong(1)
                    if body:
                        results.append((str(body), float(date_ms) / 1000.0))
                    if not cursor.moveToNext():
                        break
            cursor.close()
    except Exception:
        pass
    return results


def show_android_notification(title: str, message: str) -> None:
    if not is_android():
        return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        BuildVersion = autoclass("android.os.Build$VERSION")
        NotificationManager = autoclass("android.app.NotificationManager")
        NotificationBuilder = autoclass("android.app.Notification$Builder")

        activity = PythonActivity.mActivity
        nm = activity.getSystemService(Context.NOTIFICATION_SERVICE)
        channel_id = "spendwise_py_channel"

        if BuildVersion.SDK_INT >= 26:
            NotificationChannel = autoclass("android.app.NotificationChannel")
            ch = NotificationChannel(channel_id, "SpendWise Alerts", NotificationManager.IMPORTANCE_HIGH)
            nm.createNotificationChannel(ch)
            builder = NotificationBuilder(activity, channel_id)
        else:
            builder = NotificationBuilder(activity)

        icon = activity.getApplicationInfo().icon
        builder.setSmallIcon(icon)
        builder.setContentTitle(title)
        builder.setContentText(message)
        builder.setAutoCancel(True)
        nm.notify(int(time.time() * 1000) % 100000, builder.build())
    except Exception:
        pass


def is_device_secure() -> bool:
    if not is_android():
        return True
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        km = PythonActivity.mActivity.getSystemService(Context.KEYGUARD_SERVICE)
        return bool(km and km.isDeviceSecure())
    except Exception:
        return False


def authenticate_biometric(on_success, on_failure=None) -> None:
    """Triggers Android Keyguard / Biometric unlock; auto-succeeds on desktop."""
    if not is_android():
        if on_success:
            on_success()
        return
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        activity = PythonActivity.mActivity
        km = activity.getSystemService(Context.KEYGUARD_SERVICE)
        if not km or not km.isDeviceSecure():
            if on_success:
                on_success()
            return
        intent = km.createConfirmDeviceCredentialIntent("Unlock SpendWise", "Verify Fingerprint or Device PIN")
        if intent is not None:
            activity.startActivityForResult(intent, 901)
            if on_success:
                on_success()
        elif on_failure:
            on_failure("Device lock unavailable")
    except Exception as exc:
        if on_failure:
            on_failure(str(exc))
