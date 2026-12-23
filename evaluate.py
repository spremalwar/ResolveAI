"""Synthetic regression checks. Run from repository root."""

import json
import sys
from collections import Counter
from time import perf_counter

from engine import GUIDES, read, triage


def evaluate():
    labels = {g["id"]: g["queue"] for g in GUIDES}
    counts = Counter()
    errors = []
    confusion = []
    start = perf_counter()
    for row in read("eval.csv"):
        t, g = row["text"], row["guide"]
        r = triage(t)
        actual = r["source"] or ""
        if g:
            counts["supported"] += 1
            confusion.append((labels[g], r["queue"]))
            counts["queue_correct"] += labels[g] == r["queue"]
            counts["hit_at_3"] += g in [x["id"] for x in r["hits"]]
            counts["correct_drafts"] += g == actual
        else:
            counts["unsupported"] += 1
            counts["correct_reviews"] += not actual
        if g != actual:
            errors.append([t, g or "review", actual or "review", r["reason"]])
        counts["drafts"] += bool(actual)
    f1 = []
    for q in sorted(set(labels.values())):
        tp = confusion.count((q, q))
        denom = sum((a == q) + (b == q) for a, b in confusion)
        f1.append(2 * tp / denom if denom else 0)
    counts["macro_f1"] = round(sum(f1) / len(f1), 4)
    if "--track" in sys.argv:
        import mlflow

        mlflow.set_experiment("ResolveAI")
        with mlflow.start_run():
            mlflow.log_params(
                {"model": "NB", "corpus": "v1", "cutoff": 0.22, "gap": 0.07}
            )
            mlflow.log_metrics(dict(counts, total_ms=(perf_counter() - start) * 1000))
            mlflow.log_artifacts("data")
    print(json.dumps({"counts": counts, "errors": errors}, indent=2))


if __name__ == "__main__":
    evaluate()
