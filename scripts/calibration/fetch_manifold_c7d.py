"""Supplement to fetch_manifold.py: probability 7 days after creation for EVERY kept market that was still
unresolved at day 7 (fetch_manifold.py's p_earliest only covers markets that lived >= 30 days, which drops
markets that resolved early and so conditions on the future).

Reads data/calibration/manifold.jsonl, writes data/calibration/manifold-c7d.jsonl: the same rows plus p_c7d.
For markets with life >= 30 days p_c7d = p_earliest (same definition, already fetched); for markets with
7 days < life < 30 days it is fetched here. Resumable (cache in manifold-c7d-cache.jsonl).
Usage: python3 -I scripts/calibration/fetch_manifold_c7d.py
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_manifold import OUT, ROWS, DAY, prob_before

CACHE = os.path.join(OUT, "manifold-c7d-cache.jsonl")
DEST = os.path.join(OUT, "manifold-c7d.jsonl")

def main():
    rows = [json.loads(l) for l in open(ROWS)]
    cache = {}
    if os.path.exists(CACHE):
        for l in open(CACHE):
            d = json.loads(l); cache[d["id"]] = d["p_c7d"]
    todo = [r for r in rows if 7 * DAY < r["resolutionTime"] - r["createdTime"] < 30 * DAY and r["id"] not in cache]
    print(f"{len(rows)} rows, {len(todo)} to fetch", file=sys.stderr)
    with open(CACHE, "a") as f, ThreadPoolExecutor(6) as ex:
        for i, (r, p) in enumerate(zip(todo, ex.map(lambda r: prob_before(r["id"], r["createdTime"] + 7 * DAY), todo))):
            cache[r["id"]] = p
            f.write(json.dumps({"id": r["id"], "p_c7d": p}) + "\n")
            if i % 500 == 0: print(f"{i}/{len(todo)}", file=sys.stderr, flush=True); f.flush()
    with open(DEST, "w") as f:
        for r in rows:
            life = r["resolutionTime"] - r["createdTime"]
            r["p_c7d"] = r.get("p_earliest") if life >= 30 * DAY else cache.get(r["id"]) if life > 7 * DAY else None
            f.write(json.dumps(r) + "\n")

if __name__ == "__main__":
    main()
