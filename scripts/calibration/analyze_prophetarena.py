#!/usr/bin/env python3
"""Low-probability and AI-domain calibration of Prophet Arena forecasters.

Input: data/calibration/prophetarena/{events.jsonl,forecasts.jsonl} (see fetch_prophetarena.py)
Output: data/calibration/summary-prophetarena.json + a printed table.

Unit = one (forecast, outcome) pair, keeping each agent's latest forecast per event window
(the company's ECE pools the same pairs). Outcomes inside a multi-outcome event are correlated
and one event can have several windows, so Wilson intervals are too narrow; n_events is
reported next to n for that reason. A second pass keeps only each agent's FIRST forecast
per event (longest horizon) as a sensitivity check.
"""
import json, math, os, re, sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "calibration")
D = os.path.join(ROOT, "prophetarena")
BINS = [("0-1%", 0, .01), ("1-2%", .01, .02), ("2-5%", .02, .05), ("5-10%", .05, .10),
        ("<2%", 0, .02), ("<10%", 0, .10), ("10-100%", .10, 1.0001)]
AI_RE = re.compile(r"\b(A\.?I\.?|artificial intelligence|OpenAI|Anthropic|ChatGPT|GPT(-?\d[\w.]*)?|Claude|LLMs?|AGI|xAI|Grok|"
                   r"DeepMind|Nvidia|DeepSeek|language model|superintelligence|data ?cent(er|re)s?|Mistral|Llama)\b")
TECH_CATS = {"Science and Technology", "Tech"}
# models offered as "recommended" on prophetarena.co/ask (12 Dec 2026)
ASK_MODELS = {"platform/gemini-4-argon", "platform/gpt-6-1-sol", "platform/claude-fable-5-1",
              "platform/oc-gemini-4-argon", "platform/oc-gpt-6-1-sol", "platform/oc-claude-fable-5-1"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def table(rows):
    out = {}
    for name, lo, hi in BINS:
        sel = [r for r in rows if lo <= r[0] < hi]
        n = len(sel)
        k = sum(r[1] for r in sel)
        w = wilson(k, n)
        out[name] = {"n": n, "n_events": len({r[2] for r in sel}), "yes": k,
                     "mean_forecast": sum(r[0] for r in sel) / n if n else None,
                     "observed": k / n if n else None, "wilson95": w}
    return out


def main():
    ev = {}
    for l in open(os.path.join(D, "events.jsonl")):
        e = json.loads(l)
        ev[e["slug"]] = e
    groups = defaultdict(lambda: defaultdict(list))  # variant -> group -> rows
    ai_titles = set()
    for l in open(os.path.join(D, "forecasts.jsonl")):
        d = json.loads(l)
        e = ev[d["slug"]]
        res = {o["name"]: o["resolution"] for o in e["outcomes"]}
        is_ai = bool(AI_RE.search(e["title"] + " " + (e.get("criteria") or "")))
        is_tech = e["category"] in TECH_CATS
        if is_ai:
            ai_titles.add(e["title"])
        by = defaultdict(dict)  # agent -> window -> latest forecast
        for f in d["forecasts"]:
            cur = by[f["agent"]].get(f["window"])
            if cur is None or f["received_at"] > cur["received_at"]:
                by[f["agent"]][f["window"]] = f
        for agent, wins in by.items():
            if agent == "arena-baselines/naive-crowd":
                gs = ["market_crowd_snapshot"]
            elif agent.startswith("arena-baselines/"):
                continue
            elif agent.startswith("platform/"):
                gs = ["platform_all", "platform_agentic" if agent.startswith("platform/oc-") else "platform_fixed_context"]
                if agent in ASK_MODELS:
                    gs.append("ask_recommended_models")
                gs.append("model:" + agent)
            else:
                gs = ["external_entrants"]
            ordered = sorted(wins.values(), key=lambda f: f["received_at"])
            for vi, fs in (("all_windows", ordered), ("first_forecast", ordered[:1])):
                for f in fs:
                    for name, p in (f["probabilities"] or {}).items():
                        r = res.get(name)
                        if r not in ("yes", "no") or p is None:
                            continue
                        row = (float(p), 1 if r == "yes" else 0, d["slug"])
                        for g in gs:
                            groups[vi][g + "|all"].append(row)
                            if is_ai:
                                groups[vi][g + "|ai_keyword"].append(row)
                            if is_tech:
                                groups[vi][g + "|scitech_category"].append(row)
                            if not is_ai and not is_tech:
                                groups[vi][g + "|other"].append(row)
    summary = {"source": "https://api.prophetarena.co/api/v1/events/{slug}/forecasts", "n_resolved_events": len(ev),
               "ai_keyword_event_titles": sorted(ai_titles), "variants": {}}
    for vi, gd in groups.items():
        summary["variants"][vi] = {g: table(rows) for g, rows in gd.items()}
    json.dump(summary, open(os.path.join(ROOT, "summary-prophetarena.json"), "w"), indent=1)
    show = [a for a in sys.argv[1:]] or ["platform_all", "platform_fixed_context", "platform_agentic",
                                           "ask_recommended_models", "market_crowd_snapshot", "external_entrants"]
    for vi in ("all_windows", "first_forecast"):
        print("=====", vi)
        for g in show:
            for sl in ("all", "ai_keyword", "scitech_category", "other"):
                t = summary["variants"][vi].get(g + "|" + sl)
                if not t:
                    continue
                print("--", g, sl)
                for b, x in t.items():
                    if x["n"]:
                        print("  %-8s n=%6d ev=%4d mean=%.4f obs=%.4f CI=[%.4f,%.4f]" % (
                            b, x["n"], x["n_events"], x["mean_forecast"], x["observed"], *x["wilson95"]))
    print("AI-keyword events:", len(ai_titles))


if __name__ == "__main__":
    main()
