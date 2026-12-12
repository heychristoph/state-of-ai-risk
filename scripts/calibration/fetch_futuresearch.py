#!/usr/bin/env python3
"""FutureSearch BTF-3 binary questions -> data/calibration/futuresearch.jsonl (one row per resolved question).

Source: https://huggingface.co/datasets/futuresearch-ai/BTF-3 (btf3_binary_questions_and_forecasts.parquet):
FutureSearch's own 'SOTA' forecaster on its own past-casting benchmark, questions resolving 30-60 days after the
forecast date. Self-reported data. Row fields: id, question, resolution (YES/NO), p_btf (SOTA forecast, 0-1).
Needs pandas + pyarrow (parquet); the rest of the pipeline is stdlib.
"""
import json, os, sys, tempfile, urllib.request

URL = ("https://huggingface.co/datasets/futuresearch-ai/BTF-3/resolve/main/"
       "btf3_binary_questions_and_forecasts.parquet")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "calibration", "futuresearch.jsonl")


def main():
    import pandas as pd
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "btf3.parquet")
        urllib.request.urlretrieve(URL, path)
        df = pd.read_parquet(path)
    rows = []
    for _, r in df.iterrows():
        p, y = r["sota_forecast_probability"], r["resolution"]
        if p is None or y is None or p != p or y != y or y not in (0.0, 1.0):
            continue
        rows.append({"id": str(r["question_id"]), "question": r["question"],
                     "resolution": "YES" if y == 1.0 else "NO", "p_btf": round(float(p) / 100.0, 6),
                     "present_date": r["present_date"], "expected_resolution_date": r["expected_resolution_date"]})
    rows.sort(key=lambda x: x["id"])
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote %d rows to %s" % (len(rows), OUT), file=sys.stderr)


if __name__ == "__main__":
    main()
