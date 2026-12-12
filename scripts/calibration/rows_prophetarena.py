#!/usr/bin/env python3
"""Prophet Arena events + forecasts -> data/calibration/prophetarena-ask.jsonl (rows for run_bias.py).

One row per (Ask-recommended model, event, outcome): the model's FIRST forecast on the event (longest horizon),
resolved yes/no outcomes only. event_id = event slug (outcomes of one event resolve together; run_bias clusters
on it). question = event title (+ outcome name), so the shared AI keyword regex sees the event's subject.
Input: data/calibration/prophetarena/{events.jsonl, forecasts.jsonl[.gz]} from fetch_prophetarena.py.
"""
import gzip, json, os, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_prophetarena import ASK_MODELS  # noqa: E402  the model list shown on prophetarena.co/ask

D = os.path.join(HERE, "..", "..", "data", "calibration")
SRC = os.path.join(D, "prophetarena")
OUT = os.path.join(D, "prophetarena-ask.jsonl")


def lines(path):
    if os.path.exists(path):
        return open(path)
    return gzip.open(path + ".gz", "rt")


def main():
    ev = {}
    for l in lines(os.path.join(SRC, "events.jsonl")):
        e = json.loads(l)
        ev[e["slug"]] = e
    rows = []
    for l in lines(os.path.join(SRC, "forecasts.jsonl")):
        d = json.loads(l)
        e = ev[d["slug"]]
        res = {o["name"]: o["resolution"] for o in e["outcomes"]}
        first = {}
        for f in d["forecasts"]:
            if f["agent"] in ASK_MODELS and (f["agent"] not in first or f["received_at"] < first[f["agent"]]["received_at"]):
                first[f["agent"]] = f
        for agent, f in sorted(first.items()):
            for name, p in sorted((f["probabilities"] or {}).items()):
                r = res.get(name)
                if r not in ("yes", "no") or p is None:
                    continue
                rows.append({"id": "%s|%s|%s" % (d["slug"], name, agent), "event_id": d["slug"],
                             "question": "%s | %s" % (e["title"], name), "event_title": e["title"],
                             "category": e.get("category"), "agent": agent,
                             "resolution": "YES" if r == "yes" else "NO", "p_first": float(p)})
    rows.sort(key=lambda x: x["id"])
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote %d rows to %s" % (len(rows), OUT), file=sys.stderr)


if __name__ == "__main__":
    main()
