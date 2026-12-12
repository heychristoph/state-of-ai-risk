#!/usr/bin/env python3
"""Low-probability calibration of the Metaculus community prediction.

Run:  python3 -I scripts/calibration/analyze_metaculus.py
Reads data/calibration/metaculus.jsonl (from fetch_metaculus.py), writes
data/calibration/summary-metaculus.json. Reuses the statistics in analyze.py (same
directory) so the numbers are computed exactly as for the other platforms.
Stdlib only.
"""
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # -I drops the script directory from sys.path
import analyze as A  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
ROWS = os.path.join(ROOT, "data", "calibration", "metaculus.jsonl")
OUT = os.path.join(ROOT, "data", "calibration", "summary-metaculus.json")
OFFICIAL = os.path.join(ROOT, "data", "calibration", "metaculus-official-calibration-curve.json")
STATS = os.path.join(ROOT, "data", "calibration", "metaculus-fetch-stats.json")

HORIZONS = A.HORIZONS
CLOSE_H = ["close_1d", "close_1m", "close_6m", "close_1y", "close_2y"]
AI_TECH_CATS = {"Artificial Intelligence", "Technology", "Computing and Math"}
AI_ONLY_CATS = {"Artificial Intelligence"}


def low(rs, horizons):
    out = {}
    for h in horizons:
        ps = A.pairs(rs, h)
        out[h] = {"lt10": A.stat([x for x in ps if x[0] < 0.10]), "lt05": A.stat([x for x in ps if x[0] < 0.05]),
                  "lt02": A.stat([x for x in ps if x[0] < 0.02]), "all": A.stat(ps)}
    return out


def rec(rs, horizons):
    out = {}
    for h in horizons:
        ps = A.pairs(rs, h)
        out[h] = {"all": A.recal(ps), "lt10": A.recal([x for x in ps if x[0] < 0.10]),
                  "lt20": A.recal([x for x in ps if x[0] < 0.20])}
    return out


def main():
    rows, seen = [], set()
    for line in open(ROWS):
        r = json.loads(line)
        if r["id"] in seen or r.get("resolution") not in ("YES", "NO"):
            continue
        seen.add(r["id"])
        rows.append(r)
    ai = [r for r in rows if AI_TECH_CATS & set(r.get("categories") or [])]
    ai_only = [r for r in rows if AI_ONLY_CATS & set(r.get("categories") or [])]
    single = [r for r in rows if not r.get("is_group_subquestion")]
    # questions that did not resolve before their scheduled close: removes the
    # "resolved YES early" selection that the look-back-from-resolution horizon suffers from
    not_early = [r for r in rows if r["actual_resolve_time"] >= r["scheduled_close_time"]]
    # right-censoring check: keep only questions whose scheduled resolve date has passed, so
    # long-dated questions that are in the sample only because they resolved (YES) early drop out
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    sched_passed = [r for r in rows if (r.get("scheduled_resolve_time") or "9999") <= now_iso]
    surprises = []
    for r in rows:
        if r["resolution"] != "YES":
            continue
        lows = {h: r.get("p_" + h) for h in HORIZONS + CLOSE_H if r.get("p_" + h) is not None and r["p_" + h] < 0.05}
        if lows:
            surprises.append({"id": r["id"], "title": r["title"], "url": r["url"], "open_time": r["open_time"],
                              "actual_resolve_time": r["actual_resolve_time"],
                              "scheduled_close_time": r["scheduled_close_time"],
                              "is_group_subquestion": r.get("is_group_subquestion"),
                              "categories": r.get("categories"), "forecasts_below_5pct": lows})
    by_year = {}
    for r in rows:
        by_year[r["actual_resolve_time"][:4]] = by_year.get(r["actual_resolve_time"][:4], 0) + 1

    official = json.load(open(OFFICIAL)) if os.path.exists(OFFICIAL) else None
    fetch_stats = json.load(open(STATS)) if os.path.exists(STATS) else None

    method = (
        "Resolved binary Metaculus questions (YES/NO only; annulled/ambiguous excluded). The unauthenticated "
        "Metaculus API (2026-12) withholds resolutions and community-prediction history, so rows are joined from "
        "three public sources: (1) community prediction (CP) history from the raw Metaculus dump of Halawi et al. "
        "2024 (HF YuehHanChen/forecasting_raw; old-site recency-weighted median, day-resolution dates, history up "
        "to 2024-01-11); (2) resolution from that dump, or, for questions still open at the scrape, from Metaculus's "
        "public /api/metaculus_track_record/ list; (3) open/close/resolve times and categories from the public "
        "/api/posts/ endpoint. So the sample is questions created before ~2024-01, resolved 2015-2026. "
        "Horizon definition: p_<h> = last CP entry dated strictly before the calendar day of (actual resolve time "
        "minus h), h = 1d, 30d (1m), 182d (6m), 365d (1y), 730d (2y); null if that time is not after the question "
        "opened, if no CP existed yet, or (for questions unresolved at the scrape) if it is later than the last CP "
        "date in the dump. Forecasting stops at question close, so when resolution came long after close the value "
        "is the final (stale) CP. 'earliest' = CP 7 days after open, only for questions open >= 30 days. "
        "One forecast per question per horizon. Bins are [lo, hi) on the forecast; mean_pred is the mean forecast "
        "in the bin, obs the fraction resolved YES, ci_lo/ci_hi the Wilson 95% score interval (treats questions as "
        "independent; 32% of rows are sub-questions of question groups, e.g. one row per candidate in an election, "
        "whose outcomes are correlated, so intervals are somewhat too narrow; see extra.single_question_only). "
        "'lowprob' gives the same statistics for all forecasts below 10%, 5% and 2%. 'recal' is a logistic "
        "regression of outcome on logit(p), p clipped to [0.001, 0.999] (perfect calibration: intercept 0, slope 1), "
        "fitted on all forecasts ('all') and on forecasts below 20% / below 10%, with Wald standard errors; "
        "'fitted_at' is the fitted YES rate at the stated forecast. AI/tech subset ('ai_bins', 'ai_lowprob', "
        "'ai_recal'): Metaculus's own categories, question in any of " + ", ".join(sorted(AI_TECH_CATS)) +
        " (no keyword regex). extra.ai_only_* restricts to the Artificial Intelligence category alone.")

    notes = [
        "Data limitation: per-question CP history could not be fetched from Metaculus without an API token "
        "(resolution and aggregations are null in unauthenticated responses; /api/questions/<id>/, "
        "/api/aggregation_explorer/ and download-data return 401/403). The CP histories used are a third-party "
        "scrape from January 2024, so questions created after that are absent and the newer (post-2024) aggregation "
        "is not tested.",
        "Horizons are measured back from the ACTUAL resolution time. A question that resolves YES early (the event "
        "happens) is seen at a short horizon with whatever probability it had just before, while questions that "
        "resolve NO usually wait until the deadline; this conditions on the outcome and can bias observed YES rates "
        "at a given horizon in either direction. extra.close_horizon_* repeats the analysis with horizons measured "
        "back from the SCHEDULED close time (fixed in advance, no outcome conditioning), and "
        "extra.not_resolved_before_scheduled_close drops questions that resolved before scheduled close.",
        "The Metaculus community prediction formula changed over time (recency-weighted median of forecasts; the "
        "weighting was revised and the site was rebuilt in 2024). All CP values here are the old-site CP as "
        "displayed when scraped. In the early years forecasts were limited to 1%-99%, so the 0-1% bin is nearly "
        "empty by construction and cannot test calibration below 1%.",
        "Question selection: Metaculus questions are written by staff and users who choose what to ask; many are "
        "of the form 'will <dramatic thing> happen by <date>', with low base rates. Low-probability calibration "
        "here describes that question mix, with mostly short horizons (median well under 1 year), and need not "
        "transfer to 10-year catastrophe questions.",
        "Right-censoring: only resolved questions are in the sample. A long-dated question enters only if it "
        "resolved early, which for 'by <date>' questions usually means YES; this pushes observed YES rates UP, "
        "mainly at the 'earliest' horizon. extra.scheduled_resolve_date_passed keeps only questions whose scheduled "
        "resolve date has passed. extra.not_resolved_before_scheduled_close is the opposite extreme (it removes "
        "early YES resolutions, so it biases observed rates DOWN). extra.yes_resolutions_forecast_below_5pct lists "
        "every YES-resolved question that had a forecast below 5% at any horizon.",
        "Short-horizon results (1d, 1m) mostly show a known feature of the community median: it does not move all "
        "the way to 0/1 when the outcome is nearly settled, so recalibration slopes far above 1 there are not "
        "evidence about long-horizon forecasts. The 'earliest' horizon (7 days after open) is the closest analogue "
        "of a standing long-range forecast.",
        "Thin bins: read n and yes before reading obs. In particular the <1% and 1-2% bins at 6m/1y/2y horizons "
        "have a handful to a few dozen questions and 0-2 YES outcomes; they bound the rate only loosely.",
    ]
    if official and official.get("calibration_curve"):
        b = official["calibration_curve"][0]
        b1 = official["calibration_curve"][1]
        notes.append(
            "Independent check, not computed here: Metaculus's own published community-prediction calibration curve "
            "(/api/metaculus_track_record/, binary questions resolved in the last 5 years, forecasts weighted by time "
            "standing, fetched 2026-12-12) shows for its lowest bin %.1f%%-%.1f%%: mean forecast %.2f%%, resolved YES "
            "%.2f%% (their interval %.2f%%-%.2f%%); next bin %.1f%%-%.1f%%: mean forecast %.2f%%, YES %.2f%% "
            "(%.2f%%-%.2f%%). Metaculus does not publish the bin counts. Saved in "
            "data/calibration/metaculus-official-calibration-curve.json." % (
                100 * b["bin_lower"], 100 * b["bin_upper"], 100 * b["perfect_calibration"],
                100 * b["average_resolution"], 100 * b["lower_confidence_interval"],
                100 * b["upper_confidence_interval"],
                100 * b1["bin_lower"], 100 * b1["bin_upper"], 100 * b1["perfect_calibration"],
                100 * b1["average_resolution"], 100 * b1["lower_confidence_interval"],
                100 * b1["upper_confidence_interval"]))

    out = {
        "platform": "Metaculus",
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "n_questions": len(rows),
        "n_ai_questions": len(ai),
        "method": method,
        "bins": A.bins(rows, HORIZONS),
        "ai_bins": A.bins(ai, HORIZONS),
        "lowprob": low(rows, HORIZONS),
        "recal": rec(rows, HORIZONS),
        "ai_lowprob": low(ai, HORIZONS),
        "ai_recal": rec(ai, HORIZONS),
        "notes": notes,
        "extra": {
            "n_yes": sum(r["resolution"] == "YES" for r in rows),
            "n_group_subquestions": len(rows) - len(single),
            "n_resolved_before_scheduled_close": len(rows) - len(not_early),
            "n_by_resolve_year": dict(sorted(by_year.items())),
            "fetch_stats": fetch_stats,
            "ai_only_n_questions": len(ai_only),
            "ai_only_bins": A.bins(ai_only, HORIZONS),
            "ai_only_lowprob": low(ai_only, HORIZONS),
            "close_horizon_bins": A.bins(rows, CLOSE_H),
            "close_horizon_lowprob": low(rows, CLOSE_H),
            "close_horizon_recal": rec(rows, CLOSE_H),
            "single_question_only": {"n_questions": len(single), "bins": A.bins(single, HORIZONS),
                                     "lowprob": low(single, HORIZONS), "recal": rec(single, HORIZONS)},
            "not_resolved_before_scheduled_close": {"n_questions": len(not_early),
                                                    "lowprob": low(not_early, HORIZONS),
                                                    "recal": rec(not_early, HORIZONS)},
            "scheduled_resolve_date_passed": {"n_questions": len(sched_passed),
                                              "lowprob": low(sched_passed, HORIZONS),
                                              "recal": rec(sched_passed, HORIZONS)},
            "yes_resolutions_forecast_below_5pct": surprises,
            "official_metaculus_calibration_curve": official,
        },
    }
    json.dump(out, open(OUT, "w"), indent=1)

    def show_bins(name, bb):
        print(f"\n{name}  horizon   bin            n    yes  mean_pred  obs     95% CI")
        for b in bb:
            if b["hi"] <= 0.10 and b["n"]:
                print(f"     {b['horizon']:9} {b['lo']:.2f}-{b['hi']:.2f} {b['n']:7} {b['yes']:5}  {b['mean_pred']:.4f}   "
                      f"{b['obs']:.4f}  [{b['ci_lo']:.4f}, {b['ci_hi']:.4f}]")

    def show_low(name, lp, rc, hs):
        print(f"\n{name}: aggregates and recalibration")
        for h in hs:
            for k in ("lt10", "lt05", "lt02"):
                s = lp[h][k]
                if s["n"]:
                    print(f"  {h:9} {k} n={s['n']} yes={s['yes']} mean_pred={s['mean_pred']:.4f} obs={s['obs']:.4f} "
                          f"[{s['ci_lo']:.4f},{s['ci_hi']:.4f}]")
            if rc:
                for k in ("all", "lt20", "lt10"):
                    r = rc[h][k]
                    if r["slope"] is not None:
                        print(f"            recal[{k}] n={r['n']} yes={r['yes']} slope={r['slope']}±{r['slope_se']} "
                              f"intercept={r['intercept']}±{r['intercept_se']} fitted={r['fitted_at']}")
                    else:
                        print(f"            recal[{k}] n={r['n']} yes={r['yes']} not fitted ({r.get('note')})")

    e = out["extra"]
    print(f"Metaculus: {len(rows)} questions, {e['n_yes']} YES; AI/tech {len(ai)}; AI-only {len(ai_only)}; "
          f"group sub-questions {e['n_group_subquestions']}; resolved before sched close "
          f"{e['n_resolved_before_scheduled_close']}")
    show_bins("ALL", out["bins"])
    show_low("ALL", out["lowprob"], out["recal"], HORIZONS)
    show_bins("AI/TECH", out["ai_bins"])
    show_low("AI/TECH", out["ai_lowprob"], out["ai_recal"], HORIZONS)
    show_bins("AI-ONLY", e["ai_only_bins"])
    show_low("AI-ONLY", e["ai_only_lowprob"], None, HORIZONS)
    show_bins("CLOSE-HORIZON", e["close_horizon_bins"])
    show_low("CLOSE-HORIZON", e["close_horizon_lowprob"], e["close_horizon_recal"], CLOSE_H)
    show_low("SINGLE-QUESTION-ONLY", e["single_question_only"]["lowprob"], e["single_question_only"]["recal"], HORIZONS)
    show_low("NOT-RESOLVED-EARLY", e["not_resolved_before_scheduled_close"]["lowprob"],
             e["not_resolved_before_scheduled_close"]["recal"], HORIZONS)
    show_low("SCHEDULED-RESOLVE-DATE-PASSED", e["scheduled_resolve_date_passed"]["lowprob"],
             e["scheduled_resolve_date_passed"]["recal"], HORIZONS)
    print(f"\nYES resolutions with some forecast below 5% ({len(surprises)}):")
    for x in surprises:
        print("  ", x["id"], x["title"][:90], x["forecasts_below_5pct"], x["actual_resolve_time"][:10])
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
