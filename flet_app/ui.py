"""
ui.py - CM Toolkit design system for the Flet (Flutter) app.

Same "field instrument dark" look as the Kivy app (theme.py): graphite
surfaces, one accent per tool, status colours with words, Roboto Mono for
readings, an 8 dp grid and 48 dp touch targets - now drawn by Flutter, so
text, curves and charts are antialiased and transitions animate.
"""
import flet as ft

# neutrals
BG = "#0E1116"
CARD = "#161B22"
RAISED = "#1E242D"
LINE = "#252C36"
FIELD_LINE = "#2E3642"
SELECTED = "#2A323D"
TEXT = "#E8ECF1"
TEXT_2 = "#A7B0BC"
TEXT_3 = "#8C96A3"
ICON = "#6B7582"
ON_ACCENT = "#0B0F14"

ACCENTS = {
    "cmdx": "#4C9BF5", "rotor": "#22C3B4", "bearing": "#F5A23A", "laser": "#A97BF5",
    "turbo": "#F0606E", "basics": "#4CCB74", "sim": "#F05B9C",
}
GOOD, ALERT, DANGER = "#4ADE80", "#FBBF24", "#F87171"
SERIES = {"blue": "#5B9CF6", "green": "#4CCB74", "orange": "#F59E42", "red": "#F0606E",
          "purple": "#B18CFF", "amber": "#F5C542", "teal": "#2EC4B6", "grey": "#8C96A3"}

MONO = "RobotoMono"
FS_CAPTION, FS_BODY, FS_TITLE, FS_HEADER, FS_DISPLAY = 12, 14, 16, 20, 28


def soft(hex_color, alpha=0.16):
    """The colour at low strength (#AARRGGBB)."""
    return "#%02X%s" % (int(alpha * 255), hex_color.lstrip("#"))


def theme(accent):
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=accent, on_primary=ON_ACCENT, secondary=accent,
            surface=CARD, on_surface=TEXT, on_surface_variant=TEXT_2,
            outline=FIELD_LINE, outline_variant=LINE,
            surface_container_highest=RAISED,
        ),
        font_family="Roboto",
    )


def caption(text, color=TEXT_3):
    return ft.Container(
        ft.Text(text.upper(), size=FS_CAPTION, weight=ft.FontWeight.W_600, color=color),
        padding=ft.Padding(8, 0, 8, 0))


def card(*controls, padding=16, spacing=12, bgcolor=CARD, border_color=LINE):
    return ft.Container(
        content=ft.Column(list(controls), spacing=spacing, tight=True),
        bgcolor=bgcolor, padding=padding, border_radius=12,
        border=ft.Border.all(1, border_color))


def body(text, color=TEXT_2, size=FS_BODY, selectable=False):
    return ft.Text(text, size=size, color=color, selectable=selectable)


def mono(text, size=FS_BODY, color=TEXT, weight=ft.FontWeight.W_500):
    return ft.Text(text, size=size, color=color, font_family=MONO, weight=weight)


def icon_tile(icon, accent, size=40):
    return ft.Container(
        ft.Icon(icon, color=accent, size=size * 0.55),
        width=size, height=size, border_radius=10, bgcolor=soft(accent),
        alignment=ft.Alignment.CENTER)


def segmented(options, value, on_change, accent):
    """A full-width segmented control; options = [(key, label)]."""
    return ft.SegmentedButton(
        segments=[ft.Segment(value=k, label=ft.Text(t, size=13, weight=ft.FontWeight.W_600))
                  for k, t in options],
        selected=[value], allow_empty_selection=False, allow_multiple_selection=False,
        show_selected_icon=False, on_change=on_change, expand=True,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.SELECTED: accent, ft.ControlState.DEFAULT: "#00000000"},
            color={ft.ControlState.SELECTED: ON_ACCENT, ft.ControlState.DEFAULT: TEXT_2},
            side=ft.BorderSide(1, FIELD_LINE),
            padding=ft.Padding(4, 12, 4, 12),
        ))


def labelled(label, control):
    return ft.Column([ft.Text(label, size=FS_CAPTION, color=TEXT_3), control], spacing=6, tight=True)


def header(title, subtitle, accent, on_back):
    """The one header every screen shows."""
    return ft.Container(
        ft.Row([
            ft.IconButton(ft.Icons.ARROW_BACK_IOS_NEW_ROUNDED, icon_color=TEXT, icon_size=20,
                          on_click=on_back, tooltip="Back",
                          style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))),
            ft.Column([
                ft.Text(title, size=FS_HEADER, weight=ft.FontWeight.BOLD, color=TEXT,
                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                subtitle if isinstance(subtitle, ft.Control) else
                ft.Text(subtitle, size=FS_CAPTION, color=TEXT_2, max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS),
            ], spacing=0, expand=True, tight=True),
            ft.Container(width=10, height=10, border_radius=5, bgcolor=accent),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
        padding=ft.Padding(4, 10, 16, 10), bgcolor=BG,
        border=ft.Border(bottom=ft.BorderSide(1, LINE)))


def footer():
    return ft.Container(ft.Text("Built by Gnaneswar", size=FS_CAPTION, color=TEXT_3),
                        alignment=ft.Alignment.CENTER, padding=ft.Padding(0, 16, 0, 24))
