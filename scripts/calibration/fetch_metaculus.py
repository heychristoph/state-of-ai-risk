#!/usr/bin/env python3
"""Build data/calibration/metaculus.jsonl: one row per resolved binary Metaculus question.

Run:  python3 -I scripts/calibration/fetch_metaculus.py

Why three sources: as of 2026-12 the unauthenticated Metaculus API returns question
metadata (open/close/resolve times, categories) but NULLs out `resolution` and
`aggregations.*.history` (community prediction history); /api/questions/<id>/,
/api/aggregation_explorer/ and /api/posts/<id>/download-data/ answer 401/403 without an
API token. So the row is assembled from public pieces:

  1. Community prediction (CP) history per question: the raw Metaculus dump published with
     Halawi, Zhang, Chen & Steinhardt (2024), "Approaching Human-Level Forecasting with
     Language Models" (huggingface.co/datasets/YuehHanChen/forecasting_raw, metaculus.json).
     It was scraped from the old Metaculus api2 (history up to 2024-01-11), dates at DAY
     resolution, CP = the old site's recency-weighted median, displayed range 1%..99%.
  2. Resolution: the dump's own resolution (1.0 / 0.0) where the question had resolved by
     the scrape; otherwise Metaculus's public /api/metaculus_track_record/ endpoint, whose
     score_scatter_plot lists (post_id, question_title, question_resolution) for every
     scored question. Annulled / ambiguous / unresolved questions are dropped.
  3. Times and categories: https://www.metaculus.com/api/posts/?ids=... (no auth needed).

Old api2 question ids equal the current post ids for single-question posts; the join is
checked by title similarity (title_sim) and rows whose titles clearly differ are dropped.

Resumable: every download is cached under data/calibration/.cache-metaculus/.
Stdlib only.
"""
import bisect
import datetime as dt
import difflib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "data", "calibration")
CACHE = os.path.join(OUT_DIR, ".cache-metaculus")
OUT = os.path.join(OUT_DIR, "metaculus.jsonl")
OFFICIAL_OUT = os.path.join(OUT_DIR, "metaculus-official-calibration-curve.json")

HF_URL = "https://huggingface.co/datasets/YuehHanChen/forecasting_raw/resolve/main/metaculus.json"
TRACK_URL = "https://www.metaculus.com/api/metaculus_track_record/"
POSTS_URL = "https://www.metaculus.com/api/posts/"
UA = "calibration-research-script/1.0 (stdlib urllib)"
BATCH = 40
SLEEP = 1.0

HORIZONS = {"1d": 1, "1m": 30, "6m": 182, "1y": 365, "2y": 730}


def http_get(url, tries=6):
    delay = 2.0
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                raise
            err = e
        except Exception as e:  # network errors
            err = e
        print(f"  retry {attempt + 1}/{tries} after error: {err}", file=sys.stderr)
        time.sleep(delay)
        delay = min(delay * 2, 60)
    raise RuntimeError(f"failed: {url}: {err}")


def cached(name, url):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        print(f"downloading {url}")
        data = http_get(url)
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    with open(path, "rb") as f:
        return json.loads(f.read())


def parse_ts(s):
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    s = re.sub(r"\.(\d{6})\d*", r".\1", s)
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def fetch_meta(ids):
    """Post metadata for ids, cached in batches in meta.jsonl (resumable)."""
    path = os.path.join(CACHE, "meta.jsonl")
    have = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                have[r["id"]] = r
    todo = [i for i in ids if i not in have]
    print(f"metadata: {len(have)} cached, {len(todo)} to fetch")
    with open(path, "a") as f:
        for k in range(0, len(todo), BATCH):
            chunk = todo[k:k + BATCH]
            q = urllib.parse.urlencode([("ids", i) for i in chunk] + [("limit", BATCH)])
            res = json.loads(http_get(POSTS_URL + "?" + q)).get("results", [])
            got = set()
            for p in res:
                q_ = p.get("question") or {}
                row = {
                    "id": p["id"],
                    "found": True,
                    "title": p.get("title"),
                    "status": p.get("status"),
                    "has_single_question": bool(p.get("question")),
                    "question_type": q_.get("type"),
                    "created_at": p.get("created_at"),
                    "open_time": p.get("open_time"),
                    "scheduled_close_time": p.get("scheduled_close_time"),
                    "actual_close_time": p.get("actual_close_time"),
                    "scheduled_resolve_time": p.get("scheduled_resolve_time"),
                    "actual_resolve_time": p.get("actual_resolve_time"),
                    "nr_forecasters": p.get("nr_forecasters"),
                    "categories": [c.get("name") for c in (p.get("projects") or {}).get("category", [])],
                    "tags": [c.get("name") for c in (p.get("projects") or {}).get("tag", [])],
                }
                have[row["id"]] = row
                got.add(row["id"])
                f.write(json.dumps(row) + "\n")
            for i in chunk:  # not returned (deleted / private): remember so we do not refetch
                if i not in got:
                    row = {"id": i, "found": False}
                    have[i] = row
                    f.write(json.dumps(row) + "\n")
            f.flush()
            print(f"  metadata {min(k + BATCH, len(todo))}/{len(todo)}")
            time.sleep(SLEEP)
    return have


def group_title(t):
    """'Group title (label)' -> 'Group title' (label may itself contain parentheses)."""
    t = (t or "").strip()
    if not t.endswith(")"):
        return t
    depth = 0
    for i in range(len(t) - 1, -1, -1):
        if t[i] == ")":
            depth += 1
        elif t[i] == "(":
            depth -= 1
            if depth == 0:
                return t[:i].strip()
    return t


def fetch_group_meta(missing, titles):
    """Old api2 ids that are not post ids are sub-questions of question groups; their ids
    survive as question ids inside the group post. Find the group post by title search.
    Cached in group_meta.jsonl; one search per distinct group title."""
    path = os.path.join(CACHE, "group_meta.jsonl")
    have, searched = {}, set()
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if "searched" in r:
                    searched.add(r["searched"])
                else:
                    have[r["id"]] = r
    todo = sorted({group_title(titles[i]) for i in missing if i not in have} - searched)
    print(f"group metadata: {len(have)} sub-questions cached, {len(todo)} group titles to search")
    with open(path, "a") as f:
        for k, gt in enumerate(todo):
            q = urllib.parse.urlencode({"search": gt[:200], "limit": 10})
            try:
                res = json.loads(http_get(POSTS_URL + "?" + q)).get("results", [])
            except Exception as e:
                print("  search failed:", gt[:60], e, file=sys.stderr)
                continue
            for p in res:
                g = p.get("group_of_questions")
                if not g:
                    continue
                for qq in g.get("questions", []):
                    row = {
                        "id": qq["id"],
                        "found": True,
                        "post_id": p["id"],
                        "title": f"{p.get('title')} ({qq.get('label')})",
                        "status": qq.get("status"),
                        "has_single_question": True,
                        "question_type": qq.get("type"),
                        "created_at": qq.get("created_at") or p.get("created_at"),
                        "open_time": qq.get("open_time"),
                        "scheduled_close_time": qq.get("scheduled_close_time"),
                        "actual_close_time": qq.get("actual_close_time"),
                        "scheduled_resolve_time": qq.get("scheduled_resolve_time"),
                        "actual_resolve_time": qq.get("actual_resolve_time"),
                        "nr_forecasters": p.get("nr_forecasters"),
                        "categories": [c.get("name") for c in (p.get("projects") or {}).get("category", [])],
                        "tags": [c.get("name") for c in (p.get("projects") or {}).get("tag", [])],
                    }
                    if row["id"] not in have:
                        have[row["id"]] = row
                        f.write(json.dumps(row) + "\n")
            f.write(json.dumps({"searched": gt}) + "\n")
            f.flush()
            if (k + 1) % 20 == 0 or k + 1 == len(todo):
                print(f"  group search {k + 1}/{len(todo)}")
            time.sleep(SLEEP)
    return have


def cp_at(dates, probs, target):
    """Last CP entry dated strictly before the calendar day of `target`.

    History dates have day resolution, so an entry dated D could be from any time on D;
    requiring D < date(target) guarantees no look-ahead.
    """
    if target is None:
        return None
    i = bisect.bisect_left(dates, target.date().isoformat())
    return probs[i - 1] if i > 0 else None


def main():
    os.makedirs(CACHE, exist_ok=True)
    dump = cached("halawi_raw_metaculus.json", HF_URL)
    track = cached("metaculus_track_record.json", TRACK_URL)

    with open(OFFICIAL_OUT, "w") as f:
        json.dump({
            "source": TRACK_URL,
            "fetched_note": "Metaculus's own calibration curve for the community prediction "
                            "(server code: binary questions resolved in the last 5 years, every "
                            "aggregate forecast weighted by the share of the question lifetime it "
                            "stood, questions that resolved before scheduled resolve excluded by "
                            "their filter, bot-aggregate questions excluded).",
            "calibration_curve": track.get("calibration_curve"),
        }, f, indent=1)

    tr = {}
    for x in track.get("score_scatter_plot", []):
        tr.setdefault(x["post_id"], []).append(x)

    tr_title = {}
    for x in track.get("score_scatter_plot", []):
        tr_title.setdefault(norm(x["question_title"]), []).append(x)

    cands = {}
    stats = {"dump_binary": 0, "no_history": 0, "res_dump": 0, "res_track": 0,
             "unresolved_or_annulled": 0, "track_ambiguous_group": 0}
    for r in dump:
        if r.get("question_type") != "binary":
            continue
        stats["dump_binary"] += 1
        m = re.search(r"/questions/(\d+)/?$", r.get("url") or "")
        if not m:
            continue
        qid = int(m.group(1))
        try:
            hist = json.loads(r.get("community_predictions") or "[]")
        except ValueError:
            hist = []
        hist = [(d, float(p)) for d, p in hist if isinstance(p, (int, float)) and 0 <= p <= 1]
        if not hist:
            stats["no_history"] += 1
            continue
        hist.sort(key=lambda t: t[0])  # stable: keeps within-day order
        res, src = None, None
        if str(r.get("is_resolved")) == "True" and str(r.get("resolution")) in ("1.0", "0.0"):
            res, src = ("YES" if str(r["resolution"]) == "1.0" else "NO"), "halawi_dump"
            stats["res_dump"] += 1
        elif str(r.get("is_resolved")) != "True":
            xs = tr.get(qid, [])
            if len(xs) != 1:  # maybe a group sub-question: unique exact (normalised) title match
                xs = tr_title.get(norm(r.get("question")), [])
            if len(xs) == 1 and xs[0]["question_resolution"] in ("yes", "no"):
                res, src = xs[0]["question_resolution"].upper(), "metaculus_track_record"
                stats["res_track"] += 1
            elif len(xs) > 1:
                stats["track_ambiguous_group"] += 1
        if res is None:
            stats["unresolved_or_annulled"] += 1
            continue
        # cross-check where both sources have it
        xs = tr.get(qid, [])
        agree = None
        if src == "halawi_dump" and len(xs) == 1 and xs[0]["question_resolution"] in ("yes", "no"):
            agree = xs[0]["question_resolution"].upper() == res
        cands[qid] = {"dump": r, "hist": hist, "res": res, "src": src, "agree": agree,
                      "track_title": xs[0]["question_title"] if len(xs) == 1 else None}

    meta = fetch_meta(sorted(cands))
    missing = [i for i in sorted(cands) if not meta[i].get("found")]
    gmeta = fetch_group_meta(missing, {i: cands[i]["dump"].get("question") for i in missing})
    for i in missing:
        if i in gmeta:
            meta[i] = gmeta[i]

    n_out = 0
    drop = {"no_meta": 0, "not_single_binary": 0, "not_resolved_status": 0, "title_mismatch": 0,
            "no_resolve_time": 0, "sources_disagree": 0}
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        for qid in sorted(cands):
            c = cands[qid]
            m = meta.get(qid)
            if not m or not m.get("found"):
                drop["no_meta"] += 1
                continue
            if not m["has_single_question"] or m["question_type"] != "binary":
                drop["not_single_binary"] += 1
                continue
            if m["status"] != "resolved":
                drop["not_resolved_status"] += 1
                continue
            if c["agree"] is False:
                drop["sources_disagree"] += 1
                continue
            sim = difflib.SequenceMatcher(None, norm(c["dump"].get("question")), norm(m["title"])).ratio()
            if sim < 0.5:
                drop["title_mismatch"] += 1
                continue
            t_open = parse_ts(m["open_time"])
            t_res = parse_ts(m["actual_resolve_time"])
            t_sclose = parse_ts(m["scheduled_close_time"])
            t_aclose = parse_ts(m["actual_close_time"])
            if t_res is None or t_open is None:
                drop["no_resolve_time"] += 1
                continue
            dates = [d for d, _ in c["hist"]]
            probs = [p for _, p in c["hist"]]
            last_hist = dates[-1]
            complete = c["src"] == "halawi_dump"  # question had resolved by scrape => full history

            def at(target):
                if target is None or target <= t_open:
                    return None  # question too young at that horizon
                if not complete and target.date().isoformat() > last_hist:
                    return None  # scrape predates the target time; CP then is unknown
                return cp_at(dates, probs, target)

            row = {
                "id": qid,
                "post_id": m.get("post_id", qid),
                "is_group_subquestion": "post_id" in m,
                "title": m["title"],
                "url": f"https://www.metaculus.com/questions/{m.get('post_id', qid)}/",
                "created_time": m["created_at"],
                "open_time": m["open_time"],
                "actual_resolve_time": m["actual_resolve_time"],
                "scheduled_close_time": m["scheduled_close_time"],
                "actual_close_time": m["actual_close_time"],
                "scheduled_resolve_time": m["scheduled_resolve_time"],
                "resolution": c["res"],
                "resolution_source": c["src"],
                "categories": m["categories"],
                "tags": m["tags"],
                "nr_forecasters": m["nr_forecasters"],
                "title_sim": round(sim, 3),
                "n_cp_points": len(probs),
                "cp_first_date": dates[0],
                "cp_last_date": last_hist,
            }
            for h, days in HORIZONS.items():
                row[f"p_{h}"] = at(t_res - dt.timedelta(days=days))
            for h, days in HORIZONS.items():
                row[f"p_close_{h}"] = at(t_sclose - dt.timedelta(days=days)) if t_sclose else None
            end = min([t for t in (t_aclose, t_sclose, t_res) if t is not None])
            open_days = (end - t_open).total_seconds() / 86400
            row["open_days"] = round(open_days, 2)
            row["p_earliest"] = at(t_open + dt.timedelta(days=7)) if open_days >= 30 else None
            f.write(json.dumps(row) + "\n")
            n_out += 1
    os.replace(tmp, OUT)
    stats["rows_written"] = n_out
    stats["dropped"] = drop
    with open(os.path.join(OUT_DIR, "metaculus-fetch-stats.json"), "w") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
