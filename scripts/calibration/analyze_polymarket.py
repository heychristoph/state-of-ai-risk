"""Polymarket calibration summary. Reuses the generic analyzer (analyze.py) for the main tables and adds
Polymarket-specific robustness cuts, because many markets belong to one multi-outcome event and are not independent.

Variants (each has bins <=10%, lowprob, recal):
  all            every market
  excl_neg_risk  drop markets flagged negRisk (mutually exclusive multi-outcome events, "who will win X")
  single_market  drop negRisk and keep only events that contribute exactly one market to this dataset
  one_per_event  one market per event, chosen by smallest sha256(market id) (deterministic, outcome-blind)
  closed_ref     all markets, horizons measured back from closedTime (pc_ columns) instead of min(closedTime, endDate)
Also: event-cluster bootstrap 95% CI (2000 resamples of events) for the <10%, <5%, <2% aggregates.

Usage: python3 -I scripts/calibration/analyze_polymarket.py
"""
import collections, datetime, hashlib, importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("analyze", os.path.join(HERE, "analyze.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
ROWS = os.path.join(HERE, "../../data/calibration/polymarket.jsonl")
OUT = os.path.join(HERE, "../../data/calibration/summary-polymarket.json")
H = A.HORIZONS
CUTS = {"lt10": 0.10, "lt05": 0.05, "lt02": 0.02}

def load():
    seen, rows = set(), []
    for l in open(ROWS):
        try: r = json.loads(l)
        except ValueError: continue
        if r["id"] in seen or A.outcome(r) is None: continue
        seen.add(r["id"]); rows.append(r)
    return rows

def low(rs):
    out = {}
    for h in H:
        ps = A.pairs(rs, h)
        out[h] = {k: A.stat([x for x in ps if x[0] < c]) for k, c in CUTS.items()}
        out[h]["all"] = A.stat(ps)
    return out

def safe_recal(ps):
    try:
        return A.recal(ps)
    except (OverflowError, ZeroDivisionError, ValueError):
        return {"n": len(ps), "yes": sum(y for _, y in ps), "slope": None, "intercept": None, "slope_se": None,
                "intercept_se": None, "note": "fit did not converge"}

def rec(rs):
    out = {}
    for h in H:
        ps = A.pairs(rs, h)
        out[h] = {"all": safe_recal(ps), "lt10": safe_recal([x for x in ps if x[0] < 0.10]),
                  "lt20": safe_recal([x for x in ps if x[0] < 0.20])}
    return out

def bins_ev(rows):
    """Generic bins plus the number of distinct events in each bin."""
    out = A.bins(rows, H)
    for b in out:
        evs = set()
        for r in rows:
            p = r.get("p_" + b["horizon"])
            if p is not None and b["lo"] <= p < b["hi"]: evs.add(r.get("event_id") or "m" + r["id"])
        b["n_events"] = len(evs)
    return out

def cluster_boot(rows, B=2000, seed=1):
    """Event-cluster bootstrap of (obs - mean_pred) and obs for forecasts below each cut."""
    rng = random.Random(seed); out = {}
    for h in H:
        out[h] = {}
        for k, c in CUTS.items():
            ev = collections.defaultdict(lambda: [0, 0, 0.0])
            for r in rows:
                p = r.get("p_" + h)
                if p is None or p >= c: continue
                e = ev[r.get("event_id") or "m" + r["id"]]
                e[0] += 1; e[1] += A.outcome(r); e[2] += p
            cl = list(ev.values()); n = sum(e[0] for e in cl)
            if len(cl) < 20:
                out[h][k] = {"n": n, "n_events": len(cl), "note": "fewer than 20 events; no bootstrap"}; continue
            obs, gap = [], []
            for _ in range(B):
                nn = kk = 0; pp = 0.0
                for _ in range(len(cl)):
                    e = cl[rng.randrange(len(cl))]; nn += e[0]; kk += e[1]; pp += e[2]
                obs.append(kk / nn); gap.append(kk / nn - pp / nn)
            obs.sort(); gap.sort()
            q = lambda a, f: A.rnd(a[int(f * (B - 1))])
            out[h][k] = {"n": n, "n_events": len(cl), "obs": A.rnd(sum(e[1] for e in cl) / n),
                         "mean_pred": A.rnd(sum(e[2] for e in cl) / n),
                         "obs_ci_lo": q(obs, .025), "obs_ci_hi": q(obs, .975),
                         "obs_minus_pred_ci_lo": q(gap, .025), "obs_minus_pred_ci_hi": q(gap, .975)}
    return out

def variant(rs):
    return {"n_questions": len(rs), "n_events": len({r.get("event_id") or "m" + r["id"] for r in rs}),
            "bins_le10": [b for b in bins_ev(rs) if b["hi"] <= 0.10], "lowprob": low(rs), "recal": rec(rs),
            "cluster_bootstrap": cluster_boot(rs)}

def main():
    rows = load()
    ai = [r for r in rows if A.AI_RE.search((r.get("question") or "") + " | " + (r.get("event_title") or ""))]
    ecount = collections.Counter(r.get("event_id") for r in rows if r.get("event_id"))
    nonneg = [r for r in rows if not r.get("neg_risk")]
    single = [r for r in nonneg if not r.get("event_id") or ecount[r["event_id"]] == 1]
    best = {}
    for r in rows:
        e = r.get("event_id") or "m" + r["id"]
        hsh = hashlib.sha256(r["id"].encode()).hexdigest()
        if e not in best or hsh < best[e][0]: best[e] = (hsh, r)
    one = [v[1] for v in best.values()]
    closed = [dict(r, **{"p_" + h: r.get("pc_" + h) for h in H if h != "earliest"}) for r in rows]
    life = sorted((r["closed"] - r["start"]) / 86400 for r in rows)
    vols = sorted(r["volume"] for r in rows)
    yrs = collections.Counter(datetime.datetime.fromtimestamp(r["closed"], datetime.timezone.utc).year for r in rows)
    method = (
        "Polymarket markets from gamma-api /markets/keyset: closed, outcomes exactly [Yes, No], lifetime volume >= "
        "$10,000, endDate between 2020-01 and 2031-12, and (for endDate from 2022 on) startDate at least 30 days "
        "before the end of the endDate month. That covers every market scheduled to run >= 30 days plus part of the "
        "shorter ones; most short-lived markets (sports, intraday crypto) were NOT fetched. Resolution from final outcomePrices (YES if >= 0.99, NO if <= 0.01; "
        "anything else, and markets whose umaResolutionStatus is present and not 'resolved', excluded). Prices: YES "
        "token series from data-api /v2/prices-history?interval=max (12-hour buckets); the forecast at a horizon is "
        "the last bucket at or before reference_time - horizon, where reference_time = min(closedTime, endDate) and "
        "horizons are 1d, 1m=30d, 6m=182d, 1y=365d, 2y=730d; a horizon is used only if the market started at least "
        "horizon + 7 days before reference_time and the price series already existed then. 'earliest' = price 7 days "
        "after market start, for markets that lived >= 30 days. " )
    base = {"platform": "Polymarket",
            "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "n_questions": len(rows), "n_ai_questions": len(ai),
            "n_events": len(best), "n_neg_risk": len(rows) - len(nonneg),
            "n_with_no_price_history": sum(1 for r in rows if not r.get("n_points")),
            "closed_year_counts": dict(sorted(yrs.items())),
            "lifetime_days_quartiles": [round(life[int(len(life) * q)], 1) for q in (.25, .5, .75)] if life else None,
            "volume_usd_quartiles": [round(vols[int(len(vols) * q)]) for q in (.25, .5, .75)] if vols else None,
            "method": None,
            "bins": bins_ev(rows), "ai_bins": bins_ev(ai), "lowprob": low(rows), "recal": rec(rows),
            "ai_lowprob": low(ai), "ai_recal": rec(ai),
            "cluster_bootstrap": cluster_boot(rows),
            "variants": {"excl_neg_risk": variant(nonneg), "single_market": variant(single),
                         "one_per_event": variant(one), "closed_ref": variant(closed)},
            "notes": []}
    base["method"] = method + (
        "One forecast per market per horizon. Bins are [lo, hi) on the forecast; mean_pred = mean forecast, obs = "
        "fraction resolved YES, ci_lo/ci_hi = Wilson 95% interval treating markets as independent (too narrow: "
        "markets within one event are correlated; n_events gives the number of distinct events in the bin, and "
        "'cluster_bootstrap' gives event-cluster bootstrap intervals for the <10%/<5%/<2% aggregates). 'lowprob' "
        "holds the same statistics for all forecasts below 10% (lt10), 5% (lt05), 2% (lt02). 'recal' is a logistic "
        "regression of outcome on logit(p), p clipped to [0.001, 0.999] (perfect: intercept 0, slope 1), on all "
        "forecasts and on those below 20% / 10%, Wald SEs (also assume independence). AI/tech subset: question or "
        "event title matches, case-insensitively, " + A.AI_REGEX + " . 'variants' repeats the low-probability "
        "tables for: excl_neg_risk (markets not flagged negRisk), single_market (not negRisk and the only market of "
        "its event in this dataset), one_per_event (one market per event, chosen by smallest sha256 of market id), "
        "closed_ref (horizons measured back from closedTime instead of min(closedTime, endDate)).")
    base["notes"] = [
        "The fetch targets markets scheduled to run >= 30 days (start >= 30 days before the end of the endDate month); the 1d horizon therefore covers only this subset, not the short-lived sports/crypto markets that make up most of Polymarket.",
        "2y horizon: no market has a price 730 days before its reference time, so all 2y bins are empty. 1y horizon: 247 markets in total, 89 below 10%; too thin for bin-level conclusions.",
        "'earliest' mixes horizons from about 3 weeks to over a year.",
        "Illiquid markets show 12-hour bucket prices near 0.5 that look like midpoints of an empty book; this affects middle bins more than low bins.",
        "94% of markets closed in 2025-2026 and 69% are negRisk; results describe recent Polymarket.",
        "Markets with no endDate are not reachable through the date-window listing and are missing.",
        "Price history exists only from late 2022 (CLOB era); older AMM markets have no series, so 2y forecasts are rare.",
        "Prices are 12-hour bucket values from the public API; whether a bucket is a last trade or a midpoint is not documented. Polymarket's minimum tick is 0.01 (0.001 near the extremes), so forecasts below 1% are tick-limited.",
        "The 1d horizon is contaminated: the outcome is often publicly known before endDate/closedTime, so 1d prices are near 0 or 1 for that reason.",
        "A YES price on a long-dated longshot includes the cost of capital for NO buyers (no interest on most markets), which pushes longshot prices above the true probability; the data cannot separate this from belief bias.",
        "Markets in one event (date ladders, strike ladders, candidate lists) resolve together; Wilson intervals overstate precision. Use the cluster_bootstrap and one_per_event variants.",
        "AI subset regex matches 'AI', 'Gemini', 'Claude', 'Grok', etc.; it includes model-leaderboard and company markets, and a few false positives are possible.",
    ]
    json.dump(base, open(OUT, "w"), indent=1)
    pr = lambda *a: print(*a)
    pr(f"n={len(rows)} events={len(best)} negrisk={len(rows)-len(nonneg)} ai={len(ai)} single={len(single)} nohist={base['n_with_no_price_history']}")
    pr("years", base["closed_year_counts"], "life q", base["lifetime_days_quartiles"], "vol q", base["volume_usd_quartiles"])
    def show(name, bb, lp, rc, cb=None):
        pr(f"\n== {name}")
        for b in bb:
            if b["hi"] <= 0.10 and b["n"]:
                pr(f"  {b['horizon']:8} {b['lo']:.2f}-{b['hi']:.2f} n={b['n']:6} ev={b.get('n_events','')!s:5} yes={b['yes']:5} pred={b['mean_pred']:.4f} obs={b['obs']:.4f} [{b['ci_lo']:.4f},{b['ci_hi']:.4f}]")
        for h in H:
            for k in ("lt10", "lt02"):
                s = lp[h][k]
                if s["n"]:
                    c = cb[h][k] if cb else {}
                    pr(f"  {h:8} {k} n={s['n']} yes={s['yes']} pred={s['mean_pred']:.4f} obs={s['obs']:.4f} wilson[{s['ci_lo']:.4f},{s['ci_hi']:.4f}] ev={c.get('n_events')} boot_obs[{c.get('obs_ci_lo')},{c.get('obs_ci_hi')}] gap[{c.get('obs_minus_pred_ci_lo')},{c.get('obs_minus_pred_ci_hi')}]")
            for k in ("all", "lt20", "lt10"):
                r = rc[h][k]
                if r.get("slope") is not None:
                    pr(f"           recal[{k}] n={r['n']} yes={r['yes']} slope={r['slope']}±{r['slope_se']} int={r['intercept']}±{r['intercept_se']} fitted={r['fitted_at']}")
    show("ALL", base["bins"], base["lowprob"], base["recal"], base["cluster_bootstrap"])
    show("AI", base["ai_bins"], base["ai_lowprob"], base["ai_recal"])
    for k, v in base["variants"].items():
        pr(f"\n{k}: n={v['n_questions']} events={v['n_events']}")
        show(k, v["bins_le10"], v["lowprob"], v["recal"], v["cluster_bootstrap"])

if __name__ == "__main__":
    main()
