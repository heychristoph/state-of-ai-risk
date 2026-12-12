"""Charts for the bias analysis, drawn from the contents of bias.json (so charts and numbers cannot disagree).

Called by run_bias.py. Writes SVG by hand (stdlib only) and, when a rasterizer is installed (headless Chrome /
Chromium, or rsvg-convert), a PNG beside each SVG. Orientation, as asked for the site: x = observed (resolved)
frequency, y = predicted probability; points right of the diagonal mean the forecast was too low, points left of
it mean the forecast was too high. Horizontal bars are Wilson 95% intervals on the observed frequency.
"""
import math, os, shutil, subprocess, textwrap
from html import escape

INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e7e7e7", "#ffffff"
COLORS = {"manifold": "#257de0", "metaculus": "#f47230", "polymarket": "#00b894",
          "airo": "#6a4ce2", "futuresearch": "#008a17", "prophet-arena-ask": "#c2185b"}
NEUTRAL = "#8a8a8a"
# look-back horizons are ordered, so they take one hue light to dark; the two fixed-in-advance readings get their own
HORIZON_STYLE = {"1d": ("#84b9f3", "circle"), "1m": ("#519ced", "circle"), "6m": ("#257de0", "circle"),
                 "1y": ("#1b64be", "circle"), "2y": ("#0e3d7e", "circle"),
                 "earliest": ("#f47230", "diamond"), "c7d": ("#00b894", "square"),
                 "btf": ("#008a17", "square"), "first": ("#c2185b", "diamond")}
HORIZON_NAME = {"1d": "1 day before resolution", "1m": "1 month before", "6m": "6 months before",
                "1y": "1 year before", "2y": "2 years before", "earliest": "7 days after open (open 30+ days)",
                "c7d": "7 days after creation (all markets)",
                "btf": "benchmark forecast date", "first": "first forecast per event"}
FONT = "Inter, 'DejaVu Sans', Arial, sans-serif"
LOG_TICKS = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]
PW, PH = 380, 380           # plot area of one panel
ML, MR, MT, MB, GAP = 64, 70, 104, 86, 86


def pct(v):
    v *= 100
    if v >= 10 or abs(v - round(v)) < 1e-9:
        return "%d%%" % round(v)
    return ("%.1f%%" if v >= 1 else "%.2g%%") % v


class Scale:
    def __init__(self, kind, lo, hi, a, b):
        self.kind, self.lo, self.hi, self.a, self.b = kind, lo, hi, a, b

    def __call__(self, v):
        v = min(max(v, self.lo), self.hi)
        f = ((math.log10(v) - math.log10(self.lo)) / (math.log10(self.hi) - math.log10(self.lo))
             if self.kind == "log" else (v - self.lo) / (self.hi - self.lo))
        return self.a + f * (self.b - self.a)


def marker(shape, x, y, color, hollow=False, r=4.5):
    st = ('fill="%s" stroke="%s" stroke-width="2"' % (SURFACE, color) if hollow
          else 'fill="%s" stroke="%s" stroke-width="1.5"' % (color, SURFACE))
    if shape == "square":
        return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (x - r + .5, y - r + .5, 2 * r - 1, 2 * r - 1, st)
    if shape == "diamond":
        return '<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" %s/>' % (x, y - r - 1, x + r + 1, y, x, y + r + 1, x - r - 1, y, st)
    if shape == "triangle":
        return '<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" %s/>' % (x, y - r - 1, x + r + 1, y + r, x - r - 1, y + r, st)
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" %s/>' % (x, y, r, st)


def text(x, y, s, size=11, color=INK2, anchor="start", weight="400", extra=""):
    return ('<text x="%.1f" y="%.1f" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s"%s>%s</text>'
            % (x, y, size, color, anchor, weight, extra, escape(s)))


def draw(path, title, subtitle, panels, kind, xlim, ylim, legend, footnotes, ticks=None, side_legend=None):
    """panels: [{title, series: [{name, color, shape, hollow, line, labels, points: [...], curve: [(x, y)]}]}]
    point: {x, xlo, xhi, y, n, yes}. x None or 0 on a log axis is drawn at the left edge as an open marker."""
    n = len(panels)
    W = max(780, ML + n * PW + (n - 1) * GAP + MR + (300 if side_legend else 0))
    footnotes = [ln for fn in footnotes for ln in textwrap.wrap(fn, int((W - 40) / 5.5))]
    H = MT + PH + MB + 15 * len(footnotes)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="%s">'
         % (W, H, W, H, FONT),
         '<rect width="%d" height="%d" fill="%s"/>' % (W, H, SURFACE),
         text(ML - 44, 28, title, 16, INK, weight="600"), text(ML - 44, 48, subtitle, 12, INK2)]
    lx = ML - 44
    for name, color, shape, hollow in legend:
        o.append(marker(shape, lx + 6, 68, color, hollow))
        o.append(text(lx + 17, 72, name, 11.5, INK))
        lx += 17 + 6.4 * len(name) + 22
    for i, pan in enumerate(panels):
        x0 = ML + i * (PW + GAP)
        sx = Scale(kind, xlim[0], xlim[1], x0, x0 + PW)
        sy = Scale(kind, ylim[0], ylim[1], MT + PH, MT)
        tks = ticks or (LOG_TICKS if kind == "log" else [])
        o.append('<g>')
        for t in tks:
            if xlim[0] <= t <= xlim[1]:
                o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s"/>' % (sx(t), sx(t), MT, MT + PH, GRID))
                o.append(text(sx(t), MT + PH + 16, pct(t), 10, INK2, "middle"))
            if ylim[0] <= t <= ylim[1]:
                o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/>' % (x0, x0 + PW, sy(t), sy(t), GRID))
                o.append(text(x0 - 7, sy(t) + 3.5, pct(t), 10, INK2, "end"))
        d0, d1 = max(xlim[0], ylim[0]), min(xlim[1], ylim[1])
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="2 3"/>'
                 % (sx(d0), sy(d0), sx(d1), sy(d1), INK2))
        o.append(text(x0 + 8, MT + 16, "forecast too high", 10, INK2))
        o.append(text(x0 + PW - 8, MT + PH - 10, "forecast too low", 10, INK2, "end"))
        o.append(text(x0, MT - 10, pan["title"], 12.5, INK, weight="600"))
        o.append(text(x0 + PW / 2, MT + PH + 36, "Observed: share that resolved YES", 11, INK2, "middle"))
        o.append(text(0, 0, "Predicted probability (mean forecast in bin)", 11, INK2, "middle",
                      extra=' transform="translate(%.1f %.1f) rotate(-90)"' % (x0 - 44, MT + PH / 2)))
        o.append('</g>')
        for s in pan["series"]:
            pts = [p for p in s["points"] if p["y"] is not None]
            if s.get("curve"):
                d = " ".join("%s%.1f %.1f" % ("M" if j == 0 else "L", sx(cx), sy(cy)) for j, (cx, cy) in enumerate(s["curve"]))
                o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="6 4"/>' % (d, s["color"]))
                cx, cy = s["curve"][-1]
                o.append(text(sx(cx) - 8, sy(cy) - 7, s.get("curve_label", "fitted curve"), 10, INK2, "end"))
            if s.get("line") and len(pts) > 1:
                d = " ".join("%s%.1f %.1f" % ("M" if j == 0 else "L", sx(p["x"] or xlim[0]), sy(p["y"])) for j, p in enumerate(pts))
                o.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.5" stroke-opacity="0.55"/>' % (d, s["color"]))
            for p in pts:
                zero = not p["x"] or p["x"] < xlim[0]
                X, Y = sx(p["x"] if not zero else xlim[0]), sy(p["y"])
                o.append('<g>')
                tip = "%s, forecast %s (mean %s)" % (s["name"], p.get("bin", ""), pct(p["y"]))
                if p.get("n") is not None:
                    tip += ": %d of %d resolved YES" % (p["yes"], p["n"])
                if p.get("xlo") is not None:
                    tip += ", observed %s (95%% interval %s to %s)" % (pct(p["x"] or 0), pct(p["xlo"]), pct(p["xhi"]))
                    a, b = sx(max(p["xlo"], xlim[0])), sx(min(p["xhi"], xlim[1]))
                    o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-opacity="%s"/>'
                             % (a, b, Y, Y, s["color"], s.get("bar_opacity", "0.9")))
                    for e in (a, b):
                        o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-opacity="%s"/>'
                                 % (e, e, Y - 3, Y + 3, s["color"], s.get("bar_opacity", "0.9")))
                    end = max(b, X + 5)
                else:
                    end = X + 5
                o.append('<title>%s</title>' % escape(tip))
                o.append(marker(s["shape"], X, Y, s["color"], hollow=s.get("hollow") or zero))
                if s.get("labels") and p.get("label"):
                    side = p.get("label_side", "right")
                    if side == "right":
                        o.append(text(end + 5, Y + 3.5, p["label"], 9.5, INK2))
                    else:
                        o.append(text(sx(max(p["xlo"], xlim[0])) - 5 if p.get("xlo") is not None else X - 9, Y + 3.5,
                                      p["label"], 9.5, INK2, "end"))
                o.append('</g>')
    for j, (name, color, shape, hollow) in enumerate(side_legend or []):
        yy = MT + 12 + 20 * j
        o.append(marker(shape, ML + PW + 28, yy - 4, color, hollow))
        o.append(text(ML + PW + 39, yy, name, 11, INK))
    for j, fn in enumerate(footnotes):
        o.append(text(ML - 44, MT + PH + 62 + 15 * j, fn, 10.5, INK2))
    o.append('</svg>')
    with open(path, "w") as f:
        f.write("\n".join(o) + "\n")
    return W, H


def rasterize(svg, W, H):
    png = svg[:-4] + ".png"
    for exe in (os.environ.get("CHROME"), "/opt/pw-browsers/chromium", shutil.which("chromium"),
                shutil.which("chromium-browser"), shutil.which("google-chrome")):
        if exe and os.path.exists(exe):
            try:
                subprocess.run([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                                "--force-device-scale-factor=2", "--window-size=%d,%d" % (W, H),
                                "--screenshot=" + png, "file://" + os.path.abspath(svg)],
                               check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if os.path.exists(png):
                    return png
            except Exception:
                pass
    exe = shutil.which("rsvg-convert")
    if exe:
        try:
            subprocess.run([exe, "-z", "2", "-o", png, svg], check=True, timeout=90)
            return png
        except Exception:
            pass
    return None


def bin_name(b):
    return "%s-%s" % (pct(b["lo"]).rstrip("%"), pct(min(b["hi"], 1.0)))


def points(bins, min_n=1, max_hi=None, label_max_lo=None):
    out = []
    for b in bins:
        if b.get("mean_pred") is None or b.get("obs") is None:
            continue
        if b.get("n") is not None and b["n"] < min_n:
            continue
        if max_hi is not None and b["hi"] > max_hi + 1e-9:
            continue
        lab = None
        if b.get("n") is not None and (label_max_lo is None or b["lo"] < label_max_lo):
            lab = ("0/%d" % b["n"]) if b["yes"] == 0 else "n=%s" % format(b["n"], ",")
        out.append({"x": b["obs"], "xlo": b.get("ci_lo"), "xhi": b.get("ci_hi"), "y": b["mean_pred"], "n": b.get("n"),
                    "yes": b.get("yes"), "bin": bin_name(b), "label": lab})
    return out


def fit_curve(fit, top=0.20):
    """(observed, predicted) pairs of the fitted recalibration curve, for raw forecasts 0.2% .. top."""
    if not fit or fit.get("a") is None:
        return None
    out = []
    lo, hi = math.log(0.002 / 0.998), math.log(top / (1 - top))
    for i in range(41):
        x = lo + (hi - lo) * i / 40
        out.append((1 / (1 + math.exp(-(fit["a"] + fit["b"] * x))), 1 / (1 + math.exp(-x))))
    return out


def render_all(bias, outdir):
    S = bias["sources"]
    plats = [k for k, v in S.items() if v["kind"] == "platform"]
    done = []
    LOG = ("log", (0.001, 1.0), (0.001, 1.0))
    zero_note = "Open marker at the left edge: no question in the bin resolved YES (0 cannot be drawn on a log axis)."
    ci_note = ("Dotted diagonal: forecast = outcome. Horizontal bars: Wilson 95% interval on the observed share. "
               "One forecast per question.")

    def emit(name, *a, **k):
        p = os.path.join(outdir, name + ".svg")
        W, H = draw(p, *a, **k)
        done.append(p)
        png = rasterize(p, W, H)
        if png:
            done.append(png)

    # 1. every platform at its primary horizon, one panel each
    if plats:
        panels = []
        for k in plats:
            lp = S[k]["low_prob"]
            fit = lp["recalibration"]["lt20"]
            panels.append({"title": "%s: %s" % (S[k]["label"], HORIZON_NAME[lp["primary_horizon"]]),
                           "series": [{"name": S[k]["label"], "color": COLORS[k], "shape": "circle", "labels": True,
                                       "points": points(lp["bins"], label_max_lo=0.40), "curve": fit_curve(fit),
                                       "curve_label": "fit on forecasts below 20%"}]})
        emit("calibration-primary", "Calibration at each platform's primary horizon",
             "Resolved binary questions, binned by forecast. Left of the diagonal = the forecast was too high.",
             panels, *LOG, legend=[],
             footnotes=[ci_note + " Labels: questions in the bin (bins above 40% unlabelled; counts in bias.json).",
                        zero_note,
                        "Dashed curve: logistic recalibration fitted on forecasts below 20%. Questions resolved within "
                        "days to about a year; 10-year forecasts are outside this data."])
        # 2. zoom on forecasts below 10%, linear axes, one panel per platform
        tk = [i / 100 for i in range(0, 13, 2)]
        emit("calibration-lowprob-zoom", "Forecasts below 10% at each platform's primary horizon",
             "Bins: under 1%, 1-2%, 2-5%, 5-10%. Left of the diagonal = the forecast was too high.",
             [{"title": "%s: %s" % (S[k]["label"], HORIZON_NAME[S[k]["low_prob"]["primary_horizon"]]),
               "series": [{"name": S[k]["label"], "color": COLORS[k], "shape": "circle", "labels": True,
                           "points": points(S[k]["low_prob"]["bins"], max_hi=0.10)}]} for k in plats],
             "lin", (0, 0.12), (0, 0.10), legend=[],
             footnotes=[ci_note + " Labels: questions in the bin (0/n = none resolved YES).",
                        "Intervals that run past 12% are cut at the right edge; full values are in bias.json."],
             ticks=tk)
    for k in plats:
        s = S[k]
        ad = s["ai_domain"]
        h = ad["horizon"]
        # 3. AI vs non-AI
        emit("ai-vs-non-ai-" + k, "%s: AI questions vs all other questions" % s["label"],
             "%s. AI = %s." % (HORIZON_NAME[h].capitalize(), s["ai_classification_method"]),
             [{"title": "", "series": [
                 {"name": "Non-AI questions (%s)" % format(ad["non_ai"]["n_questions"], ","), "color": NEUTRAL,
                  "shape": "square", "labels": False, "points": points(ad["non_ai"]["bins"], min_n=5)},
                 {"name": "AI questions (%s)" % format(ad["ai"]["n_questions"], ","), "color": COLORS[k],
                  "shape": "circle", "labels": True, "points": points(ad["ai"]["bins"], min_n=5, label_max_lo=0.40)}]}],
             *LOG, legend=[("AI questions (%s)" % format(ad["ai"]["n_questions"], ","), COLORS[k], "circle", False),
                           ("Non-AI questions (%s)" % format(ad["non_ai"]["n_questions"], ","), NEUTRAL, "square", False)],
             footnotes=[ci_note, "Labels: AI questions in the bin (bins above 40% unlabelled). Bins with fewer than 5 "
                                 "questions are not drawn.",
                        zero_note])
        # 4. horizons
        series, legend = [], []
        prim = s["low_prob"]["primary_horizon"]
        for hz, v in s["low_prob"]["by_horizon"].items():
            pts = points(v["bins"], min_n=20)
            if not pts:
                continue
            if hz != prim:
                for p_ in pts:
                    p_["xlo"] = p_["xhi"] = None
            col, shp = HORIZON_STYLE[hz]
            nm = HORIZON_NAME[hz] + (" (primary)" if hz == prim else "")
            series.append({"name": nm, "color": col, "shape": shp, "line": True, "labels": False, "points": pts})
            legend.append((nm, col, shp, False))
        emit("horizons-" + k, "%s: calibration by forecast horizon" % s["label"],
             "Look-back horizons depend on when the question resolved; the fixed readings do not.",
             [{"title": "", "series": series}], *LOG, legend=[], side_legend=legend,
             footnotes=["Dotted diagonal: forecast = outcome. Horizontal bars: Wilson 95% interval on the observed share, drawn for the primary horizon "
                        "only; every interval and count is in bias.json. Bins with fewer than 20 questions are not "
                        "drawn. One forecast per question per horizon.", zero_note])
    # 5. literature sources with published bins
    series = []
    for k, v in S.items():
        bins = (v.get("low_prob") or {}).get("bins") or []
        if v["kind"] != "literature" or not bins:
            continue
        has_ci = any(b.get("ci_lo") is not None for b in bins)
        series.append({"name": v["label"] + ("" if has_ci else " (no interval or count published)"),
                       "color": COLORS.get(k, NEUTRAL), "shape": "circle" if has_ci else "diamond", "hollow": not has_ci,
                       "labels": True, "points": points(bins)})
    if series:
        tk = [i / 100 for i in range(0, 21, 4)]
        emit("calibration-literature", "Published low-probability calibration of AI forecasters",
             "From the sources' own reports, not computed here. AIRO outcomes are simulated worlds.",
             [{"title": "", "series": series}], "lin", (0, 0.20), (0, 0.20),
             legend=[(s["name"], s["color"], s["shape"], s.get("hollow", False)) for s in series],
             footnotes=["Dotted diagonal: forecast = outcome. Horizontal bars: the published 95% interval on the observed share, where the source gives one.",
                        "Labels: forecasts in the bin, where published. AIRO's top bin is forecasts of 10-30%."], ticks=tk)
    return done
