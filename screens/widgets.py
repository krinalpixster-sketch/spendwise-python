"""
Reusable Neo-Bank Kivy UI components:
- RoundedCard, PillButton, SleekProgressBar
- VectorIcon (crisp canvas-drawn icons that render reliably on Android & Desktop)
- IconPillButton, FintechTextInput, FintechSpinner
- SwipeableTransactionRow (swipe-left to delete + tap for receipt)
- show_fintech_modal (modern animated modal popup with icon badge)
"""

from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget


class RoundedCard(BoxLayout):
    def __init__(self, bg_color, border_color, radius_dp=20, border_width=1.1, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._border_color = border_color
        self._radius = dp(radius_dp)
        self._border_width = border_width
        with self.canvas.before:
            self._c_bg = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            if border_color is not None:
                self._c_line = Color(*border_color)
                self._line = Line(
                    rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius),
                    width=border_width,
                )
            else:
                self._line = None
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


class PillButton(Button):
    def __init__(self, bg_color, text_color, border_color=None, radius_dp=16, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_color
        self.bold = True
        self._base_bg = list(bg_color)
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
        self.bind(on_press=self._on_press_fx, on_release=self._on_release_fx)

    def _on_press_fx(self, *_):
        self.opacity = 0.78

    def _on_release_fx(self, *_):
        self.opacity = 1.0

    def _update_canvas(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


class VectorIcon(Widget):
    """Crisp canvas-drawn vector icon so Android never shows missing-glyph boxes."""

    def __init__(self, name: str, color, icon_size_dp=18, **kwargs):
        super().__init__(**kwargs)
        self.icon_name = name
        self.icon_color = color
        self.icon_size_dp = icon_size_dp
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def _redraw(self, *_):
        self.canvas.clear()
        s = min(self.width, self.height, dp(self.icon_size_dp))
        if s <= 2:
            s = dp(self.icon_size_dp)
        cx = self.center_x
        cy = self.center_y
        r = s * 0.42
        lw = max(1.4, dp(1.7))

        with self.canvas:
            Color(*self.icon_color)
            n = self.icon_name

            if n in ("eye", "eye_off"):
                # Outer eye almond using two curved arcs
                Line(bezier=[cx - r, cy, cx - r * 0.45, cy + r * 0.7, cx + r * 0.45, cy + r * 0.7, cx + r, cy], width=lw)
                Line(bezier=[cx - r, cy, cx - r * 0.45, cy - r * 0.7, cx + r * 0.45, cy - r * 0.7, cx + r, cy], width=lw)
                pr = r * 0.34
                Line(circle=(cx, cy, pr), width=lw)
                if n == "eye_off":
                    Line(points=[cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85], width=lw * 1.15)

            elif n == "plus":
                Line(points=[cx - r * 0.8, cy, cx + r * 0.8, cy], width=lw)
                Line(points=[cx, cy - r * 0.8, cx, cy + r * 0.8], width=lw)

            elif n == "back":
                Line(points=[cx + r * 0.35, cy + r * 0.75, cx - r * 0.45, cy, cx + r * 0.35, cy - r * 0.75], width=lw)

            elif n == "chevron_right":
                Line(points=[cx - r * 0.3, cy + r * 0.65, cx + r * 0.35, cy, cx - r * 0.3, cy - r * 0.65], width=lw)

            elif n == "chevron_down":
                Line(points=[cx - r * 0.6, cy + r * 0.25, cx, cy - r * 0.35, cx + r * 0.6, cy + r * 0.25], width=lw)

            elif n == "trash":
                # Lid + handle + bin body
                Line(points=[cx - r * 0.8, cy + r * 0.55, cx + r * 0.8, cy + r * 0.55], width=lw)
                Line(points=[cx - r * 0.3, cy + r * 0.55, cx - r * 0.22, cy + r * 0.85, cx + r * 0.22, cy + r * 0.85, cx + r * 0.3, cy + r * 0.55], width=lw)
                Line(points=[cx - r * 0.62, cy + r * 0.52, cx - r * 0.5, cy - r * 0.82, cx + r * 0.5, cy - r * 0.82, cx + r * 0.62, cy + r * 0.52], width=lw)
                Line(points=[cx - r * 0.2, cy + r * 0.25, cx - r * 0.16, cy - r * 0.52], width=lw * 0.85)
                Line(points=[cx + r * 0.2, cy + r * 0.25, cx + r * 0.16, cy - r * 0.52], width=lw * 0.85)

            elif n == "edit":
                Line(points=[cx - r * 0.75, cy - r * 0.75, cx - r * 0.5, cy - r * 0.2, cx + r * 0.45, cy + r * 0.75, cx + r * 0.8, cy + r * 0.4, cx - r * 0.15, cy - r * 0.55, cx - r * 0.75, cy - r * 0.75], width=lw)

            elif n == "ledger":
                Line(rounded_rectangle=(cx - r * 0.85, cy - r * 0.65, r * 1.7, r * 1.3, dp(3)), width=lw)
                Line(points=[cx - r * 0.85, cy + r * 0.18, cx + r * 0.85, cy + r * 0.18], width=lw)
                Ellipse(pos=(cx + r * 0.28, cy - r * 0.3), size=(r * 0.28, r * 0.28))

            elif n == "chart":
                Line(points=[cx - r * 0.8, cy - r * 0.75, cx + r * 0.85, cy - r * 0.75], width=lw)
                Line(points=[cx - r * 0.5, cy - r * 0.75, cx - r * 0.5, cy - r * 0.1], width=lw * 1.5)
                Line(points=[cx, cy - r * 0.75, cx, cy + r * 0.65], width=lw * 1.5)
                Line(points=[cx + r * 0.5, cy - r * 0.75, cx + r * 0.5, cy + r * 0.25], width=lw * 1.5)

            elif n == "target":
                Line(circle=(cx, cy, r * 0.85), width=lw)
                Line(circle=(cx, cy, r * 0.42), width=lw)
                Ellipse(pos=(cx - r * 0.14, cy - r * 0.14), size=(r * 0.28, r * 0.28))

            elif n == "settings":
                Line(circle=(cx, cy, r * 0.42), width=lw)
                Line(circle=(cx, cy, r * 0.78), width=lw, dash_length=dp(2.5), dash_offset=dp(2.2))

            elif n == "bell":
                Line(bezier=[cx - r * 0.65, cy - r * 0.35, cx - r * 0.6, cy + r * 0.75, cx + r * 0.6, cy + r * 0.75, cx + r * 0.65, cy - r * 0.35], width=lw)
                Line(points=[cx - r * 0.85, cy - r * 0.35, cx + r * 0.85, cy - r * 0.35], width=lw)
                Line(circle=(cx, cy - r * 0.65, r * 0.18), width=lw)

            elif n == "sun":
                Line(circle=(cx, cy, r * 0.44), width=lw)
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)):
                    Line(points=[cx + dx * r * 0.65, cy + dy * r * 0.65, cx + dx * r * 0.92, cy + dy * r * 0.92], width=lw * 0.9)

            elif n == "moon":
                Line(circle=(cx, cy, r * 0.75, 45, 315), width=lw)
                Line(circle=(cx + r * 0.32, cy + r * 0.2, r * 0.55, 110, 290), width=lw)

            elif n == "lock":
                Line(rounded_rectangle=(cx - r * 0.68, cy - r * 0.78, r * 1.36, r * 0.95, dp(3)), width=lw)
                Line(circle=(cx, cy + r * 0.18, r * 0.42, -90, 90), width=lw)
                Ellipse(pos=(cx - r * 0.13, cy - r * 0.4), size=(r * 0.26, r * 0.26))

            elif n == "shield":
                Line(points=[cx, cy + r * 0.88, cx + r * 0.75, cy + r * 0.52, cx + r * 0.62, cy - r * 0.28, cx, cy - r * 0.88, cx - r * 0.62, cy - r * 0.28, cx - r * 0.75, cy + r * 0.52, cx, cy + r * 0.88], width=lw)

            elif n == "download":
                Line(points=[cx, cy + r * 0.78, cx, cy - r * 0.35], width=lw)
                Line(points=[cx - r * 0.45, cy + r * 0.05, cx, cy - r * 0.4, cx + r * 0.45, cy + r * 0.05], width=lw)
                Line(points=[cx - r * 0.78, cy - r * 0.72, cx + r * 0.78, cy - r * 0.72], width=lw)

            elif n == "search":
                Line(circle=(cx - r * 0.14, cy + r * 0.14, r * 0.55), width=lw)
                Line(points=[cx + r * 0.25, cy - r * 0.25, cx + r * 0.82, cy - r * 0.82], width=lw * 1.15)

            elif n == "exit":
                Line(points=[cx + r * 0.2, cy + r * 0.75, cx - r * 0.65, cy + r * 0.75, cx - r * 0.65, cy - r * 0.75, cx + r * 0.2, cy - r * 0.75], width=lw)
                Line(points=[cx - r * 0.1, cy, cx + r * 0.82, cy], width=lw)
                Line(points=[cx + r * 0.45, cy + r * 0.38, cx + r * 0.85, cy, cx + r * 0.45, cy - r * 0.38], width=lw)

            elif n == "check":
                Line(points=[cx - r * 0.7, cy - r * 0.05, cx - r * 0.15, cy - r * 0.55, cx + r * 0.75, cy + r * 0.55], width=lw * 1.15)


class IconPillButton(ButtonBehavior, RoundedCard):
    """Modern clickable rounded pill containing a VectorIcon and optional text."""

    def __init__(
        self,
        icon_name: str,
        bg_color,
        icon_color,
        text: str = "",
        text_color=None,
        border_color=None,
        radius_dp=16,
        icon_size_dp=17,
        font_size_dp=12,
        vertical: bool = False,
        **kwargs,
    ):
        super().__init__(
            bg_color=bg_color,
            border_color=border_color,
            radius_dp=radius_dp,
            orientation="vertical" if vertical else "horizontal",
            padding=[dp(10), dp(6)] if not vertical else [dp(4), dp(5)],
            spacing=dp(6) if not vertical else dp(2),
            **kwargs,
        )
        self.bind(on_press=lambda *_: setattr(self, "opacity", 0.75))
        self.bind(on_release=lambda *_: setattr(self, "opacity", 1.0))

        icon = VectorIcon(
            name=icon_name,
            color=icon_color,
            icon_size_dp=icon_size_dp,
            size_hint=(1, 0.55) if vertical else (None, 1),
            width=dp(icon_size_dp + 4),
        )
        self.add_widget(icon)

        if text:
            lbl = Label(
                text=text,
                color=text_color if text_color is not None else icon_color,
                bold=True,
                font_size=dp(font_size_dp),
                halign="center" if vertical else "left",
                valign="middle",
                size_hint=(1, 0.45) if vertical else (1, 1),
            )
            lbl.bind(size=lbl.setter("text_size"))
            self.add_widget(lbl)


class FintechTextInput(RoundedCard):
    """Styled Neo-Bank input field inside a RoundedCard."""

    def __init__(
        self,
        palette: dict,
        text: str = "",
        hint_text: str = "",
        input_filter=None,
        leading_icon: str = None,
        height_dp: int = 44,
        on_text_change=None,
        on_validate=None,
        **kwargs,
    ):
        super().__init__(
            bg_color=palette["surface_elevated"],
            border_color=palette["border"],
            radius_dp=14,
            orientation="horizontal",
            padding=[dp(12), dp(2)],
            spacing=dp(8),
            size_hint_y=None,
            height=dp(height_dp),
            **kwargs,
        )
        if leading_icon:
            self.add_widget(
                VectorIcon(
                    name=leading_icon,
                    color=palette["text_muted"],
                    icon_size_dp=16,
                    size_hint=(None, 1),
                    width=dp(20),
                )
            )
        self.input = TextInput(
            text=text,
            hint_text=hint_text,
            input_filter=input_filter,
            multiline=False,
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=palette["text_primary"],
            hint_text_color=palette["text_muted"],
            cursor_color=palette["accent_indigo"],
            font_size=dp(13),
            padding=[0, dp(12), 0, dp(10)],
        )
        if on_text_change:
            self.input.bind(text=lambda _, val: on_text_change(val))
        if on_validate:
            self.input.bind(on_text_validate=lambda inst: on_validate(inst.text))
        self.add_widget(self.input)

    @property
    def text(self) -> str:
        return self.input.text

    @text.setter
    def text(self, val: str):
        self.input.text = val


class FintechSpinner(Spinner):
    """Styled dropdown spinner matching the Neo-Bank palette."""

    def __init__(self, palette: dict, text: str, values: list, height_dp: int = 44, **kwargs):
        class _Opt(SpinnerOption):
            def __init__(self, **okw):
                super().__init__(**okw)
                self.background_normal = ""
                self.background_down = ""
                self.background_color = palette["surface_elevated"]
                self.color = palette["text_primary"]
                self.font_size = dp(13)
                self.height = dp(40)

        super().__init__(
            text=text,
            values=values,
            option_cls=_Opt,
            size_hint_y=None,
            height=dp(height_dp),
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            color=palette["text_primary"],
            font_size=dp(13),
            bold=True,
            **kwargs,
        )
        self._radius = dp(14)
        with self.canvas.before:
            Color(*palette["surface_elevated"])
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            Color(*palette["border"])
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._radius), width=1.0)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)


class SwipeableTransactionRow(FloatLayout):
    """Transaction row supporting swipe-left to delete (with trash reveal) and tap to open receipt."""

    def __init__(self, palette: dict, foreground_card: Widget, on_tap, on_swipe_delete, height_dp=68, **kwargs):
        super().__init__(size_hint_y=None, height=dp(height_dp), **kwargs)
        self._palette = palette
        self._on_tap = on_tap
        self._on_swipe_delete = on_swipe_delete
        self._start_x = 0.0
        self._start_y = 0.0
        self._dragging = False
        self._base_x = 0.0
        self._deleted = False

        # Background Delete Layer
        bg_del = RoundedCard(
            bg_color=palette["accent_rose"],
            border_color=None,
            radius_dp=18,
            orientation="horizontal",
            padding=[dp(18), 0],
            spacing=dp(8),
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
        )
        bg_del.add_widget(Widget())
        bg_del.add_widget(VectorIcon("trash", palette["white"], icon_size_dp=18, size_hint=(None, 1), width=dp(22)))
        lbl_del = Label(text="Delete", color=palette["white"], bold=True, font_size=dp(12), size_hint=(None, 1), width=dp(46))
        bg_del.add_widget(lbl_del)
        self.add_widget(bg_del)

        # Foreground Card
        self.fg = foreground_card
        self.fg.size_hint = (1, 1)
        self.fg.pos_hint = {}
        self.add_widget(self.fg)
        self.bind(pos=self._sync_fg, size=self._sync_fg)

    def _sync_fg(self, *_):
        if not self._dragging and not self._deleted:
            self.fg.pos = self.pos
            self.fg.size = self.size
            self._base_x = self.x

    def on_touch_down(self, touch):
        if self._deleted or not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._start_x = touch.x
        self._start_y = touch.y
        self._dragging = False
        self._base_x = self.x
        return True

    def on_touch_move(self, touch):
        if self._deleted:
            return False
        if touch.grab_current is self or (not self._dragging and self.collide_point(self._start_x, self._start_y)):
            dx = touch.x - self._start_x
            dy = touch.y - self._start_y
            if not self._dragging:
                if abs(dx) > dp(12) and abs(dx) > abs(dy) * 1.2:
                    self._dragging = True
                    touch.grab(self)
                else:
                    return super().on_touch_move(touch)
            if self._dragging:
                offset = min(0.0, max(-dp(130), dx))
                self.fg.x = self._base_x + offset
                return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self._deleted:
            return False
        if touch.grab_current is self:
            touch.ungrab(self)
            dx = self.fg.x - self._base_x
            self._dragging = False
            if dx <= -dp(68):
                self._deleted = True
                anim = Animation(x=self._base_x - self.width - dp(20), opacity=0, d=0.16, t="out_quad")
                anim.bind(on_complete=lambda *_: self._on_swipe_delete())
                anim.start(self.fg)
            else:
                Animation(x=self._base_x, d=0.15, t="out_back").start(self.fg)
            return True

        if self.collide_point(*touch.pos) and self.collide_point(self._start_x, self._start_y):
            if abs(touch.x - self._start_x) < dp(10) and abs(touch.y - self._start_y) < dp(10):
                if self._on_tap:
                    self._on_tap()
                return True
        return super().on_touch_up(touch)


class SleekProgressBar(Widget):
    def __init__(self, track_color, fill_color, progress=0.0, **kwargs):
        super().__init__(**kwargs)
        self._progress = max(0.0, min(1.0, progress))
        with self.canvas:
            self._c_track = Color(*track_color)
            self._track = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(5)])
            self._c_fill = Color(*fill_color)
            self._fill = RoundedRectangle(pos=self.pos, size=(self.width * self._progress, self.height), radius=[dp(5)])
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
        self._fill.size = (max(dp(6) if self._progress > 0 else 0, self.width * self._progress), self.height)


def show_fintech_modal(
    palette: dict,
    title: str,
    content_widget: Widget,
    buttons: list,
    icon_name: str = None,
    icon_color=None,
    subtitle: str = None,
) -> ModalView:
    """Builds a modern, animated Neo-Bank styled modal popup with optional icon badge."""
    modal = ModalView(size_hint=(0.9, None), background="", background_color=(0, 0, 0, 0.72), auto_dismiss=True)
    card = RoundedCard(
        bg_color=palette["surface"],
        border_color=palette["border"],
        radius_dp=24,
        border_width=1.2,
        orientation="vertical",
        padding=dp(20),
        spacing=dp(14),
        size_hint_y=None,
        opacity=0,
    )
    card.bind(minimum_height=card.setter("height"))

    # Header with optional circular icon badge
    hdr = BoxLayout(size_hint_y=None, height=dp(40) if subtitle else dp(34), spacing=dp(12))
    if icon_name:
        ic_col = icon_color if icon_color is not None else palette["accent_indigo"]
        badge = RoundedCard(
            bg_color=[ic_col[0], ic_col[1], ic_col[2], 0.16],
            border_color=None,
            radius_dp=12,
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            pos_hint={"center_y": 0.5},
        )
        badge.add_widget(VectorIcon(icon_name, ic_col, icon_size_dp=18))
        hdr.add_widget(badge)

    title_col = BoxLayout(orientation="vertical", spacing=dp(2))
    lbl_title = Label(
        text=title,
        font_size=dp(17),
        bold=True,
        color=palette["text_primary"],
        halign="left",
        valign="middle",
    )
    lbl_title.bind(size=lbl_title.setter("text_size"))
    title_col.add_widget(lbl_title)
    if subtitle:
        lbl_sub = Label(
            text=subtitle,
            font_size=dp(11),
            color=palette["text_secondary"],
            halign="left",
            valign="middle",
        )
        lbl_sub.bind(size=lbl_sub.setter("text_size"))
        title_col.add_widget(lbl_sub)
    hdr.add_widget(title_col)
    card.add_widget(hdr)

    card.add_widget(content_widget)

    btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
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
            bg = palette["surface_elevated"]
            fg = palette["text_primary"]
            border = palette["border"]

        btn = PillButton(
            text=btn_text,
            bg_color=bg,
            text_color=fg,
            border_color=border,
            font_size=dp(13),
            radius_dp=14,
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
    Animation(opacity=1, d=0.16, t="out_quad").start(card)
    return modal
