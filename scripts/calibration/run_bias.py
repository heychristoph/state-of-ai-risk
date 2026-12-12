#!/usr/bin/env python3
"""Repeatable bias analysis: one command that rebuilds data/calibration/bias.json and the charts.

Usage:
  python3 -I scripts/calibration/run_bias.py                      # reuse cached rows
  python3 -I scripts/calibration/run_bias.py --fetch              # top up rows with the fetchers first (resumable)
  python3 -I scripts/calibration/run_bias.py --fetch --refresh-lists   # also re-list markets, to pick up new resolutions
  python3 -I scripts/calibration/run_bias.py --sources manifold,metaculus,polymarket

Per platform (Manifold, Metaculus, Polymarket) it measures
  1. low-probability bias: fixed bins, Wilson 95% intervals, observed/predicted ratio below 10% and below 2%;
  2. the correction: one linear-in-log-odds recalibration per source on all resolved questions, shrunk toward
     no correction across sources and applied only where it predicts better on held-out questions;
  3. a recalibration curve logit(corrected) = a + b * logit(raw) at the platform's primary horizon, emitted as a
     "correction" only when the rule in CORRECTION_RULE is met.
Sources without question-level data (AIRO, FutureSearch, XPT, LEAP, ...) come from the cited, hand-maintained
data/calibration/literature.json in the same schema, and pass through the same rule.

Outputs: data/calibration/bias.json, data/calibration/charts/*.svg (+ .png when a rasterizer is installed).
Deterministic: rows are de-duplicated and sorted by id, bootstraps use fixed seeds; only run_date changes between
runs on the same rows. Stdlib only.
"""
import argparse, collections, datetime, json, math, os, random, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # -I drops the script directory from sys.path
sys.dont_write_bytecode = True
import analyze as A  # noqa: E402  shared: EDGES, AI_REGEX, wilson(), clip range
import bias_charts  # noqa: E402
import adjust  # noqa: E402  shrinkage + inferred multipliers (the slider values)

ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "data", "calibration")
OUT = os.path.join(DATA, "bias.json")
LITERATURE = os.path.join(DATA, "literature.json")
CHARTS = os.path.join(DATA, "charts")

EDGES = A.EDGES                      # 0, .01, .02, .05, .10, .20, .40, .60, .80, .90, .95, .98, .99, 1.0001
AI_REGEX = A.AI_REGEX                # the ONE keyword rule, defined in analyze.py and reused everywhere
AI_CATEGORY = "Artificial Intelligence"
POINTS = [0.002, 0.005, 0.01, 0.02, 0.05, 0.08]
FIT_BELOW = 0.20                     # correction curve is fitted on forecasts below this
MIN_EVENTS = 30                      # YES outcomes needed below 10% before a correction is emitted
BOOT_B = 2000
BOOT_SEED = 20261212
KNOTS = [0.001, 0.02, 0.1, 0.3, 0.6, 0.9, 0.98, 0.999]  # anchor forecasts of the correction curves
Z = A.Z

CORRECTION_RULE = (
    "A correction is emitted for a source only if, at its primary horizon, (1) the 95%% interval on "
    "observed/predicted for all forecasts below 10%% excludes 1, (2) at least %d of those forecasts resolved YES, and "
    "(3) the logistic curve fitted on forecasts below %d%% converged with a positive slope. Where a platform has a "
    "second primary horizon, it must meet (1) and (2) too and agree in direction. Otherwise correction is null with "
    "reason 'insufficient data'. (4) The primary horizon must not carry a known sample-selection effect that "
    "pushes the same way as the measured bias (Polymarket's 'earliest' reading does: it drops markets that resolved "
    "within 30 days, which are mostly YES). The interval in (1) is an event-cluster bootstrap where the platform groups "
    "questions into events (Polymarket events, Metaculus question groups), else the Wilson interval on the observed "
    "rate divided by the mean forecast. Literature sources have no question-level rows, so no curve can be fitted "
    "and their correction is always null." % (MIN_EVENTS, round(FIT_BELOW * 100)))
EXTRAPOLATION = (
    "The curve is fitted on forecasts that resolved within days to about a year (the questions' own horizons). "
    "Applying it to 10-year forecasts is an extrapolation: nothing in this data tests calibration at 10 years.")

PLATFORMS = {
    "manifold": {
        "label": "Manifold", "record": "Record: Manifold's own resolved markets.", "rows": "manifold-c7d.jsonl", "text": ["question"], "cluster": None,
        "horizons": ["1d", "1m", "6m", "1y", "2y", "earliest", "c7d"], "primary": "c7d", "secondary": None,
        "fetch": ["fetch_manifold.py", "fetch_manifold_c7d.py"],
        "lists": ["manifold-markets.jsonl"],
        "primary_reason": (
            "c7d = the market price 7 days after creation, for every market still open then. It is the only horizon "
            "fixed in advance for all markets. 1d/1m/6m/1y/2y are measured back from the resolution time, which "
            "depends on the outcome ('by date D' markets resolve YES early and NO at D), and 'earliest' drops "
            "markets that resolved between day 7 and day 30. c7d is also the reading furthest from resolution, so "
            "the closest available analogue of a standing long-range forecast."),
        "citations": [{"title": "Manifold public API, resolved binary markets with 15+ traders",
                       "url": "https://docs.manifold.markets/api"}],
        "caveats": [
            "Play money. Holding a 1-2% market at its true value ties up mana for a small return, so a floor of "
            "roughly 1-3% on long-dated prices is expected for structural reasons.",
            "Creators resolve their own markets; joke, personal and self-referential markets are included. The only "
            "quality filter is 15+ traders. Sweepcash markets are left out, and so are markets that closed before day 7.",
            "Markets are treated as independent (no event grouping is available), so intervals are too narrow by an "
            "unknown factor.",
            "Only markets already resolved are in the sample; long-dated markets that are present tend to be ones "
            "that resolved early, which for 'by date' questions means YES. This inflates observed YES rates somewhat.",
        ]},
    "metaculus": {
        "label": "Metaculus", "record": "Record: Metaculus community forecasts on its own resolved questions.", "rows": "metaculus.jsonl", "text": ["title"], "cluster": "post_id",
        "horizons": ["1d", "1m", "6m", "1y", "2y", "earliest"], "primary": "earliest", "secondary": None,
        "fetch": ["fetch_metaculus.py"],
        "lists": [os.path.join(".cache-metaculus", "metaculus_track_record.json")],
        "primary_reason": (
            "earliest = the community prediction 7 days after the question opened (questions open 30+ days). The "
            "other horizons are measured back from the actual resolution time, which depends on the outcome, and at "
            "1d/1m mostly show that the community median does not move all the way to 0 or 1 once the outcome is "
            "nearly settled. 'earliest' is the reading furthest from resolution."),
        "citations": [
            {"title": "Halawi et al. 2024 raw Metaculus dump (community prediction history to 2024-01)",
             "url": "https://huggingface.co/datasets/YuehHanChen/forecasting_raw"},
            {"title": "Metaculus track record (resolutions, official calibration curve)",
             "url": "https://www.metaculus.com/questions/track-record/"}],
        "caveats": [
            "Community-prediction history is a third-party scrape that ends 2024-01; questions created later are "
            "absent and the post-2024 aggregation is not tested.",
            "In the early years forecasts were limited to 1%-99%, so calibration below 1% cannot be tested.",
            "'earliest' requires the question to have been open 30+ days, and only resolved questions are included; "
            "long-dated questions enter only if they resolved early (usually YES), which pushes observed rates up.",
            "About a third of rows are sub-questions of question groups; the interval used for the rule resamples "
            "whole groups.",
        ]},
    "polymarket": {
        "label": "Polymarket", "record": "Record: Polymarket's own resolved markets.", "rows": "polymarket.jsonl", "text": ["question", "event_title"],
        "cluster": "event_id",
        "horizons": ["1d", "1m", "6m", "1y", "2y", "earliest"], "primary": "earliest", "secondary": "6m",
        "fetch": ["fetch_polymarket.py"],
        "selection": {"pushes": "over", "why": (
            "'earliest' exists only for markets that lived 30+ days, so markets that resolved between day 7 and day "
            "30 (mostly YES: the event happened early) are missing. That lowers the observed YES rate and makes "
            "forecasts look too high. The cached rows hold no day-7 price for those markets, so the size of the "
            "effect on Polymarket is not measured.")},
        "lists": ["polymarket-windows-done.txt"],
        "primary_reason": (
            "Two horizons are used. earliest = the price 7 days after the market started (markets that lived 30+ "
            "days): fixed in advance, but a mix of horizons from about 3 weeks to over a year. 6m = the price 182 "
            "days before min(close, scheduled end): the longest fixed look-back with enough data (1y has under 100 "
            "forecasts below 10%, 2y none), but measured back from a time that can depend on the outcome. The curve "
            "is fitted on 'earliest'; a correction is emitted only if both horizons meet the rule and agree. The 1d "
            "and 1m horizons are excluded because outcomes are often publicly known by then."),
        "citations": [{"title": "Polymarket gamma-api markets and price history",
                       "url": "https://docs.polymarket.com/"}],
        "caveats": [
            "Only markets with $10,000+ volume that were scheduled to run 30+ days; short sports and crypto markets "
            "are not in the sample. 94% of markets closed in 2025-2026.",
            "Markets in one event (candidate lists, date and strike ladders) resolve together; the interval used "
            "for the rule and the fit's standard errors resample or cluster on events.",
            "A YES price on a long-dated longshot includes the cost of capital for NO buyers, which pushes longshot "
            "prices above the true probability; the data cannot separate this from belief.",
            "Minimum tick is 1 cent (0.1 cent near the extremes), so forecasts below 1% are tick-limited.",
            "Polymarket is not one of the site's pooled sources; it is here as a real-money comparison.",
        ]},
    "futuresearch": {
        "label": "FutureSearch (published benchmark forecaster)", "record": "Record: FutureSearch's published benchmark forecaster (BTF-3), not the public agent we ran, which has no published record.", "rows": "futuresearch.jsonl", "text": ["question"], "cluster": None,
        "horizons": ["btf"], "primary": "btf", "secondary": None,
        "fetch": ["fetch_futuresearch.py"], "lists": [],
        "primary_reason": (
            "btf = FutureSearch's SOTA forecast on its BTF-3 past-casting benchmark, made up to 54 days before the "
            "expected resolution date, 31 at the median. One forecast per question; there is no other horizon."),
        "citations": [{"title": "BTF-3 dataset (per-question forecasts and resolutions)",
                       "url": "https://huggingface.co/datasets/futuresearch-ai/BTF-3"},
                      {"title": "FutureSearch evals", "url": "https://evals.futuresearch.ai/"}],
        "caveats": [
            "Not our run: our vote came from FutureSearch's public agent at high effort, which does not name its "
            "model. This record is FutureSearch's published SOTA forecaster on BTF-3. FutureSearch does not publish "
            "a resolved record for the public agent, so we cannot check that the two match.",
            "Self-reported: FutureSearch's own forecaster on FutureSearch's own question set.",
            "Past-casting: forecasts are made with a date cut-off on retrieved pages; leakage from later pages "
            "cannot be ruled out from the data.",
            "Expected resolution is 0 to 54 days after the forecast date, median 31.",
            "Yes/no questions without a forecast from this system (89 of 1,471) are left out.",
        ]},
    "prophet-arena-ask": {
        "label": "Prophet Arena (Gemini 4 Argon)", "record": "Record: Gemini 4 Argon's forecasts on Prophet Arena's benchmark, the model our Ask run used. The Ask run itself is not scored.", "rows": "prophetarena-ask.jsonl",
        "agents": ["platform/gemini-4-argon"],
        "text": ["event_title"], "cluster": "event_id",
        "horizons": ["first"], "primary": "first", "secondary": None,
        "fetch": ["fetch_prophetarena.py", "rows_prophetarena.py"], "lists": [],
        "primary_reason": (
            "first = Gemini 4 Argon's first forecast on each event (the longest horizon available), one row per "
            "resolved yes/no outcome. Our Prophet Arena vote was produced by the Ask tool running Gemini 4 Argon, "
            "so only that model's benchmark record is used."),
        "citations": [{"title": "Prophet Arena Ask", "url": "https://www.prophetarena.co/ask"},
                      {"title": "Prophet Arena leaderboard", "url": "https://www.prophetarena.co/leaderboard/forecast"},
                      {"title": "Prophet Arena paper (arXiv 2510.17638)", "url": "https://arxiv.org/abs/2510.17638"}],
        "caveats": [
            "Ask runs themselves are not scored. This is Gemini 4 Argon's record on the Prophet Arena benchmark "
            "(the fixed-pipeline entry, platform/gemini-4-argon), the same model our Ask run used, not the Ask run itself.",
            "Each row is one outcome of an event, about nine per event. Outcomes of one event resolve together: "
            "intervals and fits cluster on the event.",
            "The agentic benchmark entry (platform/oc-gemini-4-argon) is not used, although the Ask run did searches.",
            "Events are Kalshi/Polymarket markets resolving in days to about 3 months; many are sports.",
        ]},
}


# ---------- small numerics ----------

def rnd(x, k=6):
    return None if x is None else round(x, k)


def logit(p):
    p = min(max(p, A.CLIP[0]), A.CLIP[1])
    return math.log(p / (1 - p))


def expit(x):
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    e = math.exp(x)
    return e / (1 + e)


def inv(m):
    """Gauss-Jordan inverse of a small square matrix; None if singular."""
    n = len(m)
    a = [list(r) + [1.0 if i == j else 0.0 for j in range(n)] for i, r in enumerate(m)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[piv][c]) < 1e-12:
            return None
        a[c], a[piv] = a[piv], a[c]
        d = a[c][c]
        a[c] = [v / d for v in a[c]]
        for r in range(n):
            if r != c and a[r][c]:
                f = a[r][c]
                a[r] = [v - f * w for v, w in zip(a[r], a[c])]
    return [r[n:] for r in a]


def matmul(a, b):
    return [[sum(x * y for x, y in zip(r, c)) for c in zip(*b)] for r in a]


def p_two_sided(z):
    return math.erfc(abs(z) / math.sqrt(2))


def sig(x, k=3):
    return None if x is None else float("%.*g" % (k, x))


def logistic(X, y, clusters, offset=None, ridge_sd=None):
    """Logistic regression by Newton-Raphson with cluster-robust (sandwich) covariance.
    clusters: one key per row; rows sharing a key are treated as one unit. Returns (beta, cov) or (None, reason).
    offset: fixed term added to each row's linear predictor. ridge_sd: Normal(0, sd^2) prior on every coefficient (or a list, one sd per coefficient)."""
    k = len(X[0])
    beta = [0.0] * k
    off = offset or [0.0] * len(X)
    sds = ridge_sd if isinstance(ridge_sd, (list, tuple)) else [ridge_sd] * k
    pen = [1.0 / sd ** 2 if sd else 0.0 for sd in sds]
    for _ in range(60):
        g = [-pn * b for pn, b in zip(pen, beta)]
        H = [[pen[i] if i == j else 0.0 for j in range(k)] for i in range(k)]
        for x, yi, o in zip(X, y, off):
            m = expit(o + sum(b * v for b, v in zip(beta, x)))
            w = m * (1 - m)
            for i in range(k):
                g[i] += (yi - m) * x[i]
                for j in range(i, k):
                    H[i][j] += w * x[i] * x[j]
        for i in range(k):
            for j in range(i):
                H[i][j] = H[j][i]
        Hi = inv(H)
        if Hi is None:
            return None, "singular"
        step = [sum(Hi[i][j] * g[j] for j in range(k)) for i in range(k)]
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(b) for b in beta) > 50:
            return None, "did not converge (separation)"
        if sum(abs(s) for s in step) < 1e-10:
            break
    else:
        return None, "did not converge"
    score = collections.defaultdict(lambda: [0.0] * k)
    for x, yi, c, o in zip(X, y, clusters, off):
        m = expit(o + sum(b * v for b, v in zip(beta, x)))
        s = score[c]
        for i in range(k):
            s[i] += (yi - m) * x[i]
    G = len(score)
    meat = [[0.0] * k for _ in range(k)]
    for s in score.values():
        for i in range(k):
            for j in range(k):
                meat[i][j] += s[i] * s[j]
    f = G / (G - 1) if G > 1 else 1.0
    cov = [[v * f for v in r] for r in matmul(matmul(Hi, meat), Hi)]
    return beta, cov


# ---------- rows ----------

def load(cfg):
    """De-duplicated resolved rows, sorted by id (as text) so every later step is order-independent."""
    path = os.path.join(DATA, cfg["rows"])
    seen, rows = set(), []
    if not os.path.exists(path) and os.path.exists(path + ".gz"):
        import gzip
        fh = gzip.open(path + ".gz", "rt")
    else:
        fh = open(path)
    for line in fh:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue  # a truncated last line from an interrupted fetch
        if r.get("id") in seen or A.outcome(r) is None:
            continue
        if cfg.get("agents") and r.get("agent") not in cfg["agents"]:
            continue  # keep only the model that produced our vote
        seen.add(r["id"])
        rows.append(r)
    rows.sort(key=lambda r: str(r["id"]))
    return rows


def classify(r, cfg):
    """The one shared AI rule. Returns '' (not AI) or how it matched: 'category', 'regex' or 'category+regex'."""
    cat = AI_CATEGORY in (r.get("categories") or [])
    kw = bool(A.AI_RE.search(" | ".join(r.get(f) or "" for f in cfg["text"])))
    return "category+regex" if cat and kw else "category" if cat else "regex" if kw else ""


def cluster_key(r, cfg):
    c = r.get(cfg["cluster"]) if cfg["cluster"] else None
    return "c%s" % c if c is not None else "q%s" % r["id"]


def obs_at(rows, h):
    """[(p, y, row)] for rows with a forecast at horizon h."""
    out = []
    for r in rows:
        p = r.get("p_" + h)
        if p is None or not (0 <= p <= 1):
            continue
        out.append((float(p), A.outcome(r), r))
    return out


# ---------- statistics ----------

def block(ps):
    """n, yes, mean_pred, obs, Wilson CI and observed/predicted ratio for a list of (p, y, ...)."""
    n = len(ps)
    k = sum(x[1] for x in ps)
    lo, hi = A.wilson(k, n)
    mp = sum(x[0] for x in ps) / n if n else None
    d = {"n": n, "yes": k, "mean_pred": rnd(mp), "obs": rnd(k / n) if n else None, "ci_lo": rnd(lo), "ci_hi": rnd(hi)}
    if n and mp:
        d["ratio"] = rnd(k / n / mp, 4)
        d["ratio_ci"] = [rnd(lo / mp, 4), rnd(hi / mp, 4)]
    else:
        d["ratio"] = None
        d["ratio_ci"] = None
    return d


def bin_blocks(ps):
    out = []
    for lo, hi in zip(EDGES, EDGES[1:]):
        b = {"lo": lo, "hi": hi}
        b.update(block([x for x in ps if lo <= x[0] < hi]))
        out.append(b)
    return out


def boot_ratio(ps, cfg, label):
    """Cluster bootstrap 95% interval for observed/predicted. Resamples whole clusters (events / question groups)."""
    units = collections.OrderedDict()
    for p, y, r in ps:
        u = units.setdefault(cluster_key(r, cfg), [0, 0, 0.0])
        u[0] += 1; u[1] += y; u[2] += p
    us = list(units.values())
    if len(us) < 20:
        return None, len(us)
    rng = random.Random("%d:%s" % (BOOT_SEED, label))
    vals = []
    for _ in range(BOOT_B):
        s = rng.choices(us, k=len(us))
        sp = sum(u[2] for u in s)
        vals.append(sum(u[1] for u in s) / sp)
    vals.sort()
    return [rnd(vals[int(0.025 * (BOOT_B - 1))], 4), rnd(vals[int(0.975 * (BOOT_B - 1))], 4)], len(us)


def low_block(ps, cfg, label, boot):
    """block() plus, at primary horizons, the cluster-bootstrap interval; ratio_ci is the one the rule uses."""
    d = block(ps)
    d["ratio_ci_wilson"] = d["ratio_ci"]
    d["ratio_ci_method"] = "wilson"
    if boot and cfg["cluster"] and d["n"]:
        ci, nu = boot_ratio(ps, cfg, label)
        d["n_clusters"] = nu
        d["ratio_ci_cluster_bootstrap"] = ci
        if ci:
            d["ratio_ci"] = ci
            d["ratio_ci_method"] = "cluster bootstrap (%d resamples of %s)" % (BOOT_B, cfg["cluster"])
    return d


def direction(d, min_events=MIN_EVENTS):
    """over = forecasts too high (observed/predicted interval below 1); under = too low; none = interval includes 1
    with enough events to say so; unknown = interval includes 1 and fewer than min_events YES outcomes, or no data."""
    ci = d.get("ratio_ci") if d else None
    if not ci:
        return "unknown"
    if ci[1] < 1:
        return "over"
    if ci[0] > 1:
        return "under"
    return "none" if d["yes"] >= min_events else "unknown"


def strength(d):
    if not d or not d.get("n"):
        return "none"
    return "strong" if d["yes"] >= 100 else "moderate" if d["yes"] >= MIN_EVENTS else "weak"


def recal_fit(ps, cfg, rng_label):
    """logit(P(yes)) = a + b * logit(p). Returns a dict with a, b, cov (cluster-robust) or a note when not fitted."""
    n = len(ps)
    k = sum(x[1] for x in ps)
    base = {"n": n, "yes": k}
    if n < 30 or k < 5 or n - k < 5:
        return dict(base, a=None, b=None, note="not fitted: fewer than 30 forecasts or fewer than 5 of either outcome")
    X = [[1.0, logit(p)] for p, _, _ in ps]
    beta, cov = logistic(X, [y for _, y, _ in ps], [cluster_key(r, cfg) for _, _, r in ps])
    if beta is None:
        return dict(base, a=None, b=None, note="not fitted: " + cov)
    return dict(base, a=rnd(beta[0], 5), b=rnd(beta[1], 5), se_a=rnd(math.sqrt(cov[0][0]), 5),
                se_b=rnd(math.sqrt(cov[1][1]), 5), cov=[[rnd(v, 8) for v in r] for r in cov],
                cov_type="cluster-robust sandwich on %s" % cfg["cluster"] if cfg["cluster"]
                else "robust sandwich, questions independent")


def curve_points(fit, ps):
    """Corrected value and delta-method 95% interval at the standard raw probabilities."""
    out = []
    srt = sorted(x[0] for x in ps)
    for raw in POINTS:
        x = logit(raw)
        eta = fit["a"] + fit["b"] * x
        c = fit["cov"]
        se = math.sqrt(max(0.0, c[0][0] + 2 * x * c[0][1] + x * x * c[1][1]))
        below = sum(1 for p in srt if p <= raw)
        out.append({"raw": raw, "corrected": rnd(expit(eta)), "ci_lo": rnd(expit(eta - Z * se)),
                    "ci_hi": rnd(expit(eta + Z * se)), "n_fit_forecasts_at_or_below_raw": below,
                    "within_fit_support": below >= 30})
    return out


REF = math.log(0.02 / 0.98)   # the LLO line is parameterised by its shift at a 2% forecast and its slope change


def _llo(ps, cfg, prior_sd=None, clusters=True):
    """logit P(YES) = logit(p) + d + s * (logit(p) - logit(0.02)): the linear-in-log-odds (LLO) recalibration
    logit P = a + b logit(p) with b = 1 + s, a = d - s * logit(0.02). Returns (beta [d, s], cov) or (None, why)."""
    X = [[1.0, logit(p) - REF] for p, _, _ in ps]
    cl = [cluster_key(r, cfg) for _, _, r in ps] if clusters else list(range(len(ps)))
    return logistic(X, [y for _, y, _ in ps], cl, [logit(p) for p, _, _ in ps], prior_sd)


def llo_fit(ps, cfg):
    """The one correction per source: linear-in-log-odds recalibration on ALL resolved questions at the primary
    horizon (Platt 1999; Turner et al. 2014; Satopaa et al. 2014). Cluster-robust covariance. No prior here;
    shrinkage toward a = 0, b = 1 is applied across sources in adjust.py."""
    n, k = len(ps), sum(y for _, y, _ in ps)
    base = {"n": n, "yes": k, "model": "logit P(YES) = a + b * logit(forecast), forecast clipped to [%g, %g]"
            % A.CLIP, "parameterisation": "d = shift at a 2%% forecast, s = b - 1; a = d - s * logit(0.02)"}
    if n < 30 or k < 5 or n - k < 5:
        return dict(base, fitted=False, note="not fitted: fewer than 30 forecasts or fewer than 5 of either outcome")
    beta, cov = _llo(ps, cfg)
    if beta is None:
        return dict(base, fitted=False, note="not fitted: " + cov)
    d, sl = beta
    return dict(base, fitted=True, d=rnd(d, 5), s=rnd(sl, 5), a=rnd(d - sl * REF, 5), b=rnd(1 + sl, 5),
                se_d=rnd(math.sqrt(cov[0][0]), 5), se_s=rnd(math.sqrt(cov[1][1]), 5),
                cov=[[rnd(v, 8) for v in r] for r in cov],
                cov_type="cluster-robust sandwich on %s" % cfg["cluster"] if cfg["cluster"]
                else "robust sandwich, questions independent")


CV_FOLDS = 5
PRIMARY_ROWS = {}   # pid -> (forecasts at the primary horizon, cfg), kept for the cross-validation step


def _ll(p, y):
    p = min(max(p, A.CLIP[0]), A.CLIP[1])
    return math.log(p) if y else math.log(1 - p)


def cv_compare(ps, cfg, tau_d, tau_s):
    """Out-of-sample test of the correction, by question-group folds. Each fold fits the LLO line on the training
    questions with prior sd (tau_d, tau_s) on (d, s), the same shrinkage as applied, and scores held-out
    questions against no correction. gain = log-score improvement per question; se from cluster sums."""
    import hashlib
    fold = lambda r: int(hashlib.md5(cluster_key(r, cfg).encode()).hexdigest(), 16) % CV_FOLDS
    tagged = [(p, y, r, fold(r)) for p, y, r in ps]
    gain = collections.defaultdict(float)
    n = 0
    for f in range(CV_FOLDS):
        tr = [(p, y, r) for p, y, r, k in tagged if k != f]
        if not tr:
            continue
        beta, _ = _llo(tr, cfg, [tau_d, tau_s], clusters=False)
        if beta is None:
            return {"note": "a fold did not converge"}
        for p, y, r, k in tagged:
            if k != f:
                continue
            x = logit(p)
            gain[cluster_key(r, cfg)] += _ll(expit(x + beta[0] + beta[1] * (x - REF)), y) - _ll(p, y)
            n += 1
    v = list(gain.values())
    G = len(v)
    m = sum(v) / G
    se = math.sqrt(G * sum((x - m) ** 2 for x in v) / (G - 1)) if G > 1 else 0.0
    tot = sum(v)
    return {"folds": CV_FOLDS, "fold_unit": cfg["cluster"] or "question",
            "long_shot": {"n": n, "gain_per_1000": rnd(1000 * tot / n, 3), "se_per_1000": rnd(1000 * se / n, 3),
                          "z": rnd(tot / se, 3) if se else None, "total_gain": rnd(tot, 4), "total_se": rnd(se, 4)},
            "prior_sd": {"d": rnd(tau_d, 4), "s": rnd(tau_s, 4)}}


# ---------- one platform ----------

def analyse(pid, cfg):
    rows = load(cfg)
    routes = collections.Counter()
    for r in rows:
        how = classify(r, cfg)
        r["_ai"] = bool(how)
        routes[how or "not_ai"] += 1
    prim, sec = cfg["primary"], cfg["secondary"]
    heads = [h for h in (prim, sec) if h]

    def subsets(h):
        ps = obs_at(rows, h)
        return {"all": ps}

    def summary(ps, h, name):
        boot = h in heads
        return {"lt10": low_block([x for x in ps if x[0] < 0.10], cfg, "%s:%s:%s:lt10" % (pid, h, name), boot),
                "lt02": low_block([x for x in ps if x[0] < 0.02], cfg, "%s:%s:%s:lt02" % (pid, h, name), boot),
                "bins": bin_blocks(ps)}

    by_h = {}
    for h in cfg["horizons"]:
        s = subsets(h)
        by_h[h] = {k: summary(v, h, k) for k, v in s.items()}
        by_h[h]["n_forecasts"] = len(s["all"])
    P = subsets(prim)
    PRIMARY_ROWS[pid] = (P["all"], cfg)
    fit20_ps = [x for x in P["all"] if x[0] < FIT_BELOW]
    fit20 = recal_fit(fit20_ps, cfg, pid)
    fit_all = recal_fit(P["all"], cfg, pid)
    for f, ps in ((fit20, fit20_ps), (fit_all, P["all"])):
        if f.get("a") is not None:
            f["points"] = curve_points(f, ps)

    lt10 = by_h[prim]["all"]["lt10"]
    dirn = direction(lt10)
    reasons = []
    if not lt10["ratio_ci"] or lt10["ratio_ci"][0] <= 1 <= lt10["ratio_ci"][1]:
        reasons.append("the below-10%% observed/predicted interval at %s includes 1" % prim)
    if lt10["yes"] < MIN_EVENTS:
        reasons.append("%d YES outcomes below 10%% at %s (rule needs %d)" % (lt10["yes"], prim, MIN_EVENTS))
    if fit20.get("a") is None or (fit20.get("b") or 0) <= 0:
        reasons.append("the curve on forecasts below %d%% could not be fitted with a positive slope" % (FIT_BELOW * 100))
    sel = cfg.get("selection")
    if sel and sel["pushes"] == dirn:
        reasons.append("the %s reading has a known selection effect in the same direction as the measured bias (%s)"
                       % (prim, sel["why"]))
    if sec:
        s10 = by_h[sec]["all"]["lt10"]
        if direction(s10) != dirn or s10["yes"] < MIN_EVENTS:
            reasons.append("the second primary horizon (%s) does not meet the rule in the same direction "
                           "(direction %s, %d YES)" % (sec, direction(s10), s10["yes"]))
    if reasons:
        correction, reason = None, "insufficient data: " + "; ".join(reasons)
    else:
        correction = {"a": fit20["a"], "b": fit20["b"], "cov": fit20["cov"], "se_a": fit20["se_a"],
                      "se_b": fit20["se_b"], "form": "logit(corrected) = a + b * logit(raw)",
                      "fit_on": {"source": pid, "horizon": prim, "range": "raw < %g" % FIT_BELOW, "n": fit20["n"],
                                 "yes": fit20["yes"], "clip": list(A.CLIP), "cov_type": fit20["cov_type"]},
                      "points": fit20["points"], "extrapolation_warning": EXTRAPOLATION}
        reason = ("rule met: below 10%% at %s, observed/predicted %.2f (95%% interval %.2f-%.2f, %s), %d YES"
                  % (prim, lt10["ratio"], lt10["ratio_ci"][0], lt10["ratio_ci"][1], lt10["ratio_ci_method"],
                     lt10["yes"]))

    lp_all = by_h[prim]["all"]
    points = [dict(b, group="all", apply=["low_prob"]) for b in lp_all["bins"] if b["n"]]
    low = {"direction": dirn, "direction_basis": "all questions below 10%",
           "primary_horizon": prim, "primary_horizon_reason": cfg["primary_reason"],
           "lt10": lp_all["lt10"], "lt02": lp_all["lt02"], "bins": lp_all["bins"],
           "points": points,
           "points_meaning": "The calibration chart: one point per forecast bin, all questions.",
           "recalibration": {"lt20": fit20, "all_p": fit_all, "extrapolation_warning": EXTRAPOLATION},
           "by_horizon": {h: {"n_forecasts": by_h[h]["n_forecasts"], "lt10": by_h[h]["all"]["lt10"],
                              "lt02": by_h[h]["all"]["lt02"], "bins": by_h[h]["all"]["bins"]}
                          for h in cfg["horizons"]}}
    if sec:
        low["secondary_horizon"] = {"horizon": sec, "direction": direction(by_h[sec]["all"]["lt10"]),
                                    "lt10": by_h[sec]["all"]["lt10"], "lt02": by_h[sec]["all"]["lt02"]}
    return {"label": cfg["label"], "record": cfg["record"], "kind": "platform", "status": "analysed",
            "n_questions": len(rows),
            "n_yes": sum(A.outcome(r) for r in rows), "rows_file": "data/calibration/" + cfg["rows"],
            "correction_curves": llo_fit(P["all"], cfg),
            "low_prob": low, "correction": correction, "correction_reason": reason,
            "evidence_strength": strength(lt10), "citations": cfg["citations"],
            "caveats": cfg["caveats"] + [EXTRAPOLATION]}


# ---------- literature ----------

def literature():
    """Hand-maintained entries in the platform schema. Derived fields (ratio, the rule) are computed here so the
    file itself only holds what the sources published."""
    lit = json.load(open(LITERATURE))
    out = {}
    for sid in lit["order"]:
        e = dict(lit["sources"][sid])
        e["kind"] = "literature"
        lp = e.get("low_prob") or {}
        for b in [lp.get("lt10"), lp.get("lt02")] + list(lp.get("bins") or []):
            if not b:
                continue
            mp, ob = b.get("mean_pred"), b.get("obs")
            b["ratio"] = rnd(ob / mp, 4) if mp and ob is not None else None
            b["ratio_ci"] = ([rnd(b["ci_lo"] / mp, 4), rnd(b["ci_hi"] / mp, 4)]
                             if mp and b.get("ci_lo") is not None and b.get("ci_hi") is not None else None)
            if b["ratio_ci"]:
                b["ratio_ci_method"] = "published interval on the observed rate / mean forecast"
        e["correction"] = None
        lt10 = lp.get("lt10")
        if lp and lp.get("direction") is None:  # null in the file = derive from the published interval
            lp["direction"] = direction(lt10)
        if e.get("status") == "pending research":
            e["correction_reason"] = "pending research"
        elif lt10 and lt10.get("yes") is not None and lt10["yes"] < MIN_EVENTS:
            e["correction_reason"] = ("insufficient data: %d YES outcomes below 10%% (rule needs %d), and no "
                                      "question-level rows to fit a curve" % (lt10["yes"], MIN_EVENTS))
        elif lt10 and lt10.get("yes") is not None:
            e["correction_reason"] = ("not fitted: %d YES outcomes below 10%% meets the count rule, but the curve "
                                      "fit runs only on platform rows in this pipeline" % lt10["yes"])
        else:
            e["correction_reason"] = "insufficient data: no published per-bin counts and no question-level rows"
        out[sid] = e
    return out


# ---------- fetch ----------

def fetch(sources, refresh):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    for pid in sources:
        cfg = PLATFORMS[pid]
        if refresh:
            for name in cfg["lists"]:  # set listing caches aside (renamed, never deleted) so new resolutions appear
                p = os.path.join(DATA, name)
                if os.path.exists(p):
                    os.rename(p, p + ".stale-" + stamp)
                    print("set aside", p, file=sys.stderr)
        for script in cfg["fetch"]:
            print("== fetch", script, file=sys.stderr, flush=True)
            subprocess.run([sys.executable, "-I", os.path.join(HERE, script)], check=True, cwd=ROOT)


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", action="store_true", help="run the platform fetchers first (resumable)")
    ap.add_argument("--refresh-lists", action="store_true",
                    help="with --fetch: set the cached market listings aside so newly resolved questions are found")
    ap.add_argument("--sources", default=",".join(PLATFORMS), help="platforms to (re)analyse, comma-separated")
    ap.add_argument("--run-date", default=None, help="override run_date (YYYY-MM-DD); default today, UTC")
    ap.add_argument("--no-charts", action="store_true")
    a = ap.parse_args()
    sources = [s for s in a.sources.split(",") if s]
    bad = [s for s in sources if s not in PLATFORMS]
    if bad:
        sys.exit("unknown source(s): %s (known: %s)" % (", ".join(bad), ", ".join(PLATFORMS)))
    if a.fetch:
        fetch(sources, a.refresh_lists)

    prev = json.load(open(OUT)) if os.path.exists(OUT) else {"sources": {}}
    run_date = a.run_date or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    out_sources = collections.OrderedDict()
    for pid, cfg in PLATFORMS.items():
        if pid in sources:
            print("analysing", pid, file=sys.stderr, flush=True)
            out_sources[pid] = dict(analyse(pid, cfg), analysed_on=run_date)
        elif pid in prev["sources"]:
            out_sources[pid] = prev["sources"][pid]  # not re-analysed this run; keeps its own analysed_on
    m, pm = out_sources.get("manifold"), out_sources.get("polymarket")
    if m and pm and "polymarket" in sources:
        e, c = m["low_prob"]["by_horizon"]["earliest"]["lt10"], m["low_prob"]["by_horizon"]["c7d"]["lt10"]
        pm["caveats"] = pm["caveats"] + [
            "Size of the 30-day selection effect where it can be measured: on Manifold, observed/predicted below 10%% "
            "is %.2f at 'earliest' (markets that lived 30+ days) and %.2f at 7 days after creation for all markets. "
            "Polymarket's 'earliest' value (%.2f) has the first kind of selection."
            % (e["ratio"], c["ratio"], pm["low_prob"]["lt10"]["ratio"])]
    out_sources.update(literature())
    inferred = json.load(open(LITERATURE)).get("inferred", {})
    first = adjust.compute(out_sources, inferred)
    tau_d, tau_s = first["tau"]["d"], first["tau"]["s"]
    for pid in sources:
        if pid in PRIMARY_ROWS and pid in out_sources:
            print("cross-validating", pid, file=sys.stderr, flush=True)
            ps, cfg = PRIMARY_ROWS[pid]
            out_sources[pid]["cv"] = cv_compare(ps, cfg, tau_d, tau_s)
    adjustment_method = adjust.compute(out_sources, inferred)

    out = {
        "version": 3, "run_date": run_date,
        "generated_by": "python3 -I scripts/calibration/run_bias.py",
        "method": {
            "bins": "Fixed bins [lo, hi) on the forecast, edges %s. One forecast per question per horizon. "
                    "mean_pred = mean forecast, obs = share resolved YES, ci_lo/ci_hi = Wilson 95%% interval on obs, "
                    "ratio = obs / mean_pred (below 1 = forecasts too high)." % ", ".join("%g" % e for e in EDGES),
            "ratio_ci": "ratio_ci = Wilson interval / mean_pred. At primary horizons, where the platform groups "
                        "questions (Polymarket event_id, Metaculus post_id), ratio_ci is instead a bootstrap that "
                        "resamples whole groups (%d resamples, fixed seed); the Wilson version is kept as "
                        "ratio_ci_wilson." % BOOT_B,
            "direction": "over = ratio interval below 1 (forecasts too high); under = above 1; none = includes 1 "
                         "with %d+ YES outcomes; unknown = includes 1 with fewer, or no data." % MIN_EVENTS,
            "evidence_strength": "By YES outcomes below 10%% at the primary horizon: none = no data, weak = fewer "
                                 "than %d, moderate = %d-99, strong = 100+. Literature entries are graded by hand "
                                 "with the reason given in the entry." % (MIN_EVENTS, MIN_EVENTS),
            "recalibration": "logit(P(YES)) = a + b * logit(forecast), forecast clipped to [%g, %g], fitted by "
                             "maximum likelihood at the primary horizon on all questions, forecasts below %g%% "
                             "(lt20) and all forecasts (all_p). Covariance is a robust sandwich, clustered on the platform's "
                             "question groups where they exist. Point intervals use the delta method on the logit "
                             "scale. within_fit_support is false where fewer than 30 fitted forecasts are at or "
                             "below the raw value." % (A.CLIP[0], A.CLIP[1], FIT_BELOW * 100),
            "adjustment": adjustment_method,
            "correction_rule": CORRECTION_RULE + " Superseded for display by 'adjustment' (shrinkage, no event "
                               "cut-off); 'correction' is kept as the strict curve-based reference.",
            "extrapolation": EXTRAPOLATION,
        },
        "bin_edges": EDGES, "correction_points_raw": POINTS,
        "sources": out_sources,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, ROOT), file=sys.stderr)
    if not a.no_charts:
        os.makedirs(CHARTS, exist_ok=True)
        for p in bias_charts.render_all(out, CHARTS):
            print("wrote", os.path.relpath(p, ROOT), file=sys.stderr)
    report(out)


def report(out):
    f = lambda v, pct=True: "-" if v is None else ("%.2f%%" % (100 * v) if pct else "%.2f" % v)
    ci = lambda c: "-" if not c else "%.2f-%.2f" % (c[0], c[1])
    for sid, s in out["sources"].items():
        print("\n== %s (%s) %s" % (s["label"], s["kind"], s.get("status", "")))
        lp = s.get("low_prob") or {}
        if s["kind"] == "platform":
            print("   questions %d; primary horizon %s" % (s["n_questions"], lp["primary_horizon"]))
        for k in ("lt10", "lt02"):
            b = lp.get(k)
            if b:
                print("   %s n=%s yes=%s pred=%s obs=%s ratio=%s [%s] (%s)" % (
                    k, b.get("n"), b.get("yes"), f(b.get("mean_pred")), f(b.get("obs")), f(b.get("ratio"), False),
                    ci(b.get("ratio_ci")), b.get("ratio_ci_method", "")))
        print("   low-prob direction: %s; evidence: %s" % (lp.get("direction"), s.get("evidence_strength")))
        if s["kind"] == "platform":
            for k in ("lt20", "all_p"):
                r = lp["recalibration"][k]
                if r.get("a") is not None:
                    print("   recal[%s] n=%d yes=%d a=%.3f±%.3f b=%.3f±%.3f" % (k, r["n"], r["yes"], r["a"], r["se_a"],
                                                                             r["b"], r["se_b"]))
        c = s.get("correction")
        print("   correction: %s (%s)" % ("EMITTED" if c else "null", s.get("correction_reason")))
        if c:
            for p in c["points"]:
                print("     raw %s -> %s [%s, %s]%s" % (f(p["raw"]), f(p["corrected"]), f(p["ci_lo"]), f(p["ci_hi"]),
                                                      "" if p["within_fit_support"] else "  (outside fit support)"))


if __name__ == "__main__":
    main()
