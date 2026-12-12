"""Bias adjustments per source: shrinkage toward no correction, plus labelled inferred values.

Each source gets an "adjustment" block with two separate multipliers on the forecast's odds:

  low_prob   how far forecasts below 10% are off on all questions (observed / predicted)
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
    l = (s.get("low_prob") or {}).get("lt10") or {}
    r, se = l.get("ratio"), _se_from_ci(l.get("ratio"), l.get("ratio_ci"))
    if r and se:
        return {"value": r, "ci": l["ratio_ci"], "se_log": se, "n": l.get("n"), "yes": l.get("yes"),
                "what": "observed / predicted, forecasts below 10%, all questions"}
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


def compute(sources, inferred_cfg):
    """Adds sources[id]["adjustment"] in place and returns the method block for bias.json."""
    low_m = {k: _measure_low(s) for k, s in sources.items()}
    ai_m = {k: _measure_ai(s) for k, s in sources.items()}
    tau2_low = _tau2([m for m in low_m.values() if m])
    tau2_ai = _tau2([m for m in ai_m.values() if m])
    for k, s in sources.items():
        inf = (inferred_cfg or {}).get(k, {})
        adj = {}
        if low_m[k]:
            adj["low_prob"] = _shrink(low_m[k], tau2_low)
        elif "low_prob" in inf:
            adj["low_prob"] = _inferred(inf["low_prob"])
        else:
            adj["low_prob"] = None
        if ai_m[k]:
            adj["ai_domain"] = _shrink(ai_m[k], tau2_ai)
        elif "ai_domain" in inf:
            adj["ai_domain"] = _inferred(inf["ai_domain"])
        else:
            adj["ai_domain"] = _none("no AI vs non-AI data and no inferred value")
        s["adjustment"] = adj
    pool_members = [k for k in LLM_SOURCES if k in sources and sources[k]["adjustment"]["low_prob"]
                    and sources[k]["adjustment"]["low_prob"]["basis"] == "measured"]
    pooled = None
    if pool_members:
        m, lo, hi = _pool([sources[k]["adjustment"]["low_prob"] for k in pool_members])
        pooled = {"multiplier": round(m, 4), "range": [round(lo, 4), round(hi, 4)], "members": pool_members}
    for k, s in sources.items():
        inf = (inferred_cfg or {}).get(k, {})
        if s["adjustment"]["low_prob"] is None and inf.get("low_prob_from") == "llm_pool" and pooled:
            b = _inferred({"multiplier": pooled["multiplier"], "range": pooled["range"], "direction": "over",
                           "reasoning": inf.get("low_prob_reasoning", []) + [
                               "Value = precision-weighted pool (log scale) of the shrunk measured low-probability "
                               "multipliers of %s; the range is widened to cover each member and 1."
                               % ", ".join(pool_members)],
                           "citations": inf.get("citations", [])})
            b["basis"] = "inferred: pooled LLM forecasters"
            s["adjustment"]["low_prob"] = b
        if s["adjustment"]["low_prob"] is None:
            s["adjustment"]["low_prob"] = _none("no measurement and no inferred value")
        a = s["adjustment"]
        a["combined_default"] = round(a["low_prob"]["multiplier"] * a["ai_domain"]["multiplier"], 4)
    return {
        "form": "corrected odds = raw odds x low_prob.multiplier x ai_domain.multiplier (forecasts below 10%: odds "
                "~ probability). Each multiplier has its own slider; combined_default is the product of the defaults.",
        "shrinkage": "Measured log-ratios are pulled toward 0 (no correction): posterior mean = w x log(ratio), "
                     "w = tau^2 / (tau^2 + se^2), se from the ratio's 95%% interval (upper half only where the lower "
                     "bound is 0). tau^2 is estimated across all measured sources per component: "
                     "max(%g, mean(log(ratio)^2 - se^2)). No minimum event count." % TAU2_FLOOR,
        "tau_low_prob": round(math.sqrt(tau2_low), 4), "tau_ai_domain": round(math.sqrt(tau2_ai), 4),
        "n_measured_low_prob": sum(1 for m in low_m.values() if m),
        "n_measured_ai_domain": sum(1 for m in ai_m.values() if m),
        "inferred": "basis 'inferred' = no measurement for this source; the value and range are a labelled judgement "
                    "from the cited literature in data/calibration/literature.json, not a fit.",
        "llm_pool": pooled,
        "slider": "default = posterior mean (measured) or the inferred value; min/max = 95%% posterior interval or "
                  "the inferred range, clamped to [%g, %g]." % SLIDER_BOUNDS,
        "extrapolation": "All measured values come from questions resolving within days to about a year; applying "
                         "them to 10-year forecasts is an extrapolation.",
    }
