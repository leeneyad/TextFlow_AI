"""Build a blinded review sheet and score completed human ratings offline."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).parent
CRITERIA = ["faithfulness", "task_fulfillment", "language", "clarity"]


def prepare(folder, rows, cases):
    answers = [r for r in rows if r["status"] == "ok"]
    random.Random(42).shuffle(answers)
    mapping = {}
    with (folder / "human_review.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["review_id", "source", "request", "reference", "answer", *CRITERIA, "notes"])
        for i, row in enumerate(answers, 1):
            case = cases[row["id"]]
            data = row["output"]
            value = data["clarification"] or json.dumps(
                [{"task": s["task"], "result": s["result"]} for s in data["steps"]],
                ensure_ascii=False)
            code = f"R{i:03}"
            mapping[code] = [row["id"], row["variant"]]
            writer.writerow([code, case["source"], case["request"], case["reference"],
                             value, "", "", "", "", ""])
    (folder / "review_key.json").write_text(json.dumps(mapping, indent=2))


def score(folder):
    key = json.loads((folder / "review_key.json").read_text())
    totals = {"baseline": [], "custom": []}
    seen = set()
    with (folder / "human_review.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = row["review_id"]
            if code in seen or code not in key:
                raise ValueError("Unknown or repeated review ID")
            seen.add(code)
            values = [row[k].strip() for k in CRITERIA]
            if not any(values):
                continue
            if not all(v in ("0", "1", "2") for v in values):
                raise ValueError(f"{code} needs four ratings from 0 to 2.")
            totals[key[code][1]].append(sum(map(int, values)))
    if seen != set(key):
        raise ValueError("Missing review rows")
    return {v: {"rated": len(t), "quality_pct": round(100 * sum(t) / (8 * len(t)), 2)
                if t else None} for v, t in totals.items()}


if __name__ == "__main__":
    folder = ROOT.parent / "evaluation_isolated"
    rows = json.loads((folder / "raw_results.json").read_text(encoding="utf8"))
    cases = {c["id"]: c for c in json.loads((ROOT / "test_dataset.json").read_text(encoding="utf8"))}
    if len(rows) != 2 * len(cases):
        raise SystemExit("Finish both configurations before preparing the review.")
    if not (folder / "human_review.csv").exists():
        prepare(folder, rows, cases)
    result = json.dumps(score(folder), indent=2)
    (folder / "human_scores.json").write_text(result)
    print(result)
