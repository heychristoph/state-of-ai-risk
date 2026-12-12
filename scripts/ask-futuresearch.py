"""Asks FutureSearch's forecasting agents the one headline question in data/bot-questions.json and
stores the answer in data/forecasts.json, where it counts as one source in the headline average.

Needs FUTURESEARCH_API_KEY in the environment and `pip install futuresearch pandas`.
Usage: python3 scripts/ask-futuresearch.py
Skipped if already answered.
"""
import asyncio, datetime, json, os, sys

if not os.environ.get("FUTURESEARCH_API_KEY"):
    sys.exit("FUTURESEARCH_API_KEY is not set. Nothing asked.")

from pandas import DataFrame
from futuresearch.ops import forecast
from futuresearch.generated.models.forecast_effort_level import ForecastEffortLevel as E

today = datetime.date.today().isoformat()
PATH, WHY = "data/forecasts.json", "data/bot-runs.json"
store = json.load(open(PATH))
have = {f["id"] for f in store}
todo = [q for q in json.load(open("data/bot-questions.json")) if f"futuresearch-{q['key']}" not in have]


async def main():
    if not todo:
        sys.exit("futuresearch: already answered. Nothing asked.")
    frame = DataFrame([{"question": q["question"], "resolution_criteria": q["resolution_criteria"] + "\n" + q["fine_print"], "resolution_date": q["resolves"], "background": q["background"]} for q in todo])
    res = await forecast(input=frame, forecast_type="binary", effort_level=E.HIGH)
    if res.error:
        print("FutureSearch error:", res.error)
    try:
        why = json.load(open(WHY))
    except FileNotFoundError:
        why = []
    got = 0
    for q, (_, r) in zip(todo, res.data.iterrows()):
        p = r.get("probability")
        if p is None or p != p:
            continue
        e = {
            "id": f"futuresearch-{q['key']}", "source": "bot", "who": "FutureSearch", "title": q["question"],
            "url": "https://futuresearch.ai/forecast", "ref": q["key"], "value": round(float(p) / 100, 4),
            "n": "AI forecasting agents", "read": today, "maps": ["headline"], "trust": "fair",
            "note": "Asked the 10-year question directly.", "event": "AI causes an existential catastrophe", "pool": ["headline"],
        }
        store.append(e)
        why.append({"id": e["id"], "bot": "futuresearch", "date": today, "model": "FutureSearch", "value": e["value"], "setup": e["n"], "research": "", "answer": str(r.get("rationale", ""))})
        got += 1
    json.dump(store, open(PATH, "w"), indent=2, ensure_ascii=False); open(PATH, "a").write("\n")
    json.dump(why, open(WHY, "w"), indent=2, ensure_ascii=False); open(WHY, "a").write("\n")
    print(f"futuresearch: {got} answers stored, {len(todo) - got} missing")


asyncio.run(main())
