"""
SQLite database layer for SpendWise (Python Edition).
Handles expenses, settings, and recurring bills locally on-device.
"""

import os
import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Expense:
    id: int
    date: str
    title: str
    category: str
    amount: float
    raw_sms: str


@dataclass
class RecurringBill:
    id: int
    title: str
    category: str
    amount: float
    due_day: int


class SpendWiseDB:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spendwise.db")
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    raw_sms TEXT
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS recurring_bills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    due_day INTEGER NOT NULL
                )
                """
            )
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('budget', '25000')")
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('theme_mode', 'dark')")
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('privacy_mode', '0')")
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('app_lock', '0')")
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('onboarding_done', '0')")
            conn.commit()

    # --- Expense CRUD ---
    def insert_expense(self, date: str, title: str, category: str, amount: float, raw_sms: str = "") -> int:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO expenses (date, title, category, amount, raw_sms) VALUES (?, ?, ?, ?, ?)",
                (date, title, category, float(amount), raw_sms),
            )
            conn.commit()
            return int(cur.lastrowid)

    def update_expense(self, expense_id: int, title: str, category: str, amount: float) -> bool:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE expenses SET title = ?, category = ?, amount = ? WHERE id = ?",
                (title, category, float(amount), expense_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def delete_expense(self, expense_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            conn.commit()
            return cur.rowcount > 0

    def clear_all_expenses(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM expenses")
            conn.commit()

    def has_raw_sms(self, raw_sms: str) -> bool:
        if not raw_sms or not raw_sms.strip():
            return False
        with self._connect() as conn:
            cur = conn.execute("SELECT 1 FROM expenses WHERE raw_sms = ? LIMIT 1", (raw_sms,))
            return cur.fetchone() is not None

    def get_expenses_by_month(self, year_month: str = "ALL") -> List[Expense]:
        with self._connect() as conn:
            if not year_month or year_month.upper() == "ALL":
                rows = conn.execute(
                    "SELECT id, date, title, category, amount, raw_sms FROM expenses ORDER BY id DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, date, title, category, amount, raw_sms FROM expenses WHERE date LIKE ? ORDER BY id DESC",
                    (f"{year_month}%",),
                ).fetchall()
            return [
                Expense(r["id"], r["date"], r["title"], r["category"], float(r["amount"]), r["raw_sms"] or "")
                for r in rows
            ]

    def get_total_spent_by_month(self, year_month: str = "ALL") -> float:
        with self._connect() as conn:
            if not year_month or year_month.upper() == "ALL":
                row = conn.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM expenses").fetchone()
            else:
                row = conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date LIKE ?",
                    (f"{year_month}%",),
                ).fetchone()
            return float(row["total"]) if row else 0.0

    def get_category_totals_by_month(self, year_month: str = "ALL") -> Dict[str, float]:
        with self._connect() as conn:
            if not year_month or year_month.upper() == "ALL":
                rows = conn.execute("SELECT category, SUM(amount) AS total FROM expenses GROUP BY category").fetchall()
            else:
                rows = conn.execute(
                    "SELECT category, SUM(amount) AS total FROM expenses WHERE date LIKE ? GROUP BY category",
                    (f"{year_month}%",),
                ).fetchall()
            return {r["category"]: float(r["total"]) for r in rows}

    def get_available_months(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT substr(date, 1, 7) AS ym FROM expenses WHERE length(date) >= 7 ORDER BY ym DESC"
            ).fetchall()
            return [r["ym"] for r in rows if r["ym"]]

    # --- Settings ---
    def get_setting(self, key: str, default: str = "") -> str:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row and row["value"] is not None else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )
            conn.commit()

    def get_budget(self) -> float:
        try:
            return float(self.get_setting("budget", "25000"))
        except ValueError:
            return 25000.0

    def set_budget(self, amount: float) -> None:
        self.set_setting("budget", str(float(amount)))

    # --- Recurring Bills ---
    def insert_recurring_bill(self, title: str, category: str, amount: float, due_day: int) -> int:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO recurring_bills (title, category, amount, due_day) VALUES (?, ?, ?, ?)",
                (title, category, float(amount), int(due_day)),
            )
            conn.commit()
            return int(cur.lastrowid)

    def get_all_recurring_bills(self) -> List[RecurringBill]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, title, category, amount, due_day FROM recurring_bills ORDER BY due_day ASC"
            ).fetchall()
            return [
                RecurringBill(r["id"], r["title"], r["category"], float(r["amount"]), int(r["due_day"]))
                for r in rows
            ]

    def delete_recurring_bill(self, bill_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM recurring_bills WHERE id = ?", (bill_id,))
            conn.commit()
            return cur.rowcount > 0

    def get_total_recurring_bills(self) -> float:
        with self._connect() as conn:
            row = conn.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM recurring_bills").fetchone()
            return float(row["total"]) if row else 0.0
