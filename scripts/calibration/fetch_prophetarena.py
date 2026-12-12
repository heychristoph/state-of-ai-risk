#!/usr/bin/env python3
"""Fetch resolved Prophet Arena events + every public per-event forecast.

Source (public, no key): https://api.prophetarena.co/api/v1
  GET /events?status=resolved&limit=200&cursor=...   -> events with outcome resolutions
  GET /events/{slug}/forecasts                        -> every agent's probabilities
  GET /api/scoring/calibration?predictor=X&num_bins=25 -> company-computed reliability bins
Output (data/calibration/prophetarena/):
  events.jsonl            one resolved event per line
  forecasts.jsonl         one line per event: {slug, forecasts:[{agent,track,window,received_at,probabilities}]}
  official-calibration.json  company bins (25 bins) per predictor
Resumable: re-running skips events already in forecasts.jsonl. Rationale text is dropped.
Usage: python3 scripts/calibration/fetch_prophetarena.py [--refresh-events]
"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error

BASE = "https://api.prophetarena.co/api"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "calibration", "prophetarena")
UA = {"User-Agent": "Mozilla/5.0 (calibration-research)"}


def get(path, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                rem = r.headers.get("ratelimit-remaining")
                reset = r.headers.get("ratelimit-reset")
                body = json.loads(r.read())
            if rem is not None and int(rem) < 5:
                time.sleep(float(reset or 10) + 1)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            wait = float(e.headers.get("retry-after") or e.headers.get("ratelimit-reset") or 5 * (i + 1))
            time.sleep(min(wait + 1, 90))
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError("failed: " + path)


def main():
    os.makedirs(OUT, exist_ok=True)
    ev_path = os.path.join(OUT, "events.jsonl")
    if "--refresh-events" in sys.argv or not os.path.exists(ev_path):
        events, cursor = [], None
        while True:
            q = {"status": "resolved", "limit": 200}
            if cursor:
                q["cursor"] = cursor
            page = get("/v1/events?" + urllib.parse.urlencode(q))
            events += page["data"]
            cursor = page.get("next_cursor")
            print("events", len(events), file=sys.stderr)
            if not cursor or not page["data"]:
                break
        with open(ev_path, "w") as f:
            for e in events:
                f.write(json.dumps(e) + "\n")
    events = [json.loads(l) for l in open(ev_path)]

    fc_path = os.path.join(OUT, "forecasts.jsonl")
    done = set()
    if os.path.exists(fc_path):
        for l in open(fc_path):
            try:
                done.add(json.loads(l)["slug"])
            except Exception:
                pass
    with open(fc_path, "a") as f:
        for i, e in enumerate(events):
            if e["slug"] in done:
                continue
            fc = get("/v1/events/%s/forecasts" % urllib.parse.quote(e["slug"], safe="")) or []
            slim = [{k: x.get(k) for k in ("agent", "name", "track", "window", "received_at", "probabilities")} for x in fc]
            f.write(json.dumps({"slug": e["slug"], "forecasts": slim}) + "\n")
            f.flush()
            if i % 200 == 0:
                print("forecasts", i, len(events), file=sys.stderr)

    # company-computed reliability bins (max resolution the endpoint allows = 25 bins)
    preds = get("/scoring/predictors?include_agents=true&per_page=500&include_streams=false")["data"]
    names = [m["name"] for k in preds if isinstance(preds[k], list) for m in preds[k] if isinstance(m, dict) and "name" in m]
    names += ["market-baseline"]
    off = {}
    for n in sorted(set(names)):
        try:
            r = get("/scoring/calibration?num_bins=25&predictor=" + urllib.parse.quote(n), tries=2)
        except RuntimeError:
            r = None  # some predictors have no calibration payload
        if r and r.get("data"):
            off[n] = r["data"]
    json.dump({"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "predictors": off},
              open(os.path.join(OUT, "official-calibration.json"), "w"))
    print("done", len(events), "events;", len(off), "official calibration curves", file=sys.stderr)


if __name__ == "__main__":
    main()
