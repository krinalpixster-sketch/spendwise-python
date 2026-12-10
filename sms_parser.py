"""
Indian Bank & UPI SMS parser for SpendWise (Python Edition).
Filters out policy advisories, promos, OTPs, and failed transactions,
and extracts amount, merchant, category, bank source, and timestamp.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ParsedTransaction:
    amount: float
    title: str
    category: str
    date: str


IGNORED_KEYWORDS = (
    "otp",
    "one time password",
    "failed",
    "declined",
    "insufficient",
    "has requested",
    "unsuccessful",
    "reversed",
    "will stop",
    "will be debited",
    "will be deducted",
    "will be charged",
    "effective from",
    "w.e.f",
    "sms alerts",
    "email alerts",
    "discontinue",
    "policy",
    "up to rs",
    "upto rs",
    "up to inr",
    "upto inr",
    "up to ₹",
    "upto ₹",
    "cashback",
    "discount",
    "offer",
    "voucher",
    "reward",
    "pre-approved",
    "apply now",
    "click here",
    "unsubscribe",
    "credit limit",
    "minimum due",
    "due date",
    "bill generated",
    "statement generated",
    "scheduled",
    "upcoming",
    "mandate",
    "reminder",
)

DEBIT_VERBS = (
    "debited",
    "spent",
    "paid",
    "sent",
    "transferred",
    "deducted",
    "withdrawn",
    "purchased",
    "charged",
    " dr ",
)

CATEGORIES = [
    "Food & Dining",
    "Groceries",
    "Travel & Commute",
    "Shopping",
    "Bills & Utilities",
    "Entertainment",
    "Health & Medical",
    "Work & Education",
    "Others",
]

CATEGORY_KEYWORDS = {
    "Food & Dining": ("swiggy", "zomato", "mcdonald", "kfc", "dominos", "starbucks", "burger", "pizza", "cafe", "restaurant", "dhaba", "eatclub", "chai", "coffee", "bakery"),
    "Groceries": ("blinkit", "zepto", "instamart", "dmart", "bigbasket", "milk", "dairy", "supermarket", "kirana", "grocery"),
    "Travel & Commute": ("uber", "ola", "rapido", "metro", "irctc", "petrol", "fuel", "hpcl", "bpcl", "iocl", "fastag", "toll", "shell"),
    "Shopping": ("amazon", "flipkart", "myntra", "ajio", "meesho", "nykaa", "zara", "h&m", "decathlon", "croma", "tata cliq"),
    "Bills & Utilities": ("electricity", "bescom", "adani", "airtel", "jio", "vi", "gas", "broadband", "dishtv", "recharge", "billdesk", "wifi"),
    "Entertainment": ("netflix", "prime", "spotify", "bookmyshow", "pvr", "inox", "hotstar", "youtube", "steam"),
    "Health & Medical": ("apollo", "netmeds", "1mg", "pharmeasy", "medplus", "hospital", "clinic", "pharmacy", "doctor"),
    "Work & Education": ("udemy", "coursera", "college", "school", "tuition", "books", "course"),
}

CATEGORY_TAGS = {
    "Food & Dining": "[FOOD]",
    "Groceries": "[GROC]",
    "Travel & Commute": "[TRVL]",
    "Shopping": "[SHOP]",
    "Bills & Utilities": "[BILL]",
    "Entertainment": "[ENT]",
    "Health & Medical": "[HLTH]",
    "Work & Education": "[WORK]",
    "Others": "[OTHR]",
}


def parse_sms(sms_text: str, timestamp_sec: Optional[float] = None) -> Optional[ParsedTransaction]:
    if not sms_text or not sms_text.strip():
        return None

    lower = sms_text.lower()

    if any(kw in lower for kw in IGNORED_KEYWORDS):
        return None

    has_debit = any(verb in lower for verb in DEBIT_VERBS)
    if not has_debit:
        return None

    has_credit_only = any(w in lower for w in ("credited", "deposit", "received", "refund"))
    has_explicit_spend = any(w in lower for w in ("debited", "sent", "paid", "spent", "deducted", "withdrawn"))
    if has_credit_only and not has_explicit_spend:
        return None

    amt_match = re.search(
        r"(?:rs\.?|inr|₹|debited\s+(?:by|for|with)|spent\s+rs\.?|paid\s+rs\.?|sent\s+rs\.?)\s*([0-9,]+(?:\.[0-9]{1,2})?)",
        sms_text,
        re.IGNORECASE,
    )
    if not amt_match:
        return None

    try:
        amount = float(amt_match.group(1).replace(",", "").strip())
    except ValueError:
        return None

    if amount <= 0:
        return None

    title = "UPI Transaction"
    merch_match = re.search(
        r"(?:at|to|vpa|info|towards)\s+([A-Za-z0-9\s&_\-\.]+?)(?:\s+on|\s+ref|\s+avail|\s+bal|\.|\n|,|$)",
        sms_text,
        re.IGNORECASE,
    )
    if merch_match:
        candidate = merch_match.group(1).strip()
        if len(candidate) > 2:
            title = _clean_merchant(candidate)
    else:
        upi_match = re.search(r"UPI(?:/|-)[^/]+/(.+?)(?:/|$)", sms_text, re.IGNORECASE)
        if upi_match:
            title = _clean_merchant(upi_match.group(1))

    category = categorize(f"{sms_text} {title}")
    dt = datetime.fromtimestamp(timestamp_sec) if timestamp_sec is not None else datetime.now()
    date_str = dt.strftime("%Y-%m-%d %I:%M %p")

    return ParsedTransaction(amount=amount, title=title, category=category, date=date_str)


def _clean_merchant(raw: str) -> str:
    cleaned = re.sub(r"[/\\:*?\"<>|]", " ", raw)
    cleaned = re.sub(r"\b\d{5,}\b", "", cleaned).strip()
    words = [w for w in cleaned.split() if w.lower() not in ("upi", "cr", "dr")]
    if not words:
        return "UPI Payment"
    return " ".join(w[0].upper() + w[1:].lower() if len(w) > 1 else w.upper() for w in words[:3])


def categorize(text: str) -> str:
    lower = text.lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return cat
    return "Others"


def get_category_tag(category: str) -> str:
    return CATEGORY_TAGS.get(category, "[OTHR]")


def extract_bank_source(raw_sms: str) -> str:
    if not raw_sms or not raw_sms.strip() or raw_sms.strip().lower().startswith("manual"):
        return "Cash / Manual"
    lower = raw_sms.lower()
    banks = (
        ("hdfc", "HDFC Bank"),
        ("sbi", "State Bank of India"),
        ("state bank", "State Bank of India"),
        ("icici", "ICICI Bank"),
        ("axis", "Axis Bank"),
        ("kotak", "Kotak Bank"),
        ("pnb", "Punjab National Bank"),
        ("bob", "Bank of Baroda"),
        ("bank of baroda", "Bank of Baroda"),
        ("paytm", "Paytm"),
        ("canara", "Canara Bank"),
        ("indusind", "IndusInd Bank"),
        ("idfc", "IDFC FIRST Bank"),
        ("union", "Union Bank"),
    )
    for key, label in banks:
        if key in lower:
            return label
    return "UPI / Bank"
