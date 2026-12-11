"""
Neo-Bank (CRED / Jupiter inspired) Theme Tokens & Formatting Helpers for Kivy UI.
"""

from kivy.utils import get_color_from_hex


DARK_PALETTE = {
    "bg": get_color_from_hex("#07090F"),
    "surface": get_color_from_hex("#111623"),
    "surface_elevated": get_color_from_hex("#182032"),
    "hero_start": get_color_from_hex("#141B2D"),
    "border": get_color_from_hex("#232C42"),
    "track": get_color_from_hex("#1E263B"),
    "accent_indigo": get_color_from_hex("#7C5CFF"),
    "accent_soft": [0.486, 0.361, 1.0, 0.16],
    "accent_emerald": get_color_from_hex("#10E5A3"),
    "emerald_soft": [0.063, 0.898, 0.639, 0.15],
    "accent_rose": get_color_from_hex("#FF4D6D"),
    "rose_soft": [1.0, 0.302, 0.427, 0.16],
    "accent_cyan": get_color_from_hex("#22D3EE"),
    "cyan_soft": [0.133, 0.827, 0.933, 0.15],
    "accent_amber": get_color_from_hex("#FFB020"),
    "amber_soft": [1.0, 0.690, 0.125, 0.16],
    "text_primary": get_color_from_hex("#F8FAFC"),
    "text_secondary": get_color_from_hex("#94A3B8"),
    "text_muted": get_color_from_hex("#5B6780"),
    "white": get_color_from_hex("#FFFFFF"),
}

LIGHT_PALETTE = {
    "bg": get_color_from_hex("#F3F5FA"),
    "surface": get_color_from_hex("#FFFFFF"),
    "surface_elevated": get_color_from_hex("#EEF1F8"),
    "hero_start": get_color_from_hex("#EAEFFF"),
    "border": get_color_from_hex("#DCE2F0"),
    "track": get_color_from_hex("#E2E7F3"),
    "accent_indigo": get_color_from_hex("#5B46F6"),
    "accent_soft": [0.357, 0.275, 0.965, 0.12],
    "accent_emerald": get_color_from_hex("#059669"),
    "emerald_soft": [0.020, 0.588, 0.412, 0.12],
    "accent_rose": get_color_from_hex("#E11D48"),
    "rose_soft": [0.882, 0.114, 0.282, 0.12],
    "accent_cyan": get_color_from_hex("#0284C7"),
    "cyan_soft": [0.008, 0.518, 0.780, 0.12],
    "accent_amber": get_color_from_hex("#D97706"),
    "amber_soft": [0.851, 0.467, 0.024, 0.12],
    "text_primary": get_color_from_hex("#0B0F19"),
    "text_secondary": get_color_from_hex("#5A6478"),
    "text_muted": get_color_from_hex("#8D99B2"),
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
