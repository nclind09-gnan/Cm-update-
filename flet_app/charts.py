"""
charts.py - antialiased charts drawn on a Flutter canvas: the bearing lab's
waveform, spectrum and envelope views. Each chart redraws itself when the
canvas is resized, so it fits any phone width.
"""
import math

import flet as ft
import flet.canvas as cv

import ui


def nice_step(span, divisions):
    if span <= 0:
        return 1.0
    raw = span / float(divisions)
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def _fmt(v):
    if v == 0:
        return "0"
    if abs(v) >= 100:
        return "%.0f" % v
    if abs(v) >= 10:
        return "%.0f" % v if v == int(v) else "%.1f" % v
    if abs(v) >= 1:
        return ("%.1f" % v).rstrip("0").rstrip(".")
    return ("%.3f" % v).rstrip("0").rstrip(".")


def _paint(color, width=1.0, dash=None, fill=False):
    return ft.Paint(color=color, stroke_width=width, anti_alias=True,
                    style=ft.PaintingStyle.FILL if fill else ft.PaintingStyle.STROKE,
                    stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND,
                    stroke_dash_pattern=dash)


def _txt(x, y, s, color=ui.TEXT_3, size=10, align=ft.Alignment.CENTER, bold=False):
    return cv.Text(x, y, s, alignment=align,
                   style=ft.TextStyle(size=size, color=color,
                                      weight=ft.FontWeight.W_700 if bold else ft.FontWeight.W_400))


class Chart(ft.Container):
    """A rounded plot card holding a canvas. set_data(dict) redraws."""

    def __init__(self, height=260):
        self.canvas = cv.Canvas(shapes=[], expand=True, on_resize=self._resized, resize_interval=60)
        super().__init__(content=self.canvas, height=height, bgcolor=ui.CARD, border_radius=12,
                         border=ft.Border.all(1, ui.LINE), clip_behavior=ft.ClipBehavior.ANTI_ALIAS)
        self._w, self._h = 360.0, float(height)
        self.data = None

    def _resized(self, e):
        self._w, self._h = float(e.width), float(e.height)
        self._draw()
        self.canvas.update()

    def set_data(self, data):
        self.data = data
        self._draw()

    def _draw(self):
        d = self.data
        if d is None or self._w < 80:
            self.canvas.shapes = []
            return
        if d["kind"] == "wave":
            self.canvas.shapes = self._wave(d)
        else:
            self.canvas.shapes = self._spec(d)

    # ------------------------------------------------------------------
    def _frame(self):
        L, R, T, B = 44.0, 10.0, 28.0, 26.0
        return L, T, self._w - L - R, self._h - T - B

    def _wave(self, d):
        x0, yt, pw, ph = self._frame()
        x, fs, n = d["x"], d["fs"], d["n"]
        mx = max(abs(v) for v in x[:n]) or 1.0
        top = nice_step(mx * 1.1, 2) * 2
        top = max(top, mx * 1.05)
        ym = yt + ph / 2.0
        Y = lambda v: ym - (v / top) * ph / 2.0
        S = []
        for k in (-1, 1):
            S.append(cv.Line(x0, ym + k * ph / 4, x0 + pw, ym + k * ph / 4, paint=_paint(ui.RAISED)))
        S.append(cv.Line(x0, ym, x0 + pw, ym, paint=_paint(ui.LINE)))
        # min/max envelope per column so short impacts stay visible
        cols = max(2, int(pw))
        el = [cv.Path.MoveTo(x0, ym)]
        for c in range(cols):
            a = int(n * c / cols)
            b = max(a + 1, int(n * (c + 1) / cols))
            seg = x[a:b]
            xx = x0 + pw * c / cols
            el.append(cv.Path.LineTo(xx, Y(max(seg))))
            el.append(cv.Path.LineTo(xx, Y(min(seg))))
        S.append(cv.Path(el, paint=_paint(d["color"], 1.1)))
        T = n / float(fs)
        if d.get("period"):
            t = 0.0
            while t <= T:
                xx = x0 + pw * t / T
                S.append(cv.Line(xx, yt - 2, xx, yt - 9, paint=_paint(d["color"], 1.6)))
                t += d["period"]
            S.append(_txt(x0, 9, d["period_text"], d["color"], 11, ft.Alignment.CENTER_LEFT, True))
        if d.get("rev"):
            t = 0.0
            while t <= T:
                xx = x0 + pw * t / T
                S.append(cv.Line(xx, yt + ph + 1, xx, yt + ph + 7, paint=_paint(ui.TEXT_3, 1.4)))
                t += d["rev"]
        S.append(_txt(x0 - 6, yt + 6, "%s g" % _fmt(top), align=ft.Alignment.CENTER_RIGHT))
        S.append(_txt(x0 - 6, yt + ph - 6, "-%s" % _fmt(top), align=ft.Alignment.CENTER_RIGHT))
        T_ms = 1000.0 * T
        step = nice_step(T_ms, 4)
        t = 0.0
        while t <= T_ms + 1e-9:
            last = t + step > T_ms + 1e-9
            xx = x0 + pw * t / T_ms
            S.append(_txt(xx, yt + ph + 16, ("%s ms" % _fmt(t)) if last else _fmt(t),
                          align=(ft.Alignment.CENTER_RIGHT if xx > x0 + pw - 30 else ft.Alignment.CENTER)
                          if last else (ft.Alignment.CENTER_LEFT if t == 0 else ft.Alignment.CENTER)))
            t += step
        return S

    def _spec(self, d):
        x0, yt, pw, ph = self._frame()
        mag, df, fmax = d["mag"], d["df"], d["fmax"]
        nb = min(len(mag) - 1, int(fmax / df))
        if nb < 2:
            return []
        mx = max(mag[2:nb + 1]) or 1.0
        top = nice_step(mx * 1.15, 3) * 3
        top = max(top, mx * 1.05)
        X = lambda f: x0 + pw * f / fmax
        Y = lambda v: yt + ph - ph * min(1.0, v / top)
        S = []
        fstep = nice_step(fmax, 4)
        f = fstep
        while f < fmax - 1e-9:
            S.append(cv.Line(X(f), yt, X(f), yt + ph, paint=_paint(ui.RAISED)))
            f += fstep
        for k in (1, 2):
            yy = yt + ph * k / 3.0
            S.append(cv.Line(x0, yy, x0 + pw, yy, paint=_paint(ui.RAISED)))
        if d.get("band"):
            lo, hi = d["band"]
            S.append(cv.Rect(X(lo), yt, max(1.0, X(min(hi, fmax)) - X(lo)), ph,
                             paint=_paint(ui.soft(d.get("band_color", ui.TEXT_2), 0.14), fill=True)))
        # the trace: a filled area under the spectrum (tallest line per pixel)
        cols = {}
        for k in range(1, nb + 1):
            c = int(X(k * df))
            if mag[k] > cols.get(c, -1.0):
                cols[c] = mag[k]
        xs = sorted(cols)
        area = [cv.Path.MoveTo(xs[0], yt + ph)]
        line = [cv.Path.MoveTo(xs[0], Y(cols[xs[0]]))]
        for c in xs:
            area.append(cv.Path.LineTo(c, Y(cols[c])))
            line.append(cv.Path.LineTo(c, Y(cols[c])))
        area.append(cv.Path.LineTo(xs[-1], yt + ph))
        area.append(cv.Path.Close())
        S.append(cv.Path(area, paint=_paint(ui.soft(ui.TEXT_2, 0.10), fill=True)))
        S.append(cv.Path(line, paint=_paint(ui.TEXT_2, 1.0)))
        S.append(cv.Line(x0, yt + ph, x0 + pw, yt + ph, paint=_paint(ui.LINE, 1.2)))
        # markers
        used = []
        for hz, label, color, kind in d.get("marks", []):
            if hz <= 0 or hz > fmax:
                continue
            xx = X(hz)
            if kind == "side":
                S.append(cv.Line(xx, yt + 2, xx, yt + 12, paint=_paint(ui.soft(color, 0.7), 1.2)))
                continue
            S.append(cv.Line(xx, yt, xx, yt + ph, paint=_paint(ui.soft(color, 0.75), 1.0, dash=[3, 4])))
            S.append(cv.Path([cv.Path.MoveTo(xx - 4, yt - 7), cv.Path.LineTo(xx + 4, yt - 7),
                              cv.Path.LineTo(xx, yt), cv.Path.Close()], paint=_paint(color, fill=True)))
            if label and not any(abs(xx - u) < 30 for u in used):
                used.append(xx)
                S.append(_txt(xx, yt - 16, label, color, 10, bold=True))
        S.append(_txt(x0 - 6, yt + 6, _fmt(top), align=ft.Alignment.CENTER_RIGHT))
        S.append(_txt(x0 - 6, yt + 20, d["unit"], align=ft.Alignment.CENTER_RIGHT))
        S.append(_txt(x0 - 6, yt + ph - 4, "0", align=ft.Alignment.CENTER_RIGHT))
        ticks, f = [], 0.0
        while f <= fmax + 1e-9:
            ticks.append(f)
            f += fstep
        for i, f in enumerate(ticks):
            last = i == len(ticks) - 1
            S.append(_txt(X(f), yt + ph + 14, ("%s Hz" % _fmt(f)) if last else _fmt(f),
                          align=(ft.Alignment.CENTER_RIGHT if X(f) > x0 + pw - 30 else ft.Alignment.CENTER)
                          if last else (ft.Alignment.CENTER_LEFT if f == 0 else ft.Alignment.CENTER)))
        return S
