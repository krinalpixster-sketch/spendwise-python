"""
Reusable Neo-Bank Kivy UI components (Rounded Cards, Pill Buttons, Progress Bars, Modals).
"""

from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget


class RoundedCard(BoxLayout):
    def __init__(self, bg_color, border_color, radius_dp=20, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._border_color = border_color
        self._radius = dp(radius_dp)
        with self.canvas.before:
            self._c_bg = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            self._c_line = Color(*border_color)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius), width=1.1)
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


class PillButton(Button):
    def __init__(self, bg_color, text_color, border_color=None, radius_dp=16, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_color
        self.bold = True
        self._radius = dp(radius_dp)
        with self.canvas.before:
            self._c_bg = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            if border_color:
                self._c_line = Color(*border_color)
                self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius), width=1.0)
            else:
                self._line = None
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


class SleekProgressBar(Widget):
    def __init__(self, track_color, fill_color, progress=0.0, **kwargs):
        super().__init__(**kwargs)
        self._progress = max(0.0, min(1.0, progress))
        with self.canvas:
            self._c_track = Color(*track_color)
            self._track = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)])
            self._c_fill = Color(*fill_color)
            self._fill = RoundedRectangle(pos=self.pos, size=(self.width * self._progress, self.height), radius=[dp(4)])
        self.bind(pos=self._update_bar, size=self._update_bar)

    def set_progress(self, value: float, fill_color=None):
        self._progress = max(0.0, min(1.0, value))
        if fill_color:
            self._c_fill.rgba = fill_color
        self._update_bar()

    def _update_bar(self, *_):
        self._track.pos = self.pos
        self._track.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (max(dp(4) if self._progress > 0 else 0, self.width * self._progress), self.height)


def show_fintech_modal(palette: dict, title: str, content_widget: Widget, buttons: list) -> ModalView:
    """Builds a rounded, Neo-Bank styled modal popup."""
    modal = ModalView(size_hint=(0.9, None), background="", background_color=(0, 0, 0, 0.6))
    card = RoundedCard(
        bg_color=palette["surface"],
        border_color=palette["border"],
        radius_dp=24,
        orientation="vertical",
        padding=dp(20),
        spacing=dp(14),
        size_hint_y=None,
    )
    card.bind(minimum_height=card.setter("height"))

    lbl_title = Label(
        text=title,
        font_size=dp(18),
        bold=True,
        color=palette["text_primary"],
        size_hint_y=None,
        height=dp(30),
        halign="left",
        valign="middle",
    )
    lbl_title.bind(size=lbl_title.setter("text_size"))
    card.add_widget(lbl_title)

    card.add_widget(content_widget)

    btn_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))
    for btn_text, btn_style, callback in buttons:
        if btn_style == "primary":
            bg = palette["accent_indigo"]
            fg = palette["white"]
            border = None
        elif btn_style == "danger":
            bg = palette["accent_rose"]
            fg = palette["white"]
            border = None
        else:
            bg = palette["bg"]
            fg = palette["text_primary"]
            border = palette["border"]

        btn = PillButton(
            text=btn_text,
            bg_color=bg,
            text_color=fg,
            border_color=border,
            font_size=dp(13),
        )

        def _on_press(_, cb=callback):
            modal.dismiss()
            if cb:
                cb()

        btn.bind(on_release=_on_press)
        btn_row.add_widget(btn)

    card.add_widget(btn_row)
    modal.add_widget(card)
    card.bind(height=lambda _, h: setattr(modal, "height", h))
    modal.open()
    return modal
