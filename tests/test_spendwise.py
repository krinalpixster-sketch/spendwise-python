"""Pytest QA suite for SpendWise Python Edition (Database & SMS Parser)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app_version import APP_VERSION, parse_version
from database import SpendWiseDB
from sms_parser import extract_bank_source, parse_sms


def test_real_hdfc_and_sbi_sms_parsing():
    hdfc = parse_sms("HDFC Bank: Sent Rs.250.00 From HDFC Bank A/C *1234 To SWIGGY on 10-12-2026.")
    assert hdfc is not None
    assert hdfc.amount == 250.0
    assert hdfc.title == "Swiggy"
    assert hdfc.category == "Food & Dining"

    sbi = parse_sms("Dear SBI User, your A/c XX1234 debited by Rs 1,299.50 on 10-Dec-2026 by UPI to AMAZON.")
    assert sbi is not None
    assert sbi.amount == 1299.50
    assert sbi.category == "Shopping"
    assert extract_bank_source("HDFC Bank: Sent Rs.250") == "HDFC Bank"


def test_advisory_promo_and_otp_sms_ignored():
    policy_msg = "Update! From 1 Jan 2027, HDFC Bank will stop UPI SMS alerts up to Rs.500. All UPI email alerts continue."
    assert parse_sms(policy_msg) is None

    promo_msg = "Offer: Spend Rs.5000 and get Rs.500 cashback on your card!"
    assert parse_sms(promo_msg) is None

    otp_msg = "Your OTP for Rs.1200 transaction is 482910. Do not share."
    assert parse_sms(otp_msg) is None


def test_sqlite_crud_and_recurring_bills(tmp_path):
    db = SpendWiseDB(str(tmp_path / "test.db"))
    exp_id = db.insert_expense("2026-12-10 10:30 AM", "Chai Point", "Food & Dining", 45.0, "Paytm: Paid Rs 45.00")
    assert exp_id > 0
    assert db.has_raw_sms("Paytm: Paid Rs 45.00") is True

    assert db.update_expense(exp_id, "Chai Point Cafe", "Groceries", 50.0) is True
    rows = db.get_expenses_by_month("2026-12")
    assert len(rows) == 1
    assert rows[0].title == "Chai Point Cafe"
    assert rows[0].amount == 50.0

    bill_id = db.insert_recurring_bill("Netflix", "Entertainment", 199.0, 5)
    assert bill_id > 0
    assert db.get_total_recurring_bills() == 199.0
    assert db.delete_recurring_bill(bill_id) is True
    assert db.delete_expense(exp_id) is True


def test_version_comparison():
    assert parse_version("v3.3.2-py") == (3, 3, 2)
    assert parse_version("v3.4.0-py") > parse_version(APP_VERSION)
    assert parse_version("v3.3.1-py") < parse_version("v3.3.2-py")
