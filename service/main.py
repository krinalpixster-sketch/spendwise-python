"""
Background SMS Monitor Service for SpendWise Python APK (Buildozer).
Polls Android SMS inbox every 30s in the background and logs new transactions
with instant high-priority notifications.
"""

import time

from android_bridge import read_recent_sms_inbox, show_android_notification
from database import SpendWiseDB
from sms_parser import parse_sms


def run_service():
    db = SpendWiseDB()
    while True:
        try:
            for body, ts in read_recent_sms_inbox(hours=24):
                if db.has_raw_sms(body):
                    continue
                parsed = parse_sms(body, timestamp_sec=ts)
                if parsed:
                    db.insert_expense(parsed.date, parsed.title, parsed.category, parsed.amount, body)
                    show_android_notification(
                        f"SpendWise: Logged Rs.{parsed.amount:.0f} at {parsed.title}",
                        f"{parsed.category} - Auto-tracked in background",
                    )
        except Exception:
            pass
        time.sleep(30)


if __name__ == "__main__":
    run_service()
