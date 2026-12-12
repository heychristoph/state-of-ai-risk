"""Bias adjustments per source: shrinkage toward no correction, plus labelled inferred values.

Each source gets an "adjustment" block with two separate multipliers on the forecast's odds:

  low_prob   how far forecasts below 10% are off on NON-AI questions (observed / predicted); AI questions are
             left out so they do not feed both factors
  ai_domain  how much further off AI questions are than non-AI questions at the same forecast, from a
             calibration fit on ALL probability levels with an AI intercept and AI slope, read off at a 2% forecast
             (fallback where there are no rows: ratio of ratios below 10%)

corrected odds = raw odds x low_prob.multiplier x ai_domain.multiplier   (for forecasts below 10%, odds ~ probability)

Measured multipliers (basis "measured") use partial pooling toward 1 (= no correction):
  r = log(measured ratio), se = its standard error from the 95% interval, prior r ~ Normal(0, tau^2),
  posterior mean = w * r with w = tau^2 / (tau^2 + se^2), posterior sd = sqrt(w) * se.
tau is estimated once per component from all measured sources (moment estimator around 0:
tau^2 = max(TAU2_FLOOR, mean(r_i^2 - se_i^2))), so a source with few events (large se) is pulled most of the way to
1, and a large, precise source keeps most of its measured value. No event-count cut-off.

Sources with no measurement get an inferred value (basis "inferred") from data/calibration/literature.json
("inferred" block, hand-written with citations), or, for LLM forecasters with no data of their own, the
precision-weighted pool of measured LLM forecasters (basis "inferred: pooled LLM forecasters").

Every block carries a slider (default, min, max) for the site: default = posterior mean or inferred value,
min/max = 95% posterior interval or the stated inferred range.
"""
import math

Z = 1.959964
TAU2_FLOOR = 0.01            # keeps tau above ~0.1 on the log scale so one precise source can't force tau to 0
SLIDER_BOUNDS = (0.1, 10.0)
LLM_SOURCES = ("futuresearch", "prophet-arena-ask")   # measured LLM forecasters used for the LLM pool


def _se_from_ci(value, ci):
    """Standard error of log(value) from a 95% interval; None if unusable."""
    if value is None or not ci or value <= 0:
        return None
    lo, hi = ci
    if hi is None or hi <= 0:
        return None
    if lo is not None and lo > 0:
        return (math.log(hi) - math.log(lo)) / (2 * Z)
    return (math.log(hi) - math.log(value)) / Z  # lower bound at 0: use the upper half only


def _measure_low(s):
    lp = s.get("low_prob") or {}
    non = (lp.get("non_ai") or {}).get("lt10")
    l, what = (non, "observed / predicted, forecasts below 10%, NON-AI questions only") if non else \
        (lp.get("lt10") or {}, "observed / predicted, forecasts below 10%, all questions (published figure; "
                               "no AI/non-AI split available)")
    r, se = l.get("ratio"), _se_from_ci(l.get("ratio"), l.get("ratio_ci"))
    if r and se:
        return {"value": r, "ci": l["ratio_ci"], "se_log": se, "n": l.get("n"), "yes": l.get("yes"), "what": what}
    return None


AI_EVAL = 0.02   # the AI factor is read off the all-probability fit at a 2% forecast (the site's range is 0.2-8%)


def _measure_ai(s):
    ad = s.get("ai_domain") or {}
    fit = ((ad.get("interaction") or {}).get("all_p")) or {}
    if fit.get("fitted"):
        pt = next((x for x in fit.get("ai_odds_multiplier_at", []) if x["forecast"] == AI_EVAL), None)
        if pt and pt.get("se_log"):
            return {"value": pt["ai_odds_multiplier"], "ci": pt["ci"], "se_log": pt["se_log"],
                    "n_ai": fit.get("n_ai"), "yes_ai": fit.get("yes_ai"), "evaluated_at": AI_EVAL,
                    "what": "odds multiplier for AI vs non-AI questions at a %g%% forecast, from a logistic "
                            "calibration fit on ALL forecasts (0-100%%) with an AI intercept and AI slope: "
                            "outcome ~ logit(p) + AI + AI x logit(p)" % (AI_EVAL * 100)}
    ror = ad.get("ratio_of_ratios_lt10")
    if ror and ror.get("value") and ror.get("ci"):
        se = _se_from_ci(ror["value"], ror["ci"])
        ai = (ad.get("ai") or {}).get("lt10") or {}
        if se:
            return {"value": ror["value"], "ci": ror["ci"], "se_log": se, "n_ai": ai.get("n"), "yes_ai": ai.get("yes"),
                    "what": "(AI obs/pred) / (non-AI obs/pred), forecasts below 10%"}
    a, n = ad.get("ai"), ad.get("non_ai")   # literature entries: AI and non-AI blocks with obs intervals
    if isinstance(a, dict) and isinstance(n, dict) and a.get("mean_pred") and n.get("mean_pred") and "ci_hi" in a:
        ra, rn = a["obs"] / a["mean_pred"], n["obs"] / n["mean_pred"]
        sa = _se_from_ci(ra, [a["ci_lo"] / a["mean_pred"], a["ci_hi"] / a["mean_pred"]])
        sn = _se_from_ci(rn, [n["ci_lo"] / n["mean_pred"], n["ci_hi"] / n["mean_pred"]])
        if ra > 0 and rn > 0 and sa and sn:
            v, se = ra / rn, math.sqrt(sa ** 2 + sn ** 2)
            return {"value": round(v, 4), "ci": [round(v * math.exp(-Z * se), 4), round(v * math.exp(Z * se), 4)],
                    "se_log": se, "n_ai": a.get("n"), "yes_ai": a.get("yes"),
                    "what": "(AI obs/pred) / (non-AI obs/pred), forecasts below 10%; interval from the two published "
                            "intervals, treated as independent"}
    return None


def _tau2(ms):
    if not ms:
        return TAU2_FLOOR
    return max(TAU2_FLOOR, sum(math.log(m["value"]) ** 2 - m["se_log"] ** 2 for m in ms) / len(ms))


def _clamp(x):
    return min(max(x, SLIDER_BOUNDS[0]), SLIDER_BOUNDS[1])


def _shrink(m, tau2):
    r, se = math.log(m["value"]), m["se_log"]
    w = tau2 / (tau2 + se ** 2)
    mu, sd = w * r, math.sqrt(w) * se
    mult = math.exp(mu)
    lo, hi = math.exp(mu - Z * sd), math.exp(mu + Z * sd)
    return {"basis": "measured", "multiplier": round(mult, 4), "interval": [round(lo, 4), round(hi, 4)],
            "measured": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()},
            "shrinkage_weight": round(w, 4),
            "slider": {"default": round(mult, 2), "min": round(_clamp(lo), 2), "max": round(_clamp(hi), 2)}}


def _inferred(block, citations_default=None):
    lo, hi = block["range"]
    return {"basis": "inferred", "multiplier": block["multiplier"], "interval": [lo, hi],
            "direction": block.get("direction"), "reasoning": block["reasoning"],
            "citations": block.get("citations", citations_default or []),
            "slider": {"default": round(block["multiplier"], 2), "min": round(_clamp(lo), 2),
                       "max": round(_clamp(hi), 2)}}


def _none(why):
    return {"basis": "none", "multiplier": 1.0, "interval": None, "reason": why,
            "slider": {"default": 1.0, "min": 0.5, "max": 2.0}}


def _pool(blocks):
    """Precision-weighted mean on the log scale of shrunk measured blocks."""
    ws = [(1 / ((math.log(b["interval"][1]) - math.log(b["interval"][0])) / (2 * Z)) ** 2, math.log(b["multiplier"]))
          for b in blocks]
    W = sum(w for w, _ in ws)
    mu, se = sum(w * r for w, r in ws) / W, math.sqrt(1 / W)
    # the pool's interval is widened to cover every member's own estimate: these are different systems
    lo = min([math.exp(mu - Z * se)] + [b["multiplier"] for b in blocks])
    hi = max([math.exp(mu + Z * se)] + [b["multiplier"] for b in blocks] + [1.0])
    return math.exp(mu), lo, hi


KNOTS = [0.02, 0.1, 0.3, 0.6, 0.9, 0.98]   # must match run_bias.KNOTS
REF_I = KNOTS.index(AI_EVAL)                          # the slider is the curve's value at the 2% knot


def _lg(p):
    p = min(max(p, 0.001), 0.999)
    return math.log(p / (1 - p))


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


def _curve_measured(part):
    if not part:
        return None
    return {"delta": part["delta"], "se": part["se"], "n_near": part.get("n_near")}


def _const_curve(m):
    """A single ratio (no curve available) as a flat curve: same shift and se at every knot."""
    d = math.log(m["value"])
    return {"delta": [d] * len(KNOTS), "se": [m["se_log"]] * len(KNOTS), "flat": True}


def _tau2_knots(curves):
    """One tau^2 per factor, pooled over all knots and all measured sources (5 sources per knot is too few for a
    stable per-knot estimate); returned per knot for a uniform interface."""
    vals = [c["delta"][i] ** 2 - c["se"][i] ** 2 for c in curves for i in range(len(KNOTS))]
    t = max(TAU2_FLOOR, sum(vals) / len(vals)) if vals else TAU2_FLOOR
    return [t] * len(KNOTS)


def _shrink_curve(c, tau2, measured_extra):
    w = [t / (t + se ** 2) for t, se in zip(tau2, c["se"])]
    d = [wi * di for wi, di in zip(w, c["delta"])]
    sd = [math.sqrt(wi) * se for wi, se in zip(w, c["se"])]
    mult = [math.exp(x) for x in d]
    iv = [[math.exp(x - Z * s), math.exp(x + Z * s)] for x, s in zip(d, sd)]
    lo, hi = iv[REF_I]
    return {"basis": "measured", "multiplier": round(mult[REF_I], 4), "interval": [round(lo, 4), round(hi, 4)],
            "curve": {"knots": KNOTS, "delta": [round(x, 5) for x in d], "multiplier": [round(x, 4) for x in mult],
                      "interval": [[round(a, 4), round(b, 4)] for a, b in iv],
                      "shrinkage_weight": [round(x, 4) for x in w],
                      "measured_delta": [round(x, 5) for x in c["delta"]], "measured_se": [round(x, 5) for x in c["se"]],
                      "flat": bool(c.get("flat"))},
            "measured": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in (measured_extra or {}).items()},
            "slider": {"default": round(mult[REF_I], 2), "min": round(_clamp(lo), 2), "max": round(_clamp(hi), 2)}}


def _flat(block):
    """Give an inferred / none block a flat curve so the site can treat every source the same way."""
    m = block["multiplier"]
    iv = block.get("interval") or [m, m]
    block.setdefault("support", None)
    block["curve"] = {"knots": KNOTS, "delta": [round(math.log(m), 5)] * len(KNOTS),
                      "multiplier": [round(m, 4)] * len(KNOTS), "interval": [iv] * len(KNOTS), "flat": True}
    return block


def _pool_curves(blocks):
    """Precision-weighted pool, knot by knot (log scale), widened to cover each member and 1."""
    out_d, out_iv = [], []
    for i in range(len(KNOTS)):
        ws = []
        for b in blocks:
            lo, hi = b["curve"]["interval"][i]
            se = (math.log(hi) - math.log(lo)) / (2 * Z)
            ws.append((1 / se ** 2, b["curve"]["delta"][i]))
        W = sum(w for w, _ in ws)
        mu, se = sum(w * r for w, r in ws) / W, math.sqrt(1 / W)
        lo = min([math.exp(mu - Z * se)] + [math.exp(r) for _, r in ws])
        hi = max([math.exp(mu + Z * se)] + [math.exp(r) for _, r in ws] + [1.0])
        out_d.append(mu)
        out_iv.append([lo, hi])
    return out_d, out_iv


def shift_at(part, p):
    """Log-odds shift of one adjustment part at forecast p; 0 (no correction) outside the part's data range."""
    sup = part.get("support")
    if not sup or not (sup[0] <= p <= sup[1]):
        return 0.0
    return interp(part["curve"]["delta"], p)


def corrected(p, adj, ai):
    """Default-corrected probability for forecast p: general curve, plus the AI curve for AI questions."""
    x = _lg(p) + shift_at(adj["low_prob"], p)
    if ai:
        x += shift_at(adj["ai_domain"], p)
    return 1 / (1 + math.exp(-x))


MIN_BIN_N = 30   # a bin needs this many forecasts to count toward a curve's data range


def _support_bins(bins):
    """The forecast range holding the middle 95% of the group's forecasts, to bin edges: from the bin where the
    cumulative count passes 2.5% to the bin where it reaches 97.5%."""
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


def _check(s):
    """Sanity check: after the default correction, do the measured points sit inside their 95% intervals?"""
    pts = (s.get("low_prob") or {}).get("points") or []
    if not pts:
        return None
    raw_out, cor_out, outside = 0, 0, []
    for b in pts:
        c = corrected(b["mean_pred"], s["adjustment"], b["group"] == "ai")
        b["corrected_default"] = round(c, 6)
        parts = ("low_prob", "ai_domain") if b["group"] == "ai" else ("low_prob",)
        sups = [s["adjustment"][k].get("support") for k in parts]
        b["in_support"] = all(sp and sp[0] <= b["mean_pred"] <= sp[1] for sp in sups)
        rin = b["ci_lo"] <= b["mean_pred"] <= b["ci_hi"]
        cin = b["ci_lo"] <= c <= b["ci_hi"]
        if not b["in_support"]:
            b["corrected_within_ci"] = None
            continue
        b["corrected_within_ci"] = cin
        raw_out += not rin
        cor_out += not cin
        if not cin:
            outside.append({"group": b["group"], "bin": [b["lo"], b["hi"]], "n": b["n"], "obs": b["obs"],
                            "ci": [b["ci_lo"], b["ci_hi"]], "raw": b["mean_pred"], "corrected": round(c, 6)})
    return {"n_points": len(pts), "raw_outside_ci": raw_out, "corrected_outside_ci": cor_out,
            "outside": outside,
            "what": "points = low_prob.points (non-AI and AI bins); a point is outside when its bin's Wilson 95% "
                    "interval on the observed rate does not contain the (corrected) mean forecast"}


def _fit1(pts, off, tau2):
    """MAP log-odds shift d for a few resolved yes/no questions: y ~ Bernoulli(expit(logit(p) + off + d)),
    prior d ~ Normal(0, tau2), the same prior width the platform knots are shrunk with. Returns (d, sd)."""
    d = 0.0
    for _ in range(100):
        g, h = -d / tau2, 1 / tau2
        for p, y in pts:
            m = 1 / (1 + math.exp(-(_lg(p) + off + d)))
            g += y - m
            h += m * (1 - m)
        step = g / h
        d += step
        if abs(step) < 1e-12:
            break
    return d, math.sqrt(1 / h)


def _block_from_shift(d, sd, basis, extra):
    lo, hi = math.exp(d - Z * sd), math.exp(d + Z * sd)
    b = {"basis": basis, "multiplier": round(math.exp(d), 4), "interval": [round(lo, 4), round(hi, 4)],
         "measured": extra, "slider": {"default": round(math.exp(d), 2), "min": round(_clamp(lo), 2),
                                       "max": round(_clamp(hi), 2)}}
    return _flat(b)


def _pct(x):
    return ("%.1f%%" % (x * 100)).replace(".0%", "%") if x is not None else "n/a"


def _x(m):
    return "\u00d7%.2g" % m


def _rng(sup):
    return "%s-%s" % (_pct(sup[0]), _pct(sup[1])) if sup else "no range"


def _explain(k, s, adj, inf):
    """One plain sentence per slider on the evidence behind it. The site adds the value at the source's own
    forecast (the curve differs by level), so these sentences carry no level-specific number."""
    lp, ad = adj["low_prob"], adj["ai_domain"]
    out = {}
    cc = s.get("correction_curves") or {}
    if lp["basis"] == "measured" and cc.get("fitted"):
        out["low_prob"] = ("Fitted on its %s non-AI questions (%s came true): at each forecast level, how often they "
                           "came true against what was forecast, smoothed across neighbouring levels. Levels with "
                           "little data are pulled toward \u00d71." % (f"{cc['n'] - cc['n_ai']:,}",
                                                  f"{sum(b['yes'] or 0 for b in s['low_prob']['non_ai']['bins']):,}"))
    if ad["basis"] == "measured" and cc.get("fitted"):
        out["ai_domain"] = ("Fitted on its %s AI questions (%s came true) against its non-AI questions at the same "
                            "forecast, smoothed across neighbouring levels. Levels with little data are pulled toward "
                            "\u00d71." % (f"{cc['n_ai']:,}", f"{cc['yes_ai']:,}"))
    rq = inf.get("resolved_questions")
    if rq:
        non = [q for q in rq if not q["ai"]]
        ai = [q for q in rq if q["ai"]]
        out["low_prob"] = ("Only %d resolved yes/no questions outside AI, and neither happened: %s. Fitted the same way "
                           "as the platforms, with the same pull toward \u00d71, that gives %s."
                           % (len(non), "; ".join("%s, forecast %s" % (q["question"].split(". ", 1)[1], _pct(q["forecast"]))
                                                  for q in non), _x((lp.get("fitted") or lp)["multiplier"])))
        yes = [q for q in ai if q["outcome"] == 1]
        no = [q for q in ai if q["outcome"] == 0]
        short = lambda q: q["question"].split(". ", 1)[1].split(" (")[0].replace(" benchmark score reached", "") \
            .replace(" hard-subset score reached", "")
        out["ai_domain"] = ("It gave %s to %d AI milestones that all happened (%s), and %s to %s, which did not. Fitted "
                            "the same way as the platforms, with the same pull toward \u00d71, that gives %s."
                            % (", ".join(_pct(q["forecast"]) for q in yes), len(yes), ", ".join(short(q) for q in yes),
                               _pct(no[0]["forecast"]) if no else "", short(no[0]) if no else "",
                               _x((ad.get("fitted") or ad)["multiplier"])))
    for part in ("low_prob", "ai_domain"):
        if part in (inf.get("plain") or {}):
            out[part] = inf["plain"][part]
    for part, blk in (("low_prob", lp), ("ai_domain", ad)):
        if blk.get("basis") == "inferred: pooled LLM forecasters":
            out[part] = ("No track record of its own, so it uses the pooled curve of %s, the AI forecasters that have "
                         "one." % " and ".join(sources_label.get(m, m) for m, _ in blk.get("pool_members", [])))
        if blk.get("basis") == "none" and part not in out:
            out[part] = "No correction: no resolved questions to measure it on."
    return out


sources_label = {}

CV_KEY = {"low_prob": "long_shot", "ai_domain": "ai"}
Z_APPLY = 1.0   # a term is applied only if its out-of-sample gain exceeds one standard error


def _loo(pts, off_fn, tau2):
    """Leave-one-out log-score gain of a prior-shrunk shift over no shift, for a handful of questions."""
    diffs = []
    for i in range(len(pts)):
        rest = pts[:i] + pts[i + 1:]
        d, _ = _fit1(rest, 0.0, tau2) if off_fn is None else _fit1(rest, off_fn, tau2)
        p, y = pts[i]
        base = _lg(p) + (off_fn or 0.0)
        ll = lambda x: math.log(1 / (1 + math.exp(-x))) if y else math.log(1 - 1 / (1 + math.exp(-x)))
        diffs.append(ll(base + d) - ll(base))
    n = len(diffs)
    tot = sum(diffs)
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


MIN_TEST_N = 5   # fewer held-out questions than this cannot show an improvement


def _passes(t):
    return bool(t and t["n"] >= MIN_TEST_N and t.get("z") is not None and t["total_gain"] > 0 and t["z"] > Z_APPLY)


def _not_applied(b, test):
    out = dict(b)
    out["applied"] = False
    out["fitted"] = {"multiplier": b["multiplier"], "interval": b.get("interval"), "curve": b.get("curve")}
    out["multiplier"] = 1.0
    out["curve"] = {"knots": KNOTS, "delta": [0.0] * len(KNOTS), "multiplier": [1.0] * len(KNOTS),
                    "interval": (b.get("curve") or {}).get("interval"), "flat": True}
    sl = dict(b.get("slider") or {})
    sl["default"] = 1.0
    sl["min"], sl["max"] = min(sl.get("min", 1.0), 1.0), max(sl.get("max", 1.0), 1.0)
    out["slider"] = sl
    out["test"] = test
    return out


def _test_sentence(blk, part="low_prob"):
    t = blk.get("test")
    than = "no correction" if part == "low_prob" else "the long-shot correction alone"
    if not t:
        return ""
    num = "%+.1f per 1,000 questions, give or take %.1f" % (t["gain_per_1000"], t["se_per_1000"])
    if blk.get("applied") is False and t["n"] < MIN_TEST_N:
        return (" With only %d resolved questions it cannot be tested on held-out questions, so it is not applied: "
                "default \u00d71." % t["n"])
    if blk.get("applied") is False:
        return (" Tested on questions held out of the fit, it did not predict better than %s (log score "
                "%s), so it is not applied: default \u00d71." % (than, num))
    return " Tested on questions held out of the fit, it predicted better than %s (log score %s)." % (than, num)


def compute(sources, inferred_cfg):
    """Adds sources[id]["adjustment"] in place and returns the method block for bias.json."""
    low_c, ai_c, low_x, ai_x = {}, {}, {}, {}
    for k, s in sources.items():
        cc = s.get("correction_curves") or {}
        if cc.get("fitted"):
            low_c[k] = _curve_measured(cc["general"])
            low_x[k] = {"n": cc["n"], "what": "general curve: log-odds shift at each knot, non-AI questions, all "
                                             "forecasts (0-100%)"}
            ai_c[k] = _curve_measured(cc.get("ai_extra"))
            ai_x[k] = {"n_ai": cc["n_ai"], "yes_ai": cc["yes_ai"],
                       "what": "AI curve: extra log-odds shift of AI questions over non-AI at each knot"}
        else:
            m = _measure_low(s)
            low_c[k], low_x[k] = (_const_curve(m), m) if m else (None, None)
            m = _measure_ai(s)
            ai_c[k], ai_x[k] = (_const_curve(m), m) if m else (None, None)
    tau2_low = _tau2_knots([c for c in low_c.values() if c])
    tau2_ai = _tau2_knots([c for c in ai_c.values() if c])
    for k, s in sources.items():
        inf = (inferred_cfg or {}).get(k, {})
        adj = {}
        if low_c[k]:
            adj["low_prob"] = _shrink_curve(low_c[k], tau2_low, low_x[k])
            adj["low_prob"]["support"] = _support_bins(((s.get("low_prob") or {}).get("non_ai") or {}).get("bins"))
        elif "low_prob" in inf:
            adj["low_prob"] = _flat(_inferred(inf["low_prob"]))
        else:
            adj["low_prob"] = None
        rq = inf.get("resolved_questions")
        if rq:
            non = [(q["forecast"], q["outcome"]) for q in rq if not q["ai"]]
            ai = [(q["forecast"], q["outcome"]) for q in rq if q["ai"]]
            g, sg = _fit1(non, 0.0, tau2_low[REF_I])
            e, se = _fit1(ai, g, tau2_ai[REF_I])
            basis = "measured: few resolved questions, prior-shrunk"
            adj["low_prob"] = _block_from_shift(g, sg, basis, {"n": len(non), "yes": sum(y for _, y in non),
                                                               "prior_sd": round(math.sqrt(tau2_low[REF_I]), 4)})
            adj["ai_domain"] = _block_from_shift(e, se, basis, {"n_ai": len(ai), "yes_ai": sum(y for _, y in ai),
                                                                "prior_sd": round(math.sqrt(tau2_ai[REF_I]), 4)})
            adj["low_prob"]["support"] = [min(p for p, _ in non), max(p for p, _ in non)]
            adj["ai_domain"]["support"] = [min(p for p, _ in ai), max(p for p, _ in ai)]
            s["cv"] = {"long_shot": _loo(non, None, tau2_low[REF_I]), "ai": _loo(ai, g, tau2_ai[REF_I]),
                       "note": "leave-one-out over the resolved questions; the AI test holds the general shift fixed"}
            s["adjustment"] = adj
            continue
        if ai_c[k]:
            adj["ai_domain"] = _shrink_curve(ai_c[k], tau2_ai, ai_x[k])
            adj["ai_domain"]["support"] = _support_bins(((s.get("ai_domain") or {}).get("ai") or {}).get("bins"))
        elif inf.get("ai_domain_from") == "llm_pool":
            adj["ai_domain"] = None
        elif "ai_domain" in inf:
            adj["ai_domain"] = _flat(_inferred(inf["ai_domain"]))
        else:
            adj["ai_domain"] = _flat(_none("no AI vs non-AI data and no inferred value"))
        s["adjustment"] = adj
    pooled = {}
    for part in ("low_prob", "ai_domain"):
        mem = [k for k in LLM_SOURCES if k in sources and sources[k]["adjustment"].get(part)
               and sources[k]["adjustment"][part]["basis"] == "measured"]
        if mem:
            d, iv = _pool_curves([sources[k]["adjustment"][part] for k in mem])
            pooled[part] = {"multiplier": round(math.exp(d[REF_I]), 4), "range": [round(x, 4) for x in iv[REF_I]],
                            "curve_delta": [round(x, 5) for x in d],
                            "curve_interval": [[round(a, 4), round(c, 4)] for a, c in iv], "members": mem}
    for k, s in sources.items():
        sources_label[k] = s.get("label", k)
    for k, s in sources.items():
        inf = (inferred_cfg or {}).get(k, {})
        for part in ("low_prob", "ai_domain"):
            pl = pooled.get(part)
            if s["adjustment"].get(part) is None and inf.get(part + "_from") == "llm_pool" and pl:
                b = _inferred({"multiplier": pl["multiplier"], "range": pl["range"],
                               "reasoning": inf.get(part + "_reasoning", []) + [
                                   "Value = precision-weighted pool (log scale), knot by knot, of the shrunk measured "
                                   "%s curves of %s; the range is widened to cover each member and 1."
                                   % (part, ", ".join(pl["members"]))],
                               "citations": inf.get("citations", [])})
                b["basis"] = "inferred: pooled LLM forecasters"
                b["pool_members"] = [[m, sources[m]["adjustment"][part]["multiplier"]] for m in pl["members"]]
                sups = [sources[m]["adjustment"][part].get("support") for m in pl["members"]]
                b["support"] = ([max(x[0] for x in sups), min(x[1] for x in sups)]
                                if all(sups) and max(x[0] for x in sups) < min(x[1] for x in sups) else None)
                b["curve"] = {"knots": KNOTS, "delta": pl["curve_delta"],
                              "multiplier": [round(math.exp(x), 4) for x in pl["curve_delta"]],
                              "interval": pl["curve_interval"], "flat": False}
                s["adjustment"][part] = b
        for part in ("low_prob", "ai_domain"):
            b = s["adjustment"].get(part)
            if not b:
                continue
            if b["basis"].startswith("measured") and (s.get("cv") or {}).get(CV_KEY[part]):
                t = s["cv"][CV_KEY[part]]
            elif b["basis"] == "inferred: pooled LLM forecasters":
                t = _combine([(sources[m].get("cv") or {}).get(CV_KEY[part]) for m, _ in b.get("pool_members", [])])
            else:
                continue
            if t:
                s["adjustment"][part] = dict(b, test=t, applied=True) if _passes(t) else _not_applied(b, t)
        if s["adjustment"]["low_prob"] is None:
            s["adjustment"]["low_prob"] = _flat(_none("no measurement and no inferred value"))
        if s["adjustment"]["ai_domain"] is None:
            s["adjustment"]["ai_domain"] = _flat(_none("no measurement and no inferred value"))
        a = s["adjustment"]
        a["explain"] = _explain(k, s, a, inf)
        for part in ("low_prob", "ai_domain"):
            if part in a["explain"]:
                a["explain"][part] += _test_sentence(a[part], part)
        if inf.get("resolved_questions"):
            a["resolved_questions"] = inf["resolved_questions"]
            a["resolved_questions_selection"] = inf.get("selection")
            a["resolved_questions_citations"] = inf.get("citations")
        if inf.get("resolved_amounts"):
            a["resolved_amounts"] = inf["resolved_amounts"]
        a["combined_default"] = round(a["low_prob"]["multiplier"] * a["ai_domain"]["multiplier"], 4)
        chk = _check(s)
        if chk:
            a["check"] = chk
    return {
        "form": "Each source has two correction curves, each a log-odds shift at fixed knot forecasts %s, joined "
                "linearly on the logit scale and flat beyond the end knots. corrected logit = logit(raw) + "
                "low_prob curve(raw) [+ ai_domain curve(raw) for AI questions]. 'multiplier' and the slider are the "
                "curve's odds multiplier at a 2%% forecast; moving a slider shifts its whole curve by "
                "log(slider / default). combined_default is the product of the two at 2%%." % KNOTS,
        "split": "The general curve is fitted on non-AI questions; the AI curve is the extra shift for AI questions "
                 "on top of it (one joint fit on all forecasts). AI questions do not feed the general curve.",
        "shrinkage": "Each knot is shrunk separately toward 0 (no correction): posterior = w x measured shift, "
                     "w = tau^2 / (tau^2 + se^2), se = the knot's cluster-robust standard error. one tau^2 per factor = "
                     "max(%g, mean over all knots and measured sources of (shift^2 - se^2)). Knots with little data are pulled "
                     "toward no correction; no minimum event count." % TAU2_FLOOR,
        "tau_low_prob": [round(math.sqrt(t), 4) for t in tau2_low],
        "tau_ai_domain": [round(math.sqrt(t), 4) for t in tau2_ai],
        "knots": KNOTS,
        "n_measured_low_prob": sum(1 for c in low_c.values() if c),
        "n_measured_ai_domain": sum(1 for c in ai_c.values() if c),
        "inferred": "basis 'inferred' = no measurement for this source; the value and range are a labelled judgement "
                    "from the cited literature in data/calibration/literature.json, not a fit. Their curves are "
                    "flat (same shift at every knot).",
        "llm_pool": pooled,
        "support": "Each part has 'support' = the forecast range its data covers: the bins holding the middle 95%% of "
                   "that question type's forecasts (at least %d forecasts) (XPT: lowest to highest resolved forecast; "
                   "pooled: the overlap of the members' ranges). Outside it the part applies no correction (x1). "
                   "Inferred parts have no range." % MIN_BIN_N,
        "few_questions": "Sources with only a handful of resolved yes/no questions (XPT): one log-odds shift per "
                         "factor, fitted by maximum a posteriori with prior Normal(0, tau^2) at the 2%% knot, the same "
                         "pull toward no correction as the platforms. General shift from non-AI questions; AI shift "
                         "from AI questions on top of it. Flat curve.",
        "out_of_sample": "Each measured term is tested on questions held out of its fit (5 folds by question group "
                         "for platforms, fitted with the same shrinkage as applied; leave-one-out for XPT). Gain = "
                         "log-score improvement over no correction (long-shot term, on non-AI questions) or over the "
                         "long-shot curve alone (AI term, on AI questions). A term is applied only if its total gain "
                         "is positive and more than %g standard error, with at least 5 held-out questions; otherwise the default is x1 and the fitted "
                         "value stays in 'fitted' for the slider. Pooled sources use their members' summed tests."
                         % Z_APPLY,
        "pooled_tests": {part: _combine([(s.get("cv") or {}).get(CV_KEY[part]) for s in sources.values()
                                         if (s.get("adjustment") or {}).get(part, {}).get("basis", "").startswith("measured")])
                         for part in ("low_prob", "ai_domain")},
        "explain": "adjustment.explain: one plain sentence per slider with the numbers behind its value.",
        "check": "adjustment.check: after the default correction, how many of the source's measured points "
                 "(low_prob.points) still sit outside their bin's 95% interval, against the raw forecasts.",
        "slider": "default = shrunk value at 2%% (measured) or the inferred value; min/max = its 95%% interval or the "
                  "inferred range, clamped to [%g, %g]." % SLIDER_BOUNDS,
        "extrapolation": "All measured values come from questions resolving within days to about a year; applying "
                         "them to 10-year forecasts is an extrapolation.",
    }
