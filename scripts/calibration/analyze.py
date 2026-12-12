"""Calibration summary for a prediction platform, with emphasis on low probabilities.

Input: JSONL, one row per question, with
  - resolution "YES"/"NO"  (or outcome 0/1)
  - question (text; used only for the AI/tech keyword subset)
  - p_<horizon> columns (probability in [0,1] at that horizon, or null)
Output: JSON summary (bins, ai_bins, lowprob, recal, notes).

Usage:
  python3 -I scripts/calibration/analyze.py --rows data/calibration/manifold.jsonl \
      --platform Manifold --out data/calibration/summary-manifold.json \
      [--method "text"] [--note "text" ...] [--horizons 1d,1m,6m,1y,2y,earliest]
      [--sens-field uniqueBettorCount --sens-min 50]
Stdlib only.
"""
import argparse, datetime, json, math, re, sys

EDGES = [0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.40, 0.60, 0.80, 0.90, 0.95, 0.98, 0.99, 1.0001]
HORIZONS = ["1d", "1m", "6m", "1y", "2y", "earliest"]
AI_REGEX = (r"\bAI\b|\bA\.I\.|artificial intelligence|GPT|OpenAI|Anthropic|\bClaude\b|\bGemini\b|\bLLMs?\b|\bAGI\b|"
            r"DeepMind|superintelligen|machine learning|chatbot|language model|neural net|\bASI\b|\bxAI\b|\bGrok\b|"
            r"\bLlama\b|Mistral|Midjourney|DALL-?E|Stable Diffusion|\bSora\b|Copilot|\bBard\b|deep learning")
AI_RE = re.compile(AI_REGEX, re.I)
CLIP = (0.001, 0.999)
Z = 1.959963984540054


def wilson(k, n):
    if n == 0:
        return None, None
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def outcome(r):
    if r.get("outcome") in (0, 1):
        return r["outcome"]
    res = r.get("resolution")
    return 1 if res == "YES" else 0 if res == "NO" else None


def pairs(rows, h):
    out = []
    for r in rows:
        p, y = r.get("p_" + h), outcome(r)
        if p is None or y is None or not (0 <= p <= 1):
            continue
        out.append((float(p), y))
    return out


def rnd(x, k=6):
    return None if x is None else round(x, k)


def stat(ps, extra=None):
    n = len(ps)
    k = sum(y for _, y in ps)
    lo, hi = wilson(k, n)
    d = dict(extra or {})
    d.update({"n": n, "yes": k, "mean_pred": rnd(sum(p for p, _ in ps) / n) if n else None,
              "obs": rnd(k / n) if n else None, "ci_lo": rnd(lo), "ci_hi": rnd(hi)})
    return d


def bins(rows, horizons):
    out = []
    for h in horizons:
        ps = pairs(rows, h)
        for lo, hi in zip(EDGES, EDGES[1:]):
            out.append(stat([(p, y) for p, y in ps if lo <= p < hi], {"horizon": h, "lo": lo, "hi": hi}))
    return out


def logit(p):
    p = min(max(p, CLIP[0]), CLIP[1])
    return math.log(p / (1 - p))


def recal(ps):
    """Logistic regression y ~ a + b*logit(p) by Newton-Raphson. Perfect calibration: a=0, b=1."""
    n = len(ps)
    k = sum(y for _, y in ps)
    if n < 30 or k < 5 or n - k < 5:
        return {"n": n, "yes": k, "slope": None, "intercept": None, "slope_se": None, "intercept_se": None,
                "note": "too few forecasts or events to fit"}
    xs = [logit(p) for p, _ in ps]
    ys = [y for _, y in ps]
    a, b = 0.0, 1.0
    for _ in range(100):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, y in zip(xs, ys):
            m = 1 / (1 + math.exp(-(a + b * x)))
            w = m * (1 - m)
            g0 += y - m; g1 += (y - m) * x
            h00 += w; h01 += w * x; h11 += w * x * x
        det = h00 * h11 - h01 * h01
        if det <= 0:
            return {"n": n, "yes": k, "slope": None, "intercept": None, "slope_se": None, "intercept_se": None,
                    "note": "singular"}
        da = (h11 * g0 - h01 * g1) / det
        db = (h00 * g1 - h01 * g0) / det
        a += da; b += db
        if abs(da) + abs(db) < 1e-10:
            break
    f = lambda p: 1 / (1 + math.exp(-(a + b * logit(p))))
    return {"n": n, "yes": k, "slope": rnd(b, 4), "intercept": rnd(a, 4),
            "slope_se": rnd(math.sqrt(h00 / det), 4), "intercept_se": rnd(math.sqrt(h11 / det), 4),
            "fitted_at": {str(q): rnd(f(q), 5) for q in (0.002, 0.005, 0.01, 0.02, 0.05, 0.08)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--platform", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--method", default="")
    ap.add_argument("--note", action="append", default=[])
    ap.add_argument("--horizons", default=",".join(HORIZONS))
    ap.add_argument("--sens-field", help="numeric row field for a sensitivity subset, e.g. uniqueBettorCount")
    ap.add_argument("--sens-min", type=float, help="keep rows with sens-field >= this in the sensitivity subset")
    a = ap.parse_args()
    horizons = a.horizons.split(",")
    seen, rows = set(), []
    for l in open(a.rows):
        l = l.strip()
        if not l:
            continue
        try:
            r = json.loads(l)
        except ValueError:
            continue  # tolerate a truncated last line from a fetch in progress
        key = r.get("id", len(rows))
        if key in seen or outcome(r) is None:
            continue
        seen.add(key); rows.append(r)
    ai = [r for r in rows if AI_RE.search(r.get("question") or "")]

    def low(rs):
        out = {}
        for h in horizons:
            ps = pairs(rs, h)
            out[h] = {"lt10": stat([x for x in ps if x[0] < 0.10]), "lt05": stat([x for x in ps if x[0] < 0.05]),
                      "lt02": stat([x for x in ps if x[0] < 0.02]), "all": stat(ps)}
        return out

    def rec(rs):
        out = {}
        for h in horizons:
            ps = pairs(rs, h)
            out[h] = {"all": recal(ps), "lt10": recal([x for x in ps if x[0] < 0.10]),
                      "lt20": recal([x for x in ps if x[0] < 0.20])}
        return out

    method = (a.method + " " if a.method else "") + (
        "One forecast per question per horizon (the p_<horizon> column; questions with no value at a horizon are "
        "omitted from that horizon). Bins are [lo, hi) on the forecast probability; mean_pred is the mean forecast "
        "in the bin, obs the fraction resolved YES, ci_lo/ci_hi the Wilson 95% score interval on obs (treats "
        "questions as independent, which overstates precision where questions are correlated). 'lowprob' gives the "
        "same statistics for all forecasts below 10%, 5% and 2%. 'recal' is a logistic regression of outcome on "
        "logit(p) with p clipped to [0.001, 0.999] (perfect calibration: intercept 0, slope 1), fitted on all "
        "forecasts ('all') and on forecasts below 20% and below 10% only, with Wald standard errors; 'fitted_at' is "
        "the fitted YES rate at the stated forecast. AI/tech subset ('ai_bins', 'ai_lowprob', 'ai_recal'): question "
        "text matches, case-insensitively, the regex " + AI_REGEX)
    out = {"platform": a.platform, "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "n_questions": len(rows), "n_ai_questions": len(ai), "method": method,
           "bins": bins(rows, horizons), "ai_bins": bins(ai, horizons),
           "lowprob": low(rows), "recal": rec(rows), "ai_lowprob": low(ai), "ai_recal": rec(ai),
           "notes": a.note}
    if a.sens_field and a.sens_min is not None:
        sub = [r for r in rows if (r.get(a.sens_field) or 0) >= a.sens_min]
        out["sensitivity"] = {"subset": f"{a.sens_field} >= {a.sens_min:g}", "n_questions": len(sub),
                              "lowprob": low(sub), "recal": rec(sub)}
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"{a.platform}: {len(rows)} questions ({len(ai)} AI/tech) -> {a.out}", file=sys.stderr)
    for name, bb in (("ALL", out["bins"]), ("AI", out["ai_bins"])):
        print(f"\n{name}  horizon  bin            n    yes  mean_pred  obs     95% CI")
        for b in bb:
            if b["hi"] <= 0.10 and b["n"]:
                print(f"     {b['horizon']:8} {b['lo']:.2f}-{b['hi']:.2f} {b['n']:7} {b['yes']:5}  {b['mean_pred']:.4f}   {b['obs']:.4f}  [{b['ci_lo']:.4f}, {b['ci_hi']:.4f}]")
    for name, lp, rc in (("ALL", out["lowprob"], out["recal"]), ("AI", out["ai_lowprob"], out["ai_recal"])):
        print(f"\n{name} <10% aggregate and recalibration")
        for h in horizons:
            s = lp[h]["lt10"]
            if not s["n"]:
                continue
            print(f"  {h:8} n={s['n']} yes={s['yes']} mean_pred={s['mean_pred']:.4f} obs={s['obs']:.4f} [{s['ci_lo']:.4f},{s['ci_hi']:.4f}]")
            for k in ("all", "lt20", "lt10"):
                r = rc[h][k]
                if r["slope"] is not None:
                    print(f"           recal[{k}] n={r['n']} slope={r['slope']}±{r['slope_se']} intercept={r['intercept']}±{r['intercept_se']} fitted={r['fitted_at']}")


if __name__ == "__main__":
    main()
