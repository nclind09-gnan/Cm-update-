"""
CM Toolkit - modern interface pilot (Flet / Flutter).

A side-by-side trial of the same app drawn by Flutter instead of Kivy:
Home and the Bearing Defect Lab. The physics is the same code as the
Kivy app (bearing_engine.py, fault_engine.py, bearing_data.py, copied in
unchanged), so the numbers match; only the interface is new.

Run on a PC:   flet run main.py        Build:  flet build apk
"""
import flet as ft

import bearing_engine as BE
import ui
from charts import Chart, nice_step

ACCENT_SIM = ui.ACCENTS["sim"]
DEFECT_COLOR = {"bpfo": ui.SERIES["blue"], "bpfi": ui.SERIES["red"],
                "ball": ui.SERIES["green"], "ftf": ui.SERIES["amber"]}

TOOLS = [
    # key, title, subtitle, accent, icon, group, built in this pilot
    ("cmdx", "CM/DX Diagnostics", "Fault wizard, spectrum, severity, report", "cmdx",
     ft.Icons.MONITOR_HEART_OUTLINED, "field"),
    ("rotor", "Rotor Balance", "Single & two plane, trial weight, split, trim", "rotor",
     ft.Icons.ROTATE_RIGHT_ROUNDED, "field"),
    ("bearing", "Bearing Freq", "14,535 bearings - BPFO BPFI BSF FTF", "bearing",
     ft.Icons.TRIP_ORIGIN_ROUNDED, "field"),
    ("laser", "Laser Align", "Foot corrections, soft foot, tolerances", "laser",
     ft.Icons.STRAIGHTEN_ROUNDED, "field"),
    ("basics", "Basics", "14 topics", "basics", ft.Icons.MENU_BOOK_OUTLINED, "learn"),
    ("turbo", "Turbo", "32 insights", "turbo", ft.Icons.WIND_POWER_OUTLINED, "learn"),
    ("sim", "Simulation", "7 labs", "sim", ft.Icons.SSID_CHART_ROUNDED, "learn"),
]

LABS = [
    ("bearing", "Bearing Defect Lab", "Outer, inner, ball, cage: stages, spectrum and envelope",
     ft.Icons.TRIP_ORIGIN_ROUNDED),
    ("balance", "Balance Demo", "Single-plane job on one screen, live vectors", ft.Icons.ROTATE_RIGHT_ROUNDED),
    ("fault", "Fault Signature", "Waveform and spectrum of 27 machinery faults", ft.Icons.MONITOR_HEART_OUTLINED),
    ("orbit", "Orbit", "Two probes, live orbit shape with Keyphasor dots", ft.Icons.ADJUST_ROUNDED),
    ("resonance", "Resonance", "Two criticals: Bode, shaft shape, AF and margin", ft.Icons.GRAPHIC_EQ_ROUNDED),
    ("phase", "Phase Survey", "Tap points, read phase, find the fault", ft.Icons.STRAIGHTEN_ROUNDED),
    ("waveform", "Waveform Builder", "Five waves, merged waveform, spectrum", ft.Icons.WAVES_ROUNDED),
]


# ======================================================================
# list rows and tiles
# ======================================================================
def list_row(title, subtitle, accent, icon, on_click, first, last, badge=None):
    radius = ft.BorderRadius(12 if first else 0, 12 if first else 0, 12 if last else 0, 12 if last else 0)
    trailing = [ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=ui.ICON, size=22)]
    if badge:
        trailing.insert(0, ft.Container(ft.Text(badge, size=11, weight=ft.FontWeight.W_600, color=ui.TEXT_3),
                                        padding=ft.Padding(8, 2, 8, 2), border_radius=8, bgcolor=ui.RAISED))
    return ft.Container(
        ft.Row([
            ui.icon_tile(icon, accent),
            ft.Column([
                ft.Text(title, size=ui.FS_TITLE, weight=ft.FontWeight.W_600, color=ui.TEXT),
                ft.Text(subtitle, size=13, color=ui.TEXT_2, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ], spacing=2, expand=True, tight=True),
            *trailing,
        ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding(14, 14, 10, 14), bgcolor=ui.CARD, border_radius=radius,
        border=ft.Border(bottom=ft.BorderSide(1, ui.LINE)) if not last else None,
        ink=True, on_click=on_click)


def group(rows):
    return ft.Container(ft.Column(rows, spacing=0), border_radius=12, border=ft.Border.all(1, ui.LINE),
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS)


def tile(title, subtitle, accent, icon, on_click):
    return ft.Container(
        ft.Column([
            ui.icon_tile(icon, accent, 36),
            ft.Container(expand=True),
            ft.Text(title, size=15, weight=ft.FontWeight.W_600, color=ui.TEXT),
            ft.Text(subtitle, size=12, color=ui.TEXT_2),
        ], spacing=2),
        height=120, expand=True, padding=14, bgcolor=ui.CARD, border_radius=12,
        border=ft.Border.all(1, ui.LINE), ink=True, on_click=on_click)


# ======================================================================
# the app
# ======================================================================
class CMApp:
    def __init__(self, page: ft.Page):
        self.page = page
        page.title = "CM Toolkit"
        page.theme_mode = ft.ThemeMode.DARK
        page.dark_theme = ui.theme(ui.ACCENTS["cmdx"])
        page.theme = page.dark_theme
        page.bgcolor = ui.BG
        page.padding = 0
        page.fonts = {ui.MONO: "fonts/RobotoMono-Regular.ttf"}
        page.on_view_pop = self._view_pop
        page.views.clear()
        page.views.append(self._home())
        page.update()

    # -- navigation --------------------------------------------------------
    def push(self, view):
        self.page.views.append(view)
        self.page.update()

    def back(self, e=None):
        if len(self.page.views) > 1:
            self.page.views.pop()
            self.page.update()

    def _view_pop(self, e):
        self.back()

    def soon(self, name):
        self.page.show_dialog(ft.SnackBar(
            ft.Text("%s moves over in the next step. Use the main app for it today." % name,
                    color=ui.TEXT),
            bgcolor=ui.RAISED, behavior=ft.SnackBarBehavior.FLOATING, duration=2500))

    def _view(self, route, controls, title, subtitle, accent):
        return ft.View(
            route=route, bgcolor=ui.BG, padding=0, spacing=0,
            controls=[
                ft.SafeArea(ft.Column([
                    ui.header(title, subtitle, accent, self.back),
                    ft.ListView(controls, expand=True, padding=ft.Padding(16, 16, 16, 8), spacing=12),
                ], spacing=0, expand=True), expand=True),
            ])

    # -- home --------------------------------------------------------------
    def _open_tool(self, key, title):
        if key == "sim":
            self.push(self._sim_menu())
        else:
            self.soon(title)

    def _home(self):
        field = [t for t in TOOLS if t[5] == "field"]
        learn = [t for t in TOOLS if t[5] == "learn"]
        rows = [list_row(t, s, ui.ACCENTS[a], ic, (lambda e, k=k, t=t: self._open_tool(k, t)),
                         i == 0, i == len(field) - 1)
                for i, (k, t, s, a, ic, _g) in enumerate(field)]

        brand = ft.Row([
            ft.Container(ft.Image(src="icon.png", width=44, height=44, fit=ft.BoxFit.COVER),
                         width=44, height=44, border_radius=12, clip_behavior=ft.ClipBehavior.ANTI_ALIAS),
            ft.Column([
                ft.Text("CM Toolkit", size=ui.FS_DISPLAY, weight=ft.FontWeight.BOLD, color=ui.TEXT),
                ft.Text("Condition monitoring field kit", size=13, color=ui.TEXT_2),
            ], spacing=0, tight=True),
        ], spacing=14)

        feature = ft.Container(
            ft.Column([
                ft.Row([
                    ft.Container(ft.Text("NEW", size=11, weight=ft.FontWeight.BOLD, color=ui.ON_ACCENT),
                                 bgcolor=ACCENT_SIM, padding=ft.Padding(8, 2, 8, 2), border_radius=6),
                    ft.Text("Simulation", size=12, color=ui.TEXT_2),
                ], spacing=8),
                ft.Text("Bearing Defect Lab", size=ui.FS_HEADER, weight=ft.FontWeight.BOLD, color=ui.TEXT),
                ft.Text("See an outer race defect grow from stage 1 to 4 in the waveform, "
                        "spectrum and envelope.", size=13, color=ui.TEXT_2),
                self._mini_envelope(),
                ft.Row([ft.Text("Open the lab", size=14, weight=ft.FontWeight.W_600, color=ACCENT_SIM),
                        ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, color=ACCENT_SIM, size=18)], spacing=6),
            ], spacing=8),
            padding=16, border_radius=16, bgcolor=ui.soft(ACCENT_SIM, 0.08),
            border=ft.Border.all(1, ui.soft(ACCENT_SIM, 0.35)), ink=True,
            on_click=lambda e: self.push(BearingLab(self).view))

        return ft.View(
            route="/", bgcolor=ui.BG, padding=0,
            controls=[ft.SafeArea(ft.ListView([
                brand,
                ft.Container(height=4),
                feature,
                ui.caption("Field tools"),
                group(rows),
                ui.caption("Learn"),
                ft.Row([tile(t, s, ui.ACCENTS[a], ic, (lambda e, k=k, t=t: self._open_tool(k, t)))
                        for k, t, s, a, ic, _g in learn], spacing=10),
                ui.footer(),
            ], padding=ft.Padding(16, 24, 16, 0), spacing=12, expand=True), expand=True)])

    def _mini_envelope(self):
        """A small live preview: the real envelope spectrum of a stage 2 outer race defect."""
        try:
            A = BE.analyse(BE.Setup())
            ch = Chart(height=110)
            ch.set_data({"kind": "spec", "mag": A["env"], "df": A["df"], "fmax": 500.0, "unit": "gE",
                         "marks": [(h * A["fd"], A["line"] if h == 1 else "", DEFECT_COLOR["bpfo"], "line")
                                   for h in (1, 2, 3, 4)]})
            ch.bgcolor = ui.soft(ui.BG, 0.6)
            return ch
        except Exception:
            return ft.Container()

    # -- simulation menu ---------------------------------------------------
    def _sim_menu(self):
        rows = []
        for i, (k, t, s, ic) in enumerate(LABS):
            ready = k == "bearing"
            rows.append(list_row(
                t, s, ACCENT_SIM if ready else ui.ICON, ic,
                (lambda e: self.push(BearingLab(self).view)) if ready else (lambda e, t=t: self.soon(t)),
                i == 0, i == len(LABS) - 1, badge=None if ready else "Soon"))
        return self._view("/sim", [
            ui.body("Interactive teaching tools. The Bearing Defect Lab is the first one rebuilt "
                    "in the new interface."),
            group(rows), ui.footer()], "Simulation", "7 labs", ACCENT_SIM)


# ======================================================================
# Bearing Defect Lab
# ======================================================================
class BearingLab:
    def __init__(self, app):
        self.app = app
        self.st = BE.Setup()
        self.source = "catalog"
        self.matches = []
        self.bearing_name = "6205"
        self.view_kind = "env"
        self.spec_unit = "vel"
        self.A = None

        acc = ACCENT_SIM
        # --- chart block (the content comes first) ---
        self.seg_view = ui.segmented([("wave", "Waveform"), ("spec", "Spectrum"), ("env", "Envelope")],
                                     "env", self._set_view, acc)
        self.seg_unit = ui.segmented([("vel", "Velocity 0-1 kHz"), ("acc", "Accel 0-5 kHz")],
                                     "vel", self._set_unit, acc)
        self.seg_band = ui.segmented([("below", "Below"), ("on", "On resonance"), ("above", "High")],
                                     "on", self._set_band, acc)
        self.opt_box = ft.Container()
        self.chart = Chart(height=270)
        self.chart_meta = ft.Text("", size=12, color=ui.TEXT_3)
        self.chart_note = ft.Text("", size=13, color=ui.TEXT_2)
        self.metrics = ft.ResponsiveRow(spacing=8, run_spacing=8)

        # --- bearing ---
        self.seg_src = ui.segmented([("catalog", "Catalogue"), ("geometry", "Geometry")], "catalog",
                                    self._set_source, acc)
        self.model_in = ft.TextField(value="6205", label="Bearing number", dense=True, expand=True,
                                     text_style=ft.TextStyle(font_family=ui.MONO, size=15),
                                     border_color=ui.FIELD_LINE, focused_border_color=acc,
                                     border_radius=10, on_submit=lambda e: self._find())
        self.match_dd = ft.Dropdown(label="Match", options=[], expand=True, dense=True,
                                    border_color=ui.FIELD_LINE, focused_border_color=acc,
                                    border_radius=10, on_select=self._pick_match,
                                    menu_height=320)
        self.cat_box = ft.Column([
            ft.Row([self.model_in,
                    ft.FilledButton("Find", icon=ft.Icons.SEARCH_ROUNDED, on_click=lambda e: self._find(),
                                    height=48, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10),
                                                                     bgcolor=acc, color=ui.ON_ACCENT,
                                                                     icon_color=ui.ON_ACCENT))],
                   spacing=8),
            ft.Row([self.match_dd]),
        ], spacing=12)
        self.s_n = self._slider("Rolling elements", 9, 5, 30, 25, "%.0f", self._geo_changed)
        self.s_bd = self._slider("Ball / roller diameter", 7.94, 2, 50, 480, "%.2f mm", self._geo_changed)
        self.s_pd = self._slider("Pitch diameter", 39.04, 10, 400, 390, "%.1f mm", self._geo_changed)
        self.s_th = self._slider("Contact angle", 0, 0, 40, 40, "%.0f deg", self._geo_changed)
        self.geo_box = ft.Column([self.s_n[0], self.s_bd[0], self.s_pd[0], self.s_th[0]], spacing=4,
                                 visible=False)
        self.s_rpm = self._slider("Shaft speed", 1480, 300, 3600, 330, "%.0f rpm", self._changed)
        self.freq_table = ft.Column(spacing=0)
        self.freq_note = ft.Text("", size=12, color=ui.TEXT_3)

        # --- defect ---
        self.seg_def = ui.segmented([("bpfo", "Outer"), ("bpfi", "Inner"), ("ball", "Ball"), ("ftf", "Cage")],
                                    "bpfo", self._set_defect, acc)
        self.seg_stage = ui.segmented([("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")], "2",
                                      self._set_stage, acc)
        self.stage_txt = ft.Text("", size=13, color=ui.TEXT_2)
        self.s_fr = self._slider("Bearing / housing natural frequency", 3000, 1500, 4500, 60, "%.0f Hz",
                                 self._changed)

        # --- guide ---
        self.g_title = ft.Text("", size=ui.FS_TITLE, weight=ft.FontWeight.W_600, color=ui.TEXT)
        self.g_body = ft.Text("", size=13, color=ui.TEXT_2)
        self.g_points = ft.Column(spacing=8)

        controls = [
            ft.Row([self.seg_view]),
            self.opt_box,
            self.chart,
            self.chart_meta,
            ui.card(self.chart_note, padding=14),
            ui.caption("Readings"),
            self.metrics,
            ui.caption("Defect"),
            ui.card(ui.labelled("Where the damage is", ft.Row([self.seg_def])),
                    ui.labelled("Stage - how far it has gone", ft.Row([self.seg_stage])),
                    self.stage_txt, self.s_fr[0]),
            ui.caption("Bearing"),
            ui.card(ft.Row([self.seg_src]), self.cat_box, self.geo_box, self.s_rpm[0],
                    ft.Divider(height=1, color=ui.LINE), self.freq_table, self.freq_note),
            ui.caption("Reading the evidence"),
            ui.card(self.g_title, self.g_body, self.g_points),
            ui.footer(),
        ]
        self.header_sub = ft.Text("6205 - outer race - stage 2", size=ui.FS_CAPTION, color=ui.TEXT_2,
                                  max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        self.view = app._view("/sim/bearing", controls, "Bearing Defect Lab", self.header_sub, acc)
        self._find(quiet=True, update=False)

    # -- small builders ----------------------------------------------------
    def _slider(self, label, value, lo, hi, divisions, fmt, on_end):
        val = ft.Text(fmt % value, size=13, color=ui.TEXT, font_family=ui.MONO)

        def moving(e):
            val.value = fmt % e.control.value
            val.update()

        s = ft.Slider(value=value, min=lo, max=hi, divisions=divisions, on_change=moving,
                      on_change_end=lambda e: on_end(), active_color=ACCENT_SIM,
                      inactive_color=ui.FIELD_LINE, padding=ft.Padding(0, 4, 0, 4))
        box = ft.Column([
            ft.Row([ft.Text(label, size=13, color=ui.TEXT_2, expand=True), val]),
            s,
        ], spacing=0)
        return box, s

    def _metric(self, label, value, unit, note=None, color=ui.TEXT):
        return ft.Container(
            ft.Column([
                ft.Text(label, size=12, color=ui.TEXT_3),
                ft.Row([ft.Text(value, size=22, color=color, font_family=ui.MONO, weight=ft.FontWeight.W_600),
                        ft.Text(unit, size=12, color=ui.TEXT_3)], spacing=4,
                       vertical_alignment=ft.CrossAxisAlignment.END),
                ft.Text(note or " ", size=11, color=ui.TEXT_3),
            ], spacing=2, tight=True),
            col={"xs": 6, "sm": 4}, padding=12, bgcolor=ui.CARD, border_radius=12,
            border=ft.Border.all(1, ui.LINE))

    # -- controls ----------------------------------------------------------
    def _sel(self, e):
        return list(e.control.selected)[0]

    def _set_source(self, e):
        self.source = self._sel(e)
        self.cat_box.visible = self.source == "catalog"
        self.geo_box.visible = self.source == "geometry"
        if self.source == "catalog":
            self._find()
        else:
            self._geo_changed()

    def _find(self, quiet=False, update=True):
        self.matches = BE.find_bearing(self.model_in.value or "")
        if not self.matches:
            self.match_dd.options = [ft.DropdownOption(key="0", text="No match")]
            self.match_dd.value = "0"
            self.freq_note.value = ('No bearing in the catalogue matches "%s". Try the base number '
                                    'without suffixes, or switch to Geometry.' % self.model_in.value)
            self.freq_note.color = ui.ALERT
            if update:
                self.view.update()
            return
        self.match_dd.options = [ft.DropdownOption(key=str(i), text="%s  -  %s" % (r[0], b))
                                 for i, (b, r) in enumerate(self.matches)]
        self.match_dd.value = "0"
        self._use_match(0, update)

    def _pick_match(self, e):
        if self.matches:
            self._use_match(int(e.control.value or 0))

    def _use_match(self, i, update=True):
        brand, row = self.matches[i]
        self.st.orders = BE.catalog_orders(row)
        self.bearing_name = "%s %s" % (brand, row[0])
        self._changed(update)

    def _geo_changed(self):
        n, bd, pd, th = (self.s_n[1].value, self.s_bd[1].value, self.s_pd[1].value, self.s_th[1].value)
        if bd >= pd * 0.6:
            self.freq_note.value = "Ball diameter must be well below the pitch diameter."
            self.freq_note.color = ui.ALERT
            self.view.update()
            return
        self.st.orders = BE.geometry_orders(int(round(n)), bd, pd, th)
        self.bearing_name = "%d x %.2f mm on %.1f mm" % (int(round(n)), bd, pd)
        self._changed()

    def _set_defect(self, e):
        self.st.defect = self._sel(e)
        self._changed()

    def _set_stage(self, e):
        self.st.stage = int(self._sel(e))
        self._changed()

    def _set_view(self, e):
        self.view_kind = self._sel(e)
        self._show()

    def _set_unit(self, e):
        self.spec_unit = self._sel(e)
        self._show()

    def _set_band(self, e):
        self.st.band = self._sel(e)
        self._changed()

    # -- compute and show --------------------------------------------------
    def _changed(self, update=True):
        self.st.rpm = float(self.s_rpm[1].value)
        self.st.fr = float(self.s_fr[1].value)
        try:
            self.A = BE.analyse(self.st)
        except Exception as ex:                       # never leave a blank screen
            self.chart_note.value = "Could not compute: %s" % ex
            self.chart_note.color = ui.DANGER
            if update:
                self.view.update()
            return
        self._show(update)

    def _marks(self, harmonics=5):
        A, col = self.A, DEFECT_COLOR[self.st.defect]
        marks = []
        for h in range(1, harmonics + 1):
            hz = h * A["fd"]
            marks.append((hz, A["line"] if h == 1 else "%dx" % h, col, "line"))
            if A["fm"] > 0:
                for s in (-1, 1):
                    marks.append((hz + s * A["fm"], "", col, "side"))
        marks.append((A["f1"], "1X", ui.SERIES["grey"], "line"))   # last: the defect label wins a clash
        return marks

    def _show(self, update=True):
        A, st = self.A, self.st
        if A is None:
            return
        o, f1 = st.orders, A["f1"]
        col = DEFECT_COLOR[st.defect]
        name = BE.DEFECT_NAME[st.defect]
        self.header_sub.value = "%s - %s - stage %d" % (self.bearing_name, name.lower(), st.stage)

        # frequency table
        rows = [ft.Row([ft.Text("", width=56), ft.Text("", expand=True),
                        ft.Text("x RPM", size=11, color=ui.TEXT_3, width=64, text_align=ft.TextAlign.RIGHT),
                        ft.Text("Hz", size=11, color=ui.TEXT_3, width=72, text_align=ft.TextAlign.RIGHT)])]
        hot = {"bpfo": "BPFO", "bpfi": "BPFI", "ball": "2xBSF", "ftf": "FTF"}[st.defect]
        for nm, desc, order, hz, _cpm in BE.frequency_table(o, st.rpm):
            c = col if nm == hot else ui.TEXT
            rows.append(ft.Container(ft.Row([
                ft.Text(nm, size=13, color=c, font_family=ui.MONO, width=56, weight=ft.FontWeight.W_600),
                ft.Text(desc, size=13, color=ui.TEXT_2, expand=True),
                ft.Text("%.3f" % order, size=13, color=c, font_family=ui.MONO, width=64,
                        text_align=ft.TextAlign.RIGHT),
                ft.Text("%.2f" % hz, size=13, color=c, font_family=ui.MONO, width=72,
                        text_align=ft.TextAlign.RIGHT),
            ]), padding=ft.Padding(0, 6, 0, 6), border=ft.Border(top=ft.BorderSide(1, ui.LINE))))
        self.freq_table.controls = rows
        note = "%s - %d rolling elements." % (self.bearing_name, o["n"])
        if o.get("bsf_catalogue"):
            note += (" The catalogue's BSF column (%.3f) is about 2 x BSF, the ball-defect rate; "
                     "BSF here is worked out from the catalogue's FTF." % o["bsf_catalogue"])
        self.freq_note.value = note
        self.freq_note.color = ui.TEXT_3
        t, d = BE.STAGES[st.stage]
        self.stage_txt.value = "%s - %s" % (t, d)

        # view options
        self.opt_box.content = (ft.Row([self.seg_unit]) if self.view_kind == "spec" else
                                ui.labelled("Envelope filter band", ft.Row([self.seg_band]))
                                if self.view_kind == "env" else None)
        self.opt_box.visible = self.view_kind != "wave"
        self.chart_note.color = ui.TEXT_2

        if self.view_kind == "wave":
            n = min(len(A["x"]), int(BE.FS * max(3.0 / f1, 8.0 / max(A["fd"], 1e-6))))
            period = 1.0 / A["fd"] if A["fd"] > 0 else None
            self.chart.set_data({"kind": "wave", "x": A["x"], "fs": BE.FS, "n": n, "color": col,
                                 "period": period, "rev": 1.0 / f1,
                                 "period_text": ("impact spacing 1/%s = %.1f ms" % (A["line"], 1000.0 * period))
                                 if period else ""})
            self.chart_meta.value = ("Acceleration (g) on the bearing housing, %.0f ms. Coloured ticks: "
                                     "when the defect should be struck. Grey ticks: one shaft revolution."
                                     % (1000.0 * n / BE.FS))
            self.chart_note.value = self._wave_note()
        elif self.view_kind == "spec":
            if self.spec_unit == "vel":
                self.chart.set_data({"kind": "spec", "mag": A["vel"], "df": A["df"], "fmax": 1000.0,
                                     "unit": "mm/s", "marks": self._marks()})
                self.chart_meta.value = ("Velocity spectrum, 0-1000 Hz, mm/s peak - the route survey "
                                         "view. Dashed: %s harmonics; short ticks: sidebands." % A["line"])
            else:
                self.chart.set_data({"kind": "spec", "mag": A["acc"], "df": A["df"], "fmax": 5000.0,
                                     "unit": "g", "marks": [(A["ring"], "ringing", col, "line")],
                                     "band": A["band"], "band_color": col})
                self.chart_meta.value = ("Acceleration spectrum, 0-5 kHz, g peak. Shaded: where the "
                                         "envelope filter sits now.")
            self.chart_note.value = self._spec_note()
        else:
            fmax = min(1500.0, max(200.0, 5.6 * A["fd"] + 2 * A["fm"]))
            fmax = nice_step(fmax, 1)
            self.chart.set_data({"kind": "spec", "mag": A["env"], "df": A["df"], "fmax": fmax,
                                 "unit": "gE", "marks": self._marks()})
            lo, hi = A["band"]
            side = "1X" if st.defect == "bpfi" else ("FTF" if st.defect == "ball" else "no")
            self.chart_meta.value = ("Envelope spectrum (filter %.0f-%.0f Hz), gE. Dashed: %s and "
                                     "harmonics; short ticks: %s sidebands." % (lo, hi, A["line"], side))
            self.chart_note.value = self._env_note()

        s = A["stats"]
        ea, ef = A["env_at_defect"]
        crest_col = ui.ALERT if s["crest"] > 5 else ui.TEXT
        kurt_col = ui.ALERT if s["kurt"] > 4 else ui.TEXT
        self.metrics.controls = [
            self._metric("Overall velocity", "%.2f" % s["vel_rms"], "mm/s RMS", "10-1000 Hz"),
            self._metric("Envelope at %s" % A["line"], "%.3f" % ea, "gE", "found at %.1f Hz" % ef, col),
            self._metric("Accel peak", "%.2f" % s["acc_pk"], "g", "waveform peak"),
            self._metric("Accel RMS", "%.3f" % s["acc_rms"], "g", "broadband"),
            self._metric("Crest factor", "%.1f" % s["crest"], "", "sine = 1.4", crest_col),
            self._metric("Kurtosis", "%.1f" % s["kurt"], "", "random = 3", kurt_col),
        ]

        g = BE.GUIDE[st.defect]
        self.g_title.value = g[0]
        self.g_body.value = g[1]
        self.g_points.controls = [
            ft.Row([ft.Container(width=6, height=6, border_radius=3, bgcolor=col,
                                 margin=ft.Margin(0, 7, 0, 0)),
                    ft.Text(p, size=13, color=ui.TEXT_2, expand=True)],
                   spacing=10, vertical_alignment=ft.CrossAxisAlignment.START)
            for p in g[2]]
        if update:
            self.view.update()

    def _wave_note(self):
        st = self.st
        if st.stage == 1:
            return ("Stage 1: tiny high-frequency bursts on top of the running-speed sine - easy "
                    "to miss in an ordinary waveform.")
        if st.stage == 4:
            return ("Stage 4: the impacts have smeared into a noisy, ragged signal. The neat impact "
                    "train is gone - not because the bearing healed.")
        if st.defect == "bpfi":
            return "Impacts swell and fade once per revolution as the defect passes the load zone."
        if st.defect == "ball":
            return "Impacts at 2 x BSF, strongest when the cage carries the damaged ball through the load zone."
        if st.defect == "ftf":
            return "Irregular, low knocks: a cage problem rarely gives a clean impact train."
        return "A steady train of impacts of about the same height: the defect sits still in the load zone."

    def _spec_note(self):
        st = self.st
        if self.spec_unit == "acc":
            return ("Each impact rings the bearing / housing natural frequency, so the energy shows "
                    "as a hump around %.0f Hz rather than at the defect frequency itself. That hump "
                    "is what the envelope filter must sit on." % self.A["ring"])
        if st.stage <= 2:
            return ("Nothing at %s in velocity yet - only running speed. This is why a velocity-only "
                    "route misses early bearing damage. Look at the envelope." % self.A["line"])
        if st.stage == 3:
            return "%s and its harmonics now stand up in the velocity spectrum." % self.A["line"]
        return ("Running speed harmonics and a raised noise floor dominate; the discrete defect lines "
                "have shrunk. Late stage: plan the change.")

    def _env_note(self):
        note = BE.BAND_NOTE[self.st.band]
        if self.st.stage == 1:
            note += " Stage 1 stress waves are very high frequency: try the High band to catch them."
        return note


def main(page: ft.Page):
    CMApp(page)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
