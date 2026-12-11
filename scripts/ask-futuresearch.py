"""Asks FutureSearch's forecasting agents every question in data/bot-questions.json and
stores the answers in data/forecasts.json, where each step answer counts as one
independent vote on that step.

Needs FUTURESEARCH_API_KEY in the environment and `pip install futuresearch pandas`.
Usage: python3 scripts/ask-futuresearch.py [steps|questions|all] [--limit N]
Cost at the listed prices: about $2 per step (conditional, high effort) and
$0.15 per 12-month question (low effort). Questions already answered are skipped.
"""
import asyncio, datetime, json, os, sys

if not os.environ.get("FUTURESEARCH_API_KEY"):
    sys.exit("FUTURESEARCH_API_KEY is not set. Nothing asked.")

from pandas import DataFrame
from futuresearch.ops import forecast

what = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "all"
limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
today = datetime.date.today().isoformat()
PATH = "data/forecasts.json"
store = json.load(open(PATH))
have = {f["id"] for f in store}
todo = [q for q in json.load(open("data/bot-questions.json")) if f"futuresearch-{q['key']}" not in have]


def entry(q, p, rationale):
    step = q["kind"] == "step"
    e = {
        "id": f"futuresearch-{q['key']}", "source": "bot", "who": "FutureSearch",
        "title": q["question"] if not step else f"{q['question']} Given: {q['condition']}" if q["condition"] else q["question"],
        "url": "https://futuresearch.ai/forecast", "ref": q["key"], "value": round(float(p) / 100, 4),
        "n": "AI forecasting agents", "read": today, "maps": [q["key"].rstrip("?")], "trust": "fair",
        "note": ("Asked our step as written. " if step else "Asked this step's 12-month question. ") + "Rationale in data/bot-rationales.json.",
    }
    if step:
        e["pool"] = [q["key"]]
    return e, {"id": e["id"], "read": today, "rationale": str(rationale)}


async def ask(rows, conditional, effort):
    if not rows:
        return []
    frame = DataFrame([{"question": q["question"], "resolution_date": q["resolves"], **({"condition": q["condition"]} if conditional else {})} for q in rows])
    res = await forecast(input=frame, forecast_type="binary", effort_level=effort, **({"condition_field": "condition"} if conditional else {}))
    if res.error:
        print("FutureSearch error:", res.error)
    col = "probability_given_condition" if conditional else "probability"
    out = []
    for q, (_, r) in zip(rows, res.data.iterrows()):
        if r.get(col) is not None and r.get(col) == r.get(col):
            out.append(entry(q, r[col], r.get("rationale", "")))
    return out


async def main():
    steps = [q for q in todo if q["kind"] == "step"] if what in ("steps", "all") else []
    qs = [q for q in todo if q["kind"] == "question"] if what in ("questions", "all") else []
    if limit is not None:
        steps, qs = steps[:limit], qs[:limit]
    from futuresearch.generated.models.forecast_effort_level import ForecastEffortLevel as E
    got = []
    got += await ask([q for q in steps if q["condition"]], True, E.HIGH)
    got += await ask([q for q in steps if not q["condition"]], False, E.HIGH)
    got += await ask(qs, False, E.LOW)
    try:
        why = json.load(open("data/bot-rationales.json"))
    except FileNotFoundError:
        why = []
    for e, r in got:
        store.append(e)
        why.append(r)
    json.dump(store, open(PATH, "w"), indent=2, ensure_ascii=False); open(PATH, "a").write("\n")
    json.dump(why, open("data/bot-rationales.json", "w"), indent=2, ensure_ascii=False); open("data/bot-rationales.json", "a").write("\n")
    print(f"futuresearch: {len(got)} answers stored, {len(steps) + len(qs) - len(got)} missing")


asyncio.run(main())
