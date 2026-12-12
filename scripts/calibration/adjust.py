"""The bias correction per source: one linear-in-log-odds (LLO) recalibration, shrunk toward no correction.

Standard method (Platt 1999 "Probabilistic outputs for support vector machines"; Turner, Steyvers, Merkle, Budescu
and Wallsten 2014 "Forecast aggregation via recalibration", Machine Learning 95:261-289; Satopaa et al. 2014
"Combining multiple probability predictions using a simple logit model", Int. J. Forecasting 30:344-356):

  logit(P(YES)) = a + b * logit(forecast)

fitted by maximum likelihood on all of a source's resolved questions. b < 1: forecasts too extreme; b > 1: too
timid; a shifts everything. Parameterised here as d = the log-odds shift at a 2% forecast and s = b - 1, so that
a = d - s * logit(0.02).

Shrinkage (partial pooling) toward a = 0, b = 1 (no correction): d and s are each pulled toward 0 with weight
w = tau^2 / (tau^2 + se^2), tau^2 estimated across all measured sources (moment estimator around 0, floor
TAU2_FLOOR). A source with little data is pulled most of the way to no correction.

Applied only (1) inside the forecast range the source's data covers (middle 95% of its forecasts) and (2) where the
shrunk line predicts better than no correction on questions held out of the fit (5 folds by question group;
leave-one-out for sources with a handful of questions). Otherwise the default is x1.

The line is written out as a log-odds shift at fixed knots (exact for a straight line), so the site reads every
source the same way: corrected logit = logit(p) + shift(p), shift linear in logit(p) between knots.
"""
import math

Z = 1.959964
TAU2_FLOOR = 0.01
SLIDER_BOUNDS = (0.1, 10.0)
LLM_SOURCES = ("futuresearch", "prophet-arena-ask")   # measured LLM forecasters used for the LLM pool
KNOTS = [0.001, 0.02, 0.1, 0.3, 0.6, 0.9, 0.98, 0.999]   # must match run_bias.KNOTS
REF_P = 0.02
REF_I = KNOTS.index(REF_P)                               # 'multiplier' = the line's factor at a 2% forecast
MIN_BIN_N = 30
Z_APPLY = 1.0       # applied only if the held-out gain exceeds one standard error
MIN_TEST_N = 5      # fewer held-out questions than this cannot show an improvement


def _lg(p):
    p = min(max(p, 0.001), 0.999)
    return math.log(p / (1 - p))


REF = _lg(REF_P)


def _clamp(x):
    return min(max(x, SLIDER_BOUNDS[0]), SLIDER_BOUNDS[1])


def interp(delta, p):
    """Log-odds shift of a curve (values at KNOTS) at forecast p: linear in logit(p), flat beyond the end knots."""
    x, kx = _lg(p), [_lg(k) for k in KNOTS]
    if x <= kx[0]:
        return delta[0]
    if x >= kx[-1]:
        return delta[-1]
    i = max(j for j in range(len(kx) - 1) if kx[j] <= x)
    t = (x - kx[i]) / (kx[i + 1] - kx[i])
    return delta[i] * (1 - t) + delta[i + 1] * t


def shift_at(part, p):
    """Log-odds shift at forecast p; 0 (no correction) outside the data's range."""
    sup = part.get("support")
    if not sup or not (sup[0] <= p <= sup[1]):
        return 0.0
    return interp(part["curve"]["delta"], p)


def corrected(p, adj):
    x = _lg(p) + shift_at(adj["low_prob"], p)
    return 1 / (1 + math.exp(-x))


def _support_bins(bins):
    """The forecast range holding the middle 95% of the forecasts, to bin edges."""
    bs = [x for x in bins or [] if x.get("n")]
    tot = sum(x["n"] for x in bs)
    if tot < MIN_BIN_N:
        return None
    cum, lo, hi = 0, None, None
    for x in bs:
        cum += x["n"]
        if lo is None and cum > 0.025 * tot:
            lo = x["lo"]
        if hi is None and cum >= 0.975 * tot:
            hi = min(x["hi"], 1.0)
    return [lo, hi]


def _line_curve(d, s, vd, vs, cds):
    """Knot values and 95% intervals of the shift d + s * (logit(p) - logit(0.02))."""
    delta, iv = [], []
    for k in KNOTS:
        x = _lg(k) - REF
        m = d + s * x
        sd = math.sqrt(max(vd + x * x * vs + 2 * x * cds, 0.0))
        delta.append(round(m, 5))
        iv.append([round(math.exp(m - Z * sd), 4), round(math.exp(m + Z * sd), 4)])
    return {"knots": KNOTS, "delta": delta, "multiplier": [round(math.exp(v), 4) for v in delta], "interval": iv,
            "flat": s == 0}


def _block(basis, curve, extra=None):
    m = math.exp(curve["delta"][REF_I])
    lo, hi = curve["interval"][REF_I]
    return {"basis": basis, "multiplier": round(m, 4), "interval": [lo, hi], "curve": curve,
            "measured": extra or {}, "support": None,
            "slider": {"default": round(m, 2), "min": round(_clamp(min(lo, 1.0)), 2),
                       "max": round(_clamp(max(hi, 1.0)), 2)}}


def _none(why):
    c = {"knots": KNOTS, "delta": [0.0] * len(KNOTS), "multiplier": [1.0] * len(KNOTS),
         "interval": [[1.0, 1.0]] * len(KNOTS), "flat": True}
    return {"basis": "none", "multiplier": 1.0, "interval": None, "curve": c, "support": None, "reason": why,
            "slider": {"default": 1.0, "min": 0.5, "max": 2.0}}


def _pool_curves(blocks):
    """Precision-weighted pool, knot by knot (log scale), widened to cover each member and 1."""
    out_d, out_iv = [], []
    for i in range(len(KNOTS)):
        ws = []
        for b in blocks:
            lo, hi = b["curve"]["interval"][i]
            se = max((math.log(hi) - math.log(lo)) / (2 * Z), 1e-6)
            ws.append((1 / se ** 2, b["curve"]["delta"][i]))
        W = sum(w for w, _ in ws)
        mu, se = sum(w * r for w, r in ws) / W, math.sqrt(1 / W)
        lo = min([math.exp(mu - Z * se)] + [math.exp(r) for _, r in ws])
        hi = max([math.exp(mu + Z * se)] + [math.exp(r) for _, r in ws] + [1.0])
        out_d.append(round(mu, 5))
        out_iv.append([round(lo, 4), round(hi, 4)])
    return out_d, out_iv


def _fit1(pts, tau2):
    """MAP log-odds shift d for a handful of resolved questions, prior d ~ Normal(0, tau2). Returns (d, sd)."""
    d, h = 0.0, 1 / tau2
    for _ in range(100):
        g, h = -d / tau2, 1 / tau2
        for p, y in pts:
            m = 1 / (1 + math.exp(-(_lg(p) + d)))
            g += y - m
            h += m * (1 - m)
        step = g / h
        d += step
        if abs(step) < 1e-12:
            break
    return d, math.sqrt(1 / h)


def _loo(pts, tau2):
    """Leave-one-out log-score gain of the prior-shrunk shift over no correction."""
    diffs = []
    for i in range(len(pts)):
        d, _ = _fit1(pts[:i] + pts[i + 1:], tau2)
        p, y = pts[i]
        ll = lambda x: math.log(1 / (1 + math.exp(-x))) if y else math.log(1 - 1 / (1 + math.exp(-x)))
        diffs.append(ll(_lg(p) + d) - ll(_lg(p)))
    n, tot = len(diffs), sum(diffs)
    m = tot / n
    se = math.sqrt(n * sum((x - m) ** 2 for x in diffs) / (n - 1)) if n > 1 else 0.0
    return {"n": n, "gain_per_1000": round(1000 * m, 3), "se_per_1000": round(1000 * se / n, 3),
            "z": round(tot / se, 3) if se else None, "total_gain": round(tot, 4), "total_se": round(se, 4),
            "method": "leave-one-out"}


def _combine(tests):
    tests = [t for t in tests if t]
    if not tests:
        return None
    tot = sum(t["total_gain"] for t in tests)
    se = math.sqrt(sum(t["total_se"] ** 2 for t in tests))
    n = sum(t["n"] for t in tests)
    return {"n": n, "gain_per_1000": round(1000 * tot / n, 3), "se_per_1000": round(1000 * se / n, 3),
            "z": round(tot / se, 3) if se else None, "total_gain": round(tot, 4), "total_se": round(se, 4)}


def _passes(t):
    return bool(t and t["n"] >= MIN_TEST_N and t.get("z") is not None and t["total_gain"] > 0 and t["z"] > Z_APPLY)


def _not_applied(b, test):
    out = dict(b)
    out["applied"] = False
    out["fitted"] = {"multiplier": b["multiplier"], "interval": b.get("interval"), "curve": b.get("curve"),
                     "llo": b.get("llo")}
    out["multiplier"] = 1.0
    out["curve"] = dict(_none("")["curve"], interval=(b.get("curve") or {}).get("interval"))
    sl = dict(b["slider"])
    sl["default"] = 1.0
    out["slider"] = sl
    out["test"] = test
    return out


def _check(s):
    """After the default correction, do the measured points sit inside their 95% intervals?"""
    pts = (s.get("low_prob") or {}).get("points") or []
    if not pts:
        return None
    raw_out, cor_out, outside = 0, 0, []
    sup = s["adjustment"]["low_prob"].get("support")
    for b in pts:
        c = corrected(b["mean_pred"], s["adjustment"])
        b["corrected_default"] = round(c, 6)
        b["in_support"] = bool(sup and sup[0] <= b["mean_pred"] <= sup[1])
        if not b["in_support"]:
            b["corrected_within_ci"] = None
            continue
        cin = b["ci_lo"] <= c <= b["ci_hi"]
        b["corrected_within_ci"] = cin
        raw_out += not (b["ci_lo"] <= b["mean_pred"] <= b["ci_hi"])
        cor_out += not cin
        if not cin:
            outside.append({"bin": [b["lo"], b["hi"]], "n": b["n"], "obs": b["obs"], "ci": [b["ci_lo"], b["ci_hi"]],
                            "raw": b["mean_pred"], "corrected": round(c, 6)})
    return {"n_points": len(pts), "raw_outside_ci": raw_out, "corrected_outside_ci": cor_out, "outside": outside,
            "what": "points inside the data range whose bin's Wilson 95% interval does not contain the mean "
                    "forecast, before and after the default correction"}


def _x(m):
    return "×%.2g" % m


def _test_sentence(blk):
    t = blk.get("test")
    if not t:
        return ""
    if blk.get("applied") is False and t["n"] < MIN_TEST_N:
        return (" With only %d resolved questions it cannot be tested on held-out questions, so it is not applied: "
                "default ×1." % t["n"])
    num = "%+.1f per 1,000 questions, give or take %.1f" % (t["gain_per_1000"], t["se_per_1000"])
    if blk.get("applied") is False:
        return (" On questions held out of the fit it did not predict better than no correction (log score %s), so "
                "it is not applied: default ×1." % num)
    return " On questions held out of the fit it predicted better than no correction (log score %s)." % num


def _explain(s, b, inf, labels):
    llo = b.get("llo") or (b.get("fitted") or {}).get("llo")
    if b["basis"] == "measured" and llo:
        txt = ("Fitted on its %s resolved questions (%s came true) as a straight line in log-odds: logit(came true) "
               "= %.2f + %.2f × logit(forecast), pulled toward no correction (0 and 1) by how uncertain each "
               "number is. %s"
               % (f"{llo['n']:,}", f"{llo['yes']:,}", llo["a"], llo["b"],
                  "A slope below 1 means its forecasts were too extreme." if llo["b"] < 0.97 else
                  "A slope above 1 means its forecasts were too timid." if llo["b"] > 1.03 else
                  "The slope is close to 1, so the line mostly shifts all forecasts the same way."))
    elif b["basis"].startswith("measured: few"):
        rq = inf.get("resolved_questions") or []
        yes = [q for q in rq if q["outcome"] == 1]
        no = [q for q in rq if q["outcome"] == 0]
        txt = ("Only %d resolved yes/no questions: %d happened (forecast %s) and %d did not (forecast %s). Fitted the "
               "same way as the platforms, with the same pull toward no correction, that gives %s."
               % (len(rq), len(yes), ", ".join("%g%%" % (100 * q["forecast"]) for q in yes), len(no),
                  ", ".join("%g%%" % (100 * q["forecast"]) for q in no), _x((b.get("fitted") or b)["multiplier"])))
    elif b["basis"] == "inferred: pooled LLM forecasters":
        txt = ("We found no resolved record for the setup we ran, so it borrows the pooled line of %s, the AI "
               "forecasters that have one. That is a stand-in, not this forecaster's own record."
               % " and ".join(labels.get(m, m) for m, _ in b.get("pool_members", [])))
    elif inf.get("plain", {}).get("low_prob"):
        txt = inf["plain"]["low_prob"]
    else:
        txt = "No correction: no resolved yes/no questions to measure it on."
    return txt + _test_sentence(b)


def compute(sources, inferred_cfg):
    """Adds sources[id]["adjustment"] in place and returns the method block for bias.json."""
    inferred_cfg = inferred_cfg or {}
    labels = {k: s.get("label", k) for k, s in sources.items()}
    fits = {k: s["correction_curves"] for k, s in sources.items() if (s.get("correction_curves") or {}).get("fitted")}
    def tau2(key, sekey):
        vals = [f[key] ** 2 - f[sekey] ** 2 for f in fits.values()]
        return max(TAU2_FLOOR, sum(vals) / len(vals)) if vals else TAU2_FLOOR
    t2d, t2s = tau2("d", "se_d"), tau2("s", "se_s")
    for k, s in sources.items():
        inf = inferred_cfg.get(k, {})
        f = fits.get(k)
        if f:
            vd, vs, cds = f["cov"][0][0], f["cov"][1][1], f["cov"][0][1]
            wd, ws = t2d / (t2d + vd), t2s / (t2s + vs)
            d, sl = wd * f["d"], ws * f["s"]
            b = _block("measured", _line_curve(d, sl, wd * vd, ws * vs, math.sqrt(wd * ws) * cds),
                       {"n": f["n"], "yes": f["yes"]})
            b["llo"] = {"a": round(d - sl * REF, 4), "b": round(1 + sl, 4), "a_fitted": f["a"], "b_fitted": f["b"],
                        "n": f["n"], "yes": f["yes"], "shrinkage_weight": {"d": round(wd, 4), "s": round(ws, 4)}}
            b["support"] = _support_bins((s.get("low_prob") or {}).get("bins"))
        elif inf.get("resolved_questions"):
            pts = [(q["forecast"], q["outcome"]) for q in inf["resolved_questions"]]
            d, sd = _fit1(pts, t2d)
            b = _block("measured: few resolved questions, prior-shrunk", _line_curve(d, 0.0, sd * sd, 0.0, 0.0),
                       {"n": len(pts), "yes": sum(y for _, y in pts), "prior_sd": round(math.sqrt(t2d), 4)})
            b["support"] = [min(p for p, _ in pts), max(p for p, _ in pts)]
            s["cv"] = {"long_shot": _loo(pts, t2d), "note": "leave-one-out over the resolved questions"}
        else:
            b = None
        s["adjustment"] = {"low_prob": b}
    pooled = None
    mem = [k for k in LLM_SOURCES if k in sources and (sources[k]["adjustment"]["low_prob"] or {}).get("basis") == "measured"]
    if mem:
        dl, iv = _pool_curves([sources[k]["adjustment"]["low_prob"] for k in mem])
        pooled = {"curve_delta": dl, "curve_interval": iv, "members": mem}
    for k, s in sources.items():
        inf = inferred_cfg.get(k, {})
        if s["adjustment"]["low_prob"] is None and inf.get("low_prob_from") == "llm_pool" and pooled:
            c = {"knots": KNOTS, "delta": pooled["curve_delta"],
                 "multiplier": [round(math.exp(x), 4) for x in pooled["curve_delta"]],
                 "interval": pooled["curve_interval"], "flat": False}
            b = _block("inferred: pooled LLM forecasters", c)
            b["pool_members"] = [[m, sources[m]["adjustment"]["low_prob"]["multiplier"]] for m in pooled["members"]]
            sups = [sources[m]["adjustment"]["low_prob"].get("support") for m in pooled["members"]]
            b["support"] = ([max(x[0] for x in sups), min(x[1] for x in sups)]
                            if all(sups) and max(x[0] for x in sups) < min(x[1] for x in sups) else None)
            b["reasoning"] = inf.get("low_prob_reasoning", [])
            b["citations"] = inf.get("citations", [])
            s["adjustment"]["low_prob"] = b
        if s["adjustment"]["low_prob"] is None:
            s["adjustment"]["low_prob"] = _none("no resolved yes/no questions")
        b = s["adjustment"]["low_prob"]
        if b["basis"].startswith("measured"):
            t = (s.get("cv") or {}).get("long_shot")
        elif b["basis"] == "inferred: pooled LLM forecasters":
            t = _combine([(sources[m].get("cv") or {}).get("long_shot") for m, _ in b.get("pool_members", [])])
        else:
            t = None
        if t:
            b = dict(b, test=t, applied=True) if _passes(t) else _not_applied(b, t)
        s["adjustment"]["low_prob"] = b
        a = s["adjustment"]
        # kept only so pages built before the AI factor's removal keep reading; always x1, never applied
        a["ai_domain"] = dict(_none("removed: one calibration correction per source"), applied=False)
        a["explain"] = {"low_prob": _explain(s, b, inf, labels)}
        if inf.get("resolved_questions"):
            a["resolved_questions"] = inf["resolved_questions"]
            a["resolved_questions_selection"] = inf.get("selection")
            a["resolved_questions_citations"] = inf.get("citations")
        if inf.get("resolved_amounts"):
            a["resolved_amounts"] = inf["resolved_amounts"]
        a["combined_default"] = b["multiplier"]
        chk = _check(s)
        if chk:
            a["check"] = chk
    return {
        "form": "logit(P(YES)) = a + b * logit(forecast), one line per source on all its resolved questions "
                "(linear-in-log-odds recalibration: Platt 1999; Turner et al. 2014, Machine Learning 95:261-289; "
                "Satopaa et al. 2014, Int. J. Forecasting 30:344-356). Written out as a log-odds shift at knots %s, "
                "exact for a straight line: corrected logit = logit(p) + shift(p). 'multiplier' is the factor on "
                "the odds at a 2%% forecast; the site reads the line at each source's own forecast." % KNOTS,
        "shrinkage": "d (shift at 2%%) and s (= b - 1) are each pulled toward 0 with w = tau^2 / (tau^2 + se^2), se "
                     "cluster-robust; tau^2 = max(%g, mean over measured sources of (estimate^2 - se^2))."
                     % TAU2_FLOOR,
        "tau": {"d": round(math.sqrt(t2d), 4), "s": round(math.sqrt(t2s), 4)},
        "support": "Applied only inside the range holding the middle 95% of the source's forecasts (XPT: its lowest "
                   "to highest resolved forecast; pooled: the overlap of the members' ranges). Outside it: x1.",
        "out_of_sample": "Applied only if, on questions held out of the fit (5 folds by question group, same "
                         "shrinkage; leave-one-out for XPT), the line beats no correction on log score by more than "
                         "%g standard error, with at least %d questions. Otherwise default x1; the fitted line stays "
                         "under 'fitted'. Pooled sources use their members' summed tests." % (Z_APPLY, MIN_TEST_N),
        "pooled_test": _combine([(s.get("cv") or {}).get("long_shot") for s in sources.values()
                                 if (s.get("correction_curves") or {}).get("fitted")]),
        "llm_pool": pooled,
        "ai_domain": "Removed. One calibration correction per source; adjustment.ai_domain is a x1 stub.",
        "explain": "adjustment.explain.low_prob: one plain sentence on the evidence and the held-out test.",
        "extrapolation": "All measured values come from questions resolving within days to about a year; applying "
                         "them to 10-year forecasts is an extrapolation.",
    }
