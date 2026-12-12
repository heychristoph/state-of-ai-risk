"""Fetch resolved Yes/No Polymarket markets and the YES price at fixed horizons before resolution.

Step 1 (list): page gamma-api /markets/keyset (closed=true, volume_num_min=MIN_VOLUME) in monthly
        end-date windows. Polymarket closes roughly 2,000 markets/day with volume >= $10k (sports, crypto
        intraday), far too many to price in an hour, so the list is restricted SERVER-SIDE to long-lived
        markets: start_date <= window_end - 30 days (windows before 2022-01 have no start filter because
        early markets often lack startDate). This captures every market whose endDate - startDate >= 30 days,
        plus shorter ones whose endDate falls early in the month (median lifetime in the result is ~24 days).
        Markets with no endDate are not reachable this way. Short-lived markets otherwise are NOT fetched.
        Kept: outcomes exactly ["Yes","No"], final outcomePrices >= 0.99 / <= 0.01 (YES / NO);
        50-50, unresolved and markets whose umaResolutionStatus is not "resolved" (when present) are dropped.
Step 2 (prices): one call per market to data-api /v2/prices-history?token_id=<YES token>&interval=max
        (full history, 12-hour buckets). Price at time t = last bucket with timestamp <= t.
        Reference time t_ref = min(closedTime, endDate): closedTime is when the market was closed on-chain,
        which often lags the real-world outcome by days, so endDate caps it. p_<h> uses t_ref;
        pc_<h> uses closedTime alone (for sensitivity). A horizon is filled only if the market lived
        horizon + 7 days before the reference time. p_earliest = price 7 days after start, for markets
        that lived >= 30 days (to closedTime).

Output: data/calibration/polymarket.jsonl, one row per market (times are epoch seconds; event_id and neg_risk
        identify multi-outcome events). Intermediate list: polymarket-markets.jsonl.gz. Resumable: rerun skips
        finished windows and markets. Politeness: 4 list threads, 8 price threads, exponential backoff.
Usage: python3 -I scripts/calibration/fetch_polymarket.py
"""
import gzip, json, os, shutil, sys, time, bisect, threading, urllib.request
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor

GAMMA = "https://gamma-api.polymarket.com/markets/keyset"
HIST = "https://data-api.polymarket.com/v2/prices-history"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/calibration")
LIST = os.path.join(OUT, "polymarket-markets.jsonl")
LIST_DONE = os.path.join(OUT, "polymarket-windows-done.txt")
ROWS = os.path.join(OUT, "polymarket.jsonl")
MIN_VOLUME = 10000
DAY = 86400
HORIZONS = {"1d": 1, "1m": 30, "6m": 182, "1y": 365, "2y": 730}
lock = threading.Lock()

def get(url, tries=7):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "calibration-study", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(min(60, 1.5 * 2 ** i))
    raise RuntimeError(f"failed: {url}: {err}")

def ts(s):
    if not s: return None
    s = s.strip().replace(" ", "T").replace("Z", "+00:00")
    if s.endswith("+00"): s += ":00"
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        # fractional seconds of odd length
        head, _, rest = s.partition(".")
        d = datetime.fromisoformat(head + "+00:00")
    if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp())

def windows():
    y, m = 2020, 1
    while (y, m) <= (2031, 12):
        a = datetime(y, m, 1, tzinfo=timezone.utc)
        y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
        yield a, datetime(y2, m2, 1, tzinfo=timezone.utc)
        y, m = y2, m2

def keep(m):
    if m.get("outcomes") != '["Yes", "No"]': return None, "not_yes_no"
    try:
        pr = [float(x) for x in json.loads(m.get("outcomePrices") or "[]")]
        toks = json.loads(m.get("clobTokenIds") or "[]")
    except Exception:
        return None, "bad_fields"
    if len(pr) != 2 or len(toks) != 2: return None, "bad_fields"
    st = m.get("umaResolutionStatus")
    if st and st != "resolved": return None, "uma_not_resolved"
    if pr[0] >= 0.99 and pr[1] <= 0.01: res = "YES"
    elif pr[0] <= 0.01 and pr[1] >= 0.99: res = "NO"
    else: return None, "not_0_or_1"
    closed = ts(m.get("closedTime")); start = ts(m.get("startDate")) or ts(m.get("createdAt"))
    if not closed or not start: return None, "no_times"
    ev = (m.get("events") or [{}])[0]
    return {"id": m["id"], "question": m.get("question"), "slug": m.get("slug"),
            "event_id": ev.get("id"), "event_title": ev.get("title"),
            "neg_risk": bool(m.get("negRisk") or ev.get("negRisk")),
            "volume": m.get("volumeNum"), "start": start, "end": ts(m.get("endDate")), "closed": closed,
            "resolution": res, "uma": st, "yes_token": toks[0]}, "kept"

def scan_window(w):
    a, b = w
    q = (f"closed=true&limit=100&volume_num_min={MIN_VOLUME}"
         f"&end_date_min={a.strftime('%Y-%m-%dT%H:%M:%SZ')}&end_date_max={b.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    if a.year >= 2022:
        q += f"&start_date_max={(b - timedelta(days=30)).strftime('%Y-%m-%dT%H:%M:%SZ')}"
    out, stats, cur = [], {}, None
    while True:
        d = get(f"{GAMMA}?{q}" + (f"&after_cursor={cur}" if cur else ""))
        for m in d.get("markets") or []:
            r, why = keep(m)
            stats[why] = stats.get(why, 0) + 1
            if r: out.append(r)
        cur = d.get("next_cursor")
        if not cur or not d.get("markets"): break
    return a.strftime("%Y-%m"), out, stats

def list_markets():
    if os.path.exists(LIST + ".gz") and not os.path.exists(LIST):  # the finished list is stored gzipped
        with gzip.open(LIST + ".gz", "rb") as f, open(LIST, "wb") as g: shutil.copyfileobj(f, g)
    done = set(open(LIST_DONE).read().split("\n")) if os.path.exists(LIST_DONE) else set()
    todo = [w for w in windows() if w[0].strftime("%Y-%m") not in done]
    with ThreadPoolExecutor(4) as ex:
        for key, out, stats in ex.map(scan_window, todo):
            with open(LIST, "a") as f:
                for r in out: f.write(json.dumps(r) + "\n")
            with open(LIST_DONE, "a") as f: f.write(key + "\n")
            print(f"window {key}: {stats}", file=sys.stderr, flush=True)
    seen, ms = set(), []
    if os.path.exists(LIST):
        for l in open(LIST):
            r = json.loads(l)
            if r["id"] not in seen: seen.add(r["id"]); ms.append(r)
    return ms

def at(tss, ps, t):
    i = bisect.bisect_right(tss, t) - 1
    return ps[i] if i >= 0 else None

def row(m):
    d = get(f"{HIST}?token_id={m['yes_token']}&interval=max")
    pts = d.get("data") or []
    cur = (d.get("pagination") or {}).get("next_cursor")
    while cur:
        d = get(f"{HIST}?token_id={m['yes_token']}&interval=max&cursor={cur}")
        pts += d.get("data") or []; cur = (d.get("pagination") or {}).get("next_cursor")
    pts.sort(key=lambda p: p["timestamp"])
    tss = [p["timestamp"] for p in pts]; ps = [float(p["price"]) for p in pts]
    r = {k: v for k, v in m.items() if k not in ("yes_token", "slug")}
    r["n_points"] = len(pts); r["first_ts"] = tss[0] if tss else None
    tref = min(m["closed"], m["end"]) if m.get("end") else m["closed"]
    r["t_ref"] = tref
    for k, dd in HORIZONS.items():
        r["p_" + k] = at(tss, ps, tref - dd * DAY) if tref - m["start"] > (dd + 7) * DAY else None
        r["pc_" + k] = at(tss, ps, m["closed"] - dd * DAY) if m["closed"] - m["start"] > (dd + 7) * DAY else None
    r["p_earliest"] = at(tss, ps, m["start"] + 7 * DAY) if m["closed"] - m["start"] >= 30 * DAY else None
    return r

def main():
    os.makedirs(OUT, exist_ok=True)
    ms = list_markets()
    done = set()
    if os.path.exists(ROWS):
        for l in open(ROWS):
            try: done.add(json.loads(l)["id"])
            except Exception: pass
    todo = [m for m in ms if m["id"] not in done]
    todo.sort(key=lambda m: -(m["closed"] - m["start"]))  # longest-lived first
    print(f"listed {len(ms)}, done {len(done)}, todo {len(todo)}", file=sys.stderr, flush=True)
    n = 0; t0 = time.time()
    def work(m):
        try: return row(m)
        except Exception as e:
            print("skip", m["id"], e, file=sys.stderr, flush=True); return None
    with ThreadPoolExecutor(8) as ex, open(ROWS, "a") as f:
        for r in ex.map(work, todo):
            if r is None: continue
            f.write(json.dumps(r, separators=(",", ":")) + "\n"); n += 1
            if n % 500 == 0:
                f.flush(); print(f"{n}/{len(todo)} rows, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    # keep raw data small: store the market list gzipped once everything is fetched
    if os.path.exists(LIST):
        with open(LIST, "rb") as f, gzip.open(LIST + ".gz", "wb") as g: shutil.copyfileobj(f, g)
        os.remove(LIST)

if __name__ == "__main__":
    main()
