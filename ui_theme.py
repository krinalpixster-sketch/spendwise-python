"""
Neo-Bank (CRED / Jupiter inspired) Theme Tokens & Formatting Helpers for Kivy UI.
"""

from kivy.utils import get_color_from_hex


DARK_PALETTE = {
    "bg": get_color_from_hex("#06070B"),
    "surface": get_color_from_hex("#0F121A"),
    "hero_start": get_color_from_hex("#141928"),
    "border": get_color_from_hex("#1F2638"),
    "track": get_color_from_hex("#1B2132"),
    "accent_indigo": get_color_from_hex("#7C5CFF"),
    "accent_emerald": get_color_from_hex("#00E5A3"),
    "accent_rose": get_color_from_hex("#FF4D6D"),
    "accent_cyan": get_color_from_hex("#22D3EE"),
    "accent_amber": get_color_from_hex("#FFB020"),
    "text_primary": get_color_from_hex("#F8FAFC"),
    "text_secondary": get_color_from_hex("#94A3B8"),
    "text_muted": get_color_from_hex("#525E75"),
    "white": get_color_from_hex("#FFFFFF"),
}

LIGHT_PALETTE = {
    "bg": get_color_from_hex("#F5F6FA"),
    "surface": get_color_from_hex("#FFFFFF"),
    "hero_start": get_color_from_hex("#EEF2FF"),
    "border": get_color_from_hex("#E3E7F2"),
    "track": get_color_from_hex("#E5E8F0"),
    "accent_indigo": get_color_from_hex("#5B46F6"),
    "accent_emerald": get_color_from_hex("#059669"),
    "accent_rose": get_color_from_hex("#E11D48"),
    "accent_cyan": get_color_from_hex("#0284C7"),
    "accent_amber": get_color_from_hex("#D97706"),
    "text_primary": get_color_from_hex("#0B0F19"),
    "text_secondary": get_color_from_hex("#5A6478"),
    "text_muted": get_color_from_hex("#94A0B8"),
    "white": get_color_from_hex("#FFFFFF"),
}


def get_palette(theme_mode: str) -> dict:
    return LIGHT_PALETTE if theme_mode == "light" else DARK_PALETTE


def format_inr(amount: float, privacy_mode: bool = False, decimals: int = 2) -> str:
    if privacy_mode:
        return "Rs. ******" if decimals > 0 else "Rs. ****"
    if decimals == 0:
        return f"Rs. {int(round(amount)):,}"
    return f"Rs. {amount:,.2f}"
