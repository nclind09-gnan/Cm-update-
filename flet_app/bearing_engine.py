"""
bearing_engine - the physics behind the CM Toolkit Bearing Defect Lab. Pure
Python, no Kivy and no numpy:  python bearing_engine.py  runs the self test
(used by the CI sanity check).

A rolling element bearing with a local defect, measured with an
accelerometer on the housing:

  * Defect frequencies from geometry (or from the app's bearing catalogue).
  * Every time a rolling element strikes the defect it gives the structure a
    short knock that rings the bearing / housing natural frequency.
  * Inner race defect: it turns with the shaft, so its knocks are strongest
    when it passes through the load zone - impacts amplitude modulated at 1X.
  * Rolling element (ball) defect: the spot strikes inner and outer race once
    each per ball spin turn (2 x BSF), and the ball is carried round the load
    zone by the cage - modulated at FTF.
  * Outer race defect: it sits still in the load zone - steady impacts, no
    modulation.
  * Cage defect: low, irregular knocks at FTF.
  * Real bearings slip, so impacts are not perfectly evenly spaced (about
    1 percent); measured peaks sit slightly off the calculated frequency.

Analysis is the analyser's: Hanning velocity and acceleration spectra, and
an envelope (demodulated) spectrum from a band-pass filter, the analytic
signal and an FFT of its magnitude. Whether the band is placed on the
resonance decides whether the defect shows - that is the lesson.
"""

import math

from fault_engine import fft, ifft, Rand

TAU = 2.0 * math.pi
G = 9806.65                      # mm/s^2 per g

FS = 12800.0                     # sample rate, Hz (analyser F-max 5 kHz)
N = 8192                         # samples per record (0.64 s, df 1.5625 Hz)

DEFECTS = [("bpfo", "Outer race"), ("bpfi", "Inner race"), ("ball", "Ball / roller"),
           ("ftf", "Cage")]
DEFECT_NAME = dict(DEFECTS)

STAGES = {
    1: ("Stage 1", "Subsurface fatigue. Weak stress-wave bursts up near the top "
                   "of the band; nothing in velocity."),
    2: ("Stage 2", "First small defect. Impacts ring the bearing / housing natural "
                   "frequency; the envelope spectrum shows the defect frequency."),
    3: ("Stage 3", "Defect frequency and harmonics now in the ordinary spectrum, "
                   "with sidebands; envelope full of harmonics."),
    4: ("Stage 4", "Spalled and widened. Impacts smeared into noise, haystack "
                   "of broadband energy, running speed harmonics rise."),
}

BANDS = [("below", "Below resonance"), ("on", "On the resonance"), ("above", "High band")]


# ----------------------------------------------------------------------
# geometry
# ----------------------------------------------------------------------
def geometry_orders(n, bd, pd, angle_deg=0.0):
    """Defect frequencies as orders of shaft speed (rotating inner race,
    stationary outer race)."""
    r = (bd / pd) * math.cos(math.radians(angle_deg))
    return {
        "ftf": 0.5 * (1.0 - r),
        "bpfo": n / 2.0 * (1.0 - r),
        "bpfi": n / 2.0 * (1.0 + r),
        "bsf": (pd / (2.0 * bd)) * (1.0 - r * r),
        "n": n,
    }


def catalog_orders(row):
    """Orders from a catalogue row [model, BPFI, BPFO, BSF column, FTF, balls].

    The catalogue's BSF column is close to 2 x the textbook ball spin
    frequency (the ball-defect rate), so BSF here is recomputed from the
    catalogue's own FTF, assuming zero contact angle (r = 1 - 2 FTF)."""
    bpfi, bpfo, bsf_col, ftf, n = row[1], row[2], row[3], row[4], row[5]
    r = 1.0 - 2.0 * ftf
    bsf = (1.0 / (2.0 * r)) * (1.0 - r * r) if 0.0 < r < 1.0 else (bsf_col or 0.0) / 2.0
    return {"ftf": ftf, "bpfo": bpfo, "bpfi": bpfi, "bsf": bsf, "n": n,
            "bsf_catalogue": bsf_col}


def find_bearing(model, limit=24):
    """[(brand, row)] whose model starts with `model` (case and spaces
    ignored), exact matches first."""
    import bearing_data
    key = model.replace(" ", "").upper()
    if not key:
        return []
    exact, starts = [], []
    for brand, rows in bearing_data.DATA["data"].items():
        for row in rows:
            if None in row[1:6]:
                continue
            m = str(row[0]).replace(" ", "").upper()
            if m == key:
                exact.append((brand, row))
            elif m.startswith(key):
                starts.append((brand, row))
    # SKF first (the Bearing Freq tool's usual reference), then A-Z
    brand_key = lambda b: (b != "SKF", b)
    out = (sorted(exact, key=lambda x: brand_key(x[0]))
           + sorted(starts, key=lambda x: (len(str(x[1][0])), brand_key(x[0]))))
    return out[:limit]


def defect_rate(orders, defect):
    """(impact rate order, modulation order, name of the line to look for)."""
    if defect == "bpfo":
        return orders["bpfo"], 0.0, "BPFO"
    if defect == "bpfi":
        return orders["bpfi"], 1.0, "BPFI"
    if defect == "ball":
        return 2.0 * orders["bsf"], orders["ftf"], "2xBSF"
    return orders["ftf"], 0.0, "FTF"


# ----------------------------------------------------------------------
# synthesis
# ----------------------------------------------------------------------
class Setup(object):
    def __init__(self):
        self.orders = geometry_orders(9, 7.94, 39.04, 0.0)   # 6205
        self.rpm = 1480.0
        self.defect = "bpfo"
        self.stage = 2
        self.fr = 3000.0           # bearing / housing natural frequency, Hz
        self.band = "on"
        self.seed = 7


STAGE_PARAMS = {
    #     impact g, ring Hz (None = fr), zeta, slip, noise g, vel lines mm/s, 1X mm/s, haystack g
    1: (0.10, 5600.0, 0.025, 0.010, 0.006, 0.0, 1.0, 0.0),
    2: (0.55, None, 0.035, 0.010, 0.010, 0.0, 1.1, 0.0),
    3: (1.80, None, 0.045, 0.010, 0.020, 0.9, 1.4, 0.015),
    4: (0.90, None, 0.12, 0.030, 0.150, 0.45, 3.2, 0.30),
}


def band_edges(st):
    if st.band == "below":
        return 300.0, max(600.0, 0.45 * st.fr)
    if st.band == "above":
        return min(0.48 * FS, max(st.fr * 1.55, 4600.0)), 0.49 * FS
    return 0.62 * st.fr, min(0.49 * FS, 1.38 * st.fr)


def synth(st):
    """Acceleration record in g, plus a description of what went into it."""
    f1 = st.rpm / 60.0
    rate_o, mod_o, line = defect_rate(st.orders, st.defect)
    fd = rate_o * f1
    fm = mod_o * f1
    imp, ring, zeta, slip, noise, vel_lines, one_x, hay = STAGE_PARAMS[st.stage]
    ring = ring or st.fr
    dt = 1.0 / FS
    x = [0.0] * N
    rr = Rand(st.seed)
    T = N * dt

    # impacts: one knock per strike, each ringing the natural frequency
    wr = TAU * ring
    decay = TAU * ring * zeta
    tail = min(N, int(6.0 / decay * FS) + 2)
    pulse = [math.exp(-decay * i * dt) * math.sin(wr * i * dt) for i in range(tail)]
    cage = st.defect == "ftf"
    if fd > 0.0:
        t = rr.next() / fd
        while t < T:
            a = imp
            if st.defect == "bpfi":
                # load zone at the bottom: strongest when the defect passes it
                a *= 0.12 + 0.88 * max(0.0, math.cos(TAU * f1 * t)) ** 1.5
            elif st.defect == "ball":
                a *= 0.15 + 0.85 * max(0.0, math.cos(TAU * fm * t)) ** 1.5
            elif cage:
                a *= 0.35 * (0.5 + rr.next())
            if st.stage == 4:
                a *= 0.4 + 1.2 * rr.next()          # spall edges: irregular
            i0 = int(t * FS)
            for i in range(tail):
                j = i0 + i
                if j >= N:
                    break
                x[j] += a * pulse[i]
            t += (1.0 / fd) * (1.0 + slip * rr.gauss())

    # low-frequency lines, defined in velocity and added as acceleration
    comps = [(f1, one_x), (2 * f1, 0.3 * one_x)]
    if st.stage == 4:
        comps += [(k * f1, one_x * 0.5 / k) for k in range(3, 9)]
    if vel_lines > 0 and fd > 0:
        for h in range(1, 6):
            comps.append((h * fd, vel_lines / h))
            if fm > 0:
                for k in (1, 2):
                    comps.append((h * fd + k * fm, 0.35 * vel_lines / (h * k)))
                    comps.append((h * fd - k * fm, 0.35 * vel_lines / (h * k)))
    if cage:
        comps.append((fd, 0.25 + 0.25 * st.stage))
    for f, v in comps:
        if f <= 0.5 or f >= 0.45 * FS:
            continue
        a = v * TAU * f / G
        ph = rr.next() * TAU
        w = TAU * f * dt
        for i in range(N):
            x[i] += a * math.sin(w * i + ph)

    # broadband: sensor/background noise, plus the stage 4 haystack round fr
    for i in range(N):
        x[i] += noise * rr.gauss()
    if hay > 0:
        x = _add_band_noise(x, hay, 0.5 * st.fr, 1.6 * st.fr, rr)
    return {"x": x, "f1": f1, "fd": fd, "fm": fm, "line": line, "ring": ring}


def _add_band_noise(x, rms, lo, hi, rr):
    re = [rr.gauss() for _ in range(N)]
    im = [0.0] * N
    fft(re, im)
    df = FS / N
    for k in range(N):
        f = (k if k <= N // 2 else N - k) * df
        if not (lo <= f <= hi):
            re[k] = im[k] = 0.0
    ifft(re, im)
    s = math.sqrt(sum(v * v for v in re) / N) or 1.0
    g = rms / s
    return [x[i] + re[i] * g for i in range(N)]


# ----------------------------------------------------------------------
# analysis
# ----------------------------------------------------------------------
def _hann(x):
    n = len(x)
    return [x[i] * 0.5 * (1.0 - math.cos(TAU * i / n)) for i in range(n)]


def acc_spectrum(x):
    """Hanning amplitude spectrum, g peak, 0 .. FS/2.56."""
    re = _hann(x)
    im = [0.0] * N
    fft(re, im)
    nb = int(N / 2.56)
    return [4.0 * math.hypot(re[k], im[k]) / N for k in range(nb)]


def vel_from_acc(mag_g):
    df = FS / N
    out = []
    for k, a in enumerate(mag_g):
        f = k * df
        out.append(0.0 if f < 2.0 else a * G / (TAU * f))
    return out


def envelope_spectrum(x, lo, hi):
    """Band-pass (raised-cosine edges), analytic signal, envelope magnitude,
    then a Hanning spectrum of it (g peak)."""
    re = list(x)
    im = [0.0] * N
    fft(re, im)
    df = FS / N
    edge = max(2 * df, 0.08 * (hi - lo))
    for k in range(N):
        if k == 0 or k > N // 2:
            re[k] = im[k] = 0.0          # analytic signal: no negative half
            continue
        f = k * df
        if f < lo - edge or f > hi + edge:
            g = 0.0
        elif f < lo:
            g = 0.5 * (1 + math.cos(math.pi * (lo - f) / edge))
        elif f > hi:
            g = 0.5 * (1 + math.cos(math.pi * (f - hi) / edge))
        else:
            g = 1.0
        g *= 2.0
        re[k] *= g
        im[k] *= g
    ifft(re, im)
    env = [math.hypot(re[i], im[i]) for i in range(N)]
    m = sum(env) / N
    env = [v - m for v in env]
    return acc_spectrum(env), env


def stats(x, vel_mag):
    n = len(x)
    mean = sum(x) / n
    d = [v - mean for v in x]
    s2 = sum(v * v for v in d) / n
    rms = math.sqrt(s2)
    pk = max(abs(v) for v in d)
    kurt = (sum(v ** 4 for v in d) / n) / (s2 * s2) if s2 > 0 else 0.0
    df = FS / N
    # overall velocity RMS 10-1000 Hz; 1.5 = Hanning noise bandwidth
    vs = sum(v * v for k, v in enumerate(vel_mag) if 10.0 <= k * df <= 1000.0)
    vrms = math.sqrt(vs / 2.0 / 1.5)
    return {"acc_pk": pk, "acc_rms": rms, "crest": pk / rms if rms else 0.0,
            "kurt": kurt, "vel_rms": vrms}


def peak_near(mag, f, tol_hz=None):
    df = FS / N
    tol = tol_hz if tol_hz is not None else max(3 * df, 0.025 * f)
    lo, hi = max(1, int((f - tol) / df)), min(len(mag) - 1, int(math.ceil((f + tol) / df)))
    best, bf = 0.0, f
    for k in range(lo, hi + 1):
        if mag[k] > best:
            best, bf = mag[k], k * df
    return best, bf


def analyse(st):
    """Everything the screen shows, for one setup."""
    s = synth(st)
    acc = acc_spectrum(s["x"])
    vel = vel_from_acc(acc)
    lo, hi = band_edges(st)
    env, env_t = envelope_spectrum(s["x"], lo, hi)
    out = dict(s)
    out.update({"acc": acc, "vel": vel, "env": env, "band": (lo, hi), "df": FS / N,
                "stats": stats(s["x"], vel)})
    a, f = peak_near(env, s["fd"]) if s["fd"] > 0 else (0.0, 0.0)
    out["env_at_defect"] = (a, f)
    floor = sorted(env[5:])[len(env[5:]) // 2] if len(env) > 10 else 0.0
    out["env_floor"] = floor
    return out


def frequency_table(orders, rpm):
    f1 = rpm / 60.0
    rows = [("FTF", "cage", orders["ftf"]), ("BSF", "ball spin", orders["bsf"]),
            ("2xBSF", "ball defect rate", 2 * orders["bsf"]),
            ("BPFO", "outer race", orders["bpfo"]), ("BPFI", "inner race", orders["bpfi"])]
    return [(n, d, o, o * f1, o * rpm) for n, d, o in rows]


GUIDE = {
    "bpfo": ("Outer race defect",
             "The outer race does not turn, so the defect sits in one place - usually in the load "
             "zone at the bottom. Every ball that rolls over it strikes with about the same force.",
             ["Envelope: BPFO and its harmonics, evenly spaced, with NO sidebands.",
              "Waveform: a steady train of impacts of similar height.",
              "Stage 3: BPFO harmonics appear in the ordinary velocity spectrum."]),
    "bpfi": ("Inner race defect",
             "The inner race turns with the shaft, so the defect is carried in and out of the "
             "load zone once per revolution. Impacts are strong at the bottom, weak at the top.",
             ["Envelope: BPFI and harmonics with sidebands at 1X either side.",
              "Waveform: bursts of impacts that swell and fade once per revolution.",
              "Often a little harder to see than outer race: the impact travels through more interfaces."]),
    "ball": ("Rolling element defect",
             "A spot on a ball strikes the inner and the outer race once each per spin turn, so the "
             "impact rate is 2 x BSF, and the cage carries the ball round the load zone.",
             ["Envelope: 2 x BSF (and harmonics) with sidebands at FTF.",
              "Not every ball turn hits squarely - amplitude varies at the cage rate.",
              "Some catalogues list 2xBSF in the BSF column; check which one your software shows."]),
    "ftf": ("Cage defect",
            "A worn or broken cage lets the rolling elements bunch and knock irregularly. The "
            "fundamental train frequency is below running speed (about 0.4X).",
            ["Spectrum: a sub-synchronous line at FTF; FTF sidebands on other bearing tones.",
             "Usually a late-stage sign that follows race or ball damage.",
             "The waveform is irregular rather than a neat impact train."]),
}

BAND_NOTE = {
    "below": "The band sits below the ringing, where the impacts put little energy. The envelope "
             "shows mostly running speed and noise - the defect hides. A wrongly placed filter is "
             "one of the commonest reasons a bearing defect is missed.",
    "on": "The band is centred on the bearing / housing natural frequency, where every impact rings. "
          "Demodulating it recovers the rate of the impacts: the defect frequency and its harmonics.",
    "above": "A high band above the resonance. It works only where the impacts still put energy up "
             "there - early (stage 1) stress waves do; stage 2-3 ringing mostly does not.",
}


# ----------------------------------------------------------------------
# self test - run in CI
# ----------------------------------------------------------------------
def self_test(verbose=True):
    import time
    t0 = time.time()
    fails = []
    o = geometry_orders(9, 7.94, 39.04, 0.0)
    for k, want in (("bpfo", 3.585), ("bpfi", 5.415), ("ftf", 0.398), ("bsf", 2.357)):
        if abs(o[k] - want) > 0.005:
            fails.append("6205 %s %.3f, expected %.3f" % (k, o[k], want))
    c = catalog_orders(["6205", 5.427, 3.573, 4.65, 0.397, 9])
    if abs(c["bpfi"] - 5.427) > 1e-9 or abs(c["bpfo"] - 3.573) > 1e-9:
        fails.append("catalogue BPFI/BPFO mapping")
    if abs(c["bsf"] - 2.35) > 0.03:
        fails.append("catalogue BSF recomputed %.3f, expected about 2.35" % c["bsf"])
    try:
        if not any(r[0] == "6205" for _, r in find_bearing("6205")):
            fails.append("find_bearing 6205")
    except ImportError:
        pass

    def env_ratio(st, freq):
        A = analyse(st)
        a, f = peak_near(A["env"], freq)
        return a / (A["env_floor"] or 1e-9), f, A

    # each defect at stage 2-3 shows its own rate in the envelope (on band)
    for d in ("bpfo", "bpfi", "ball"):
        st = Setup()
        st.defect, st.stage = d, 3
        rate, mod, _ = defect_rate(st.orders, d)
        fd = rate * st.rpm / 60.0
        ratio, f, A = env_ratio(st, fd)
        if ratio < 8:
            fails.append("%s stage 3 envelope peak only %.1fx floor" % (d, ratio))
        if abs(f - fd) > 0.03 * fd:
            fails.append("%s envelope peak at %.1f Hz, expected %.1f" % (d, f, fd))
        if mod > 0:
            fm = mod * st.rpm / 60.0
            sb, _ = peak_near(A["env"], fd + fm, 2.5)
            if sb < 3 * A["env_floor"]:
                fails.append("%s: no sideband at +%.1f Hz in the envelope" % (d, fm))
        else:
            fm1 = st.rpm / 60.0
            sb, _ = peak_near(A["env"], fd + fm1, 2.0)
            main, _ = peak_near(A["env"], fd)
            if sb > 0.35 * main:
                fails.append("outer race should show no 1X sidebands (%.3f vs %.3f)" % (sb, main))
    # stage 2: in the envelope but not in velocity
    st = Setup()
    st.stage = 2
    A = analyse(st)
    fd = A["fd"]
    ratio = A["env_at_defect"][0] / (A["env_floor"] or 1e-9)
    v_at, _ = peak_near(A["vel"], fd)
    if ratio < 6:
        fails.append("stage 2 envelope ratio %.1f" % ratio)
    if v_at > 0.15:
        fails.append("stage 2 should not show in velocity (%.3f mm/s)" % v_at)
    # wrong band hides it
    st.band = "below"
    A2 = analyse(st)
    if A2["env_at_defect"][0] > 0.35 * A["env_at_defect"][0]:
        fails.append("band below resonance should hide the defect (%.4f vs %.4f)"
                     % (A2["env_at_defect"][0], A["env_at_defect"][0]))
    # stage 3 shows defect lines in velocity
    st = Setup()
    st.stage = 3
    A3 = analyse(st)
    if peak_near(A3["vel"], A3["fd"])[0] < 0.5:
        fails.append("stage 3 BPFO missing from velocity spectrum")
    # impacts: high kurtosis at stage 2-3, crest falls and RMS rises at stage 4
    k3, c3 = A3["stats"]["kurt"], A3["stats"]["crest"]
    st.stage = 4
    A4 = analyse(st)
    if k3 < 4.0:
        fails.append("stage 3 kurtosis %.1f, expected impacting (>4)" % k3)
    if not (A4["stats"]["crest"] < c3 and A4["stats"]["acc_rms"] > A3["stats"]["acc_rms"]):
        fails.append("stage 4 should have lower crest factor and higher RMS than stage 3")
    if not (A4["stats"]["vel_rms"] > A3["stats"]["vel_rms"] > A["stats"]["vel_rms"]):
        fails.append("overall velocity should rise from stage 2 to 4")
    dt = time.time() - t0
    if verbose:
        if fails:
            print("bearing_engine self test FAILED:")
            for f in fails:
                print("  - " + f)
        else:
            print("bearing_engine self test OK (%.1f s)" % dt)
    return fails


if __name__ == "__main__":
    import sys
    sys.exit(1 if self_test() else 0)
