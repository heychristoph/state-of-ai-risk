"""Fetch resolved binary Manifold markets and their probability at fixed horizons before resolution.

Step 1: page through /v0/markets (all markets), keep resolved BINARY markets resolved YES or NO
        with at least MIN_TRADERS unique traders (Manifold's own calibration page uses 15).
Step 2: for each kept market and each horizon, read the last bet before (resolutionTime - horizon)
        with /v0/bets?beforeTime=...&limit=1 and record its probAfter.
        "earliest" = probability 7 days after creation, for markets that lived at least 30 days.

Output: data/calibration/manifold.jsonl (one row per market). Resumable: reruns skip done markets.
Usage: python3 scripts/calibration/fetch_manifold.py
"""
import json, os, sys, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

API = "https://api.manifold.markets/v0"
OUT = os.path.join(os.path.dirname(__file__), "../../data/calibration")
LIST = os.path.join(OUT, "manifold-markets.jsonl")
ROWS = os.path.join(OUT, "manifold.jsonl")
MIN_TRADERS = 15
DAY = 86400_000
HORIZONS = {"1d": 1, "1m": 30, "6m": 182, "1y": 365, "2y": 730}

def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "calibration-study"}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(2 ** i)
    raise RuntimeError("failed: " + url)

def list_markets():
    if os.path.exists(LIST) and os.path.getsize(LIST) > 0:
        return [json.loads(l) for l in open(LIST)]
    keep, before, n = [], None, 0
    while True:
        url = f"{API}/markets?limit=1000" + (f"&before={before}" if before else "")
        page = get(url)
        if not page: break
        n += len(page)
        for m in page:
            if (m.get("outcomeType") == "BINARY" and m.get("isResolved") and m.get("resolution") in ("YES", "NO")
                    and (m.get("uniqueBettorCount") or 0) >= MIN_TRADERS and m.get("resolutionTime")):
                keep.append({k: m.get(k) for k in ("id", "question", "url", "createdTime", "closeTime", "resolutionTime",
                                                   "resolution", "uniqueBettorCount", "volume", "token")})
        before = page[-1]["id"]
        print(f"scanned {n}, kept {len(keep)}", file=sys.stderr, flush=True)
    with open(LIST, "w") as f:
        for m in keep: f.write(json.dumps(m) + "\n")
    return keep

def prob_before(cid, t):
    bets = get(f"{API}/bets?contractId={cid}&beforeTime={int(t)}&limit=1")
    return bets[0]["probAfter"] if bets else None

def row(m):
    r = dict(m); life = m["resolutionTime"] - m["createdTime"]
    for k, d in HORIZONS.items():
        r["p_" + k] = prob_before(m["id"], m["resolutionTime"] - d * DAY) if life > d * DAY + 7 * DAY else None
    r["p_earliest"] = prob_before(m["id"], m["createdTime"] + 7 * DAY) if life >= 30 * DAY else None
    return r

def main():
    markets = list_markets()
    done = set()
    if os.path.exists(ROWS):
        done = {json.loads(l)["id"] for l in open(ROWS)}
    todo = [m for m in markets if m["id"] not in done and m.get("token") != "CASH"]
    print(f"{len(markets)} markets, {len(todo)} to fetch", file=sys.stderr)
    with open(ROWS, "a") as f, ThreadPoolExecutor(6) as ex:
        for i, r in enumerate(ex.map(row, todo)):
            f.write(json.dumps(r) + "\n")
            if i % 500 == 0: print(f"{i}/{len(todo)}", file=sys.stderr, flush=True); f.flush()

if __name__ == "__main__":
    main()
