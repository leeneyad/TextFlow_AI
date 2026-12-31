"""Generate a paired comparison from recorded data without making API calls."""
import json
from pathlib import Path
from statistics import median

from evaluation.evaluate import summarize

FOLDER = Path(__file__).resolve().parents[1] / "evaluation_isolated"
METRICS = [
    ("Completed runs", "completed"),
    ("Execution success (%)", "execution_success_pct"),
    ("Exact task routing (%)", "task_routing_accuracy_pct"),
    ("Classification cases", "classification_cases"),
    ("Classification accuracy (%)", "classification_accuracy_pct"),
    ("Expected extractions", "expected_extractions"),
    ("Valid extractions", "valid_extractions"),
    ("Exact entity sets (%)", "entity_exact_match_pct"),
    ("Micro precision (%)", "entity_micro_precision_pct"),
    ("Micro recall (%)", "entity_micro_recall_pct"),
    ("Micro F1 (%)", "entity_micro_f1_pct"),
    ("Mean successful time (s)", "mean_successful_seconds"),
    ("Median successful time (s)", "median_seconds"),
]


def report(folder):
    rows = json.loads((folder / "raw_results.json").read_text(encoding="utf8"))
    variants = ("baseline", "custom")
    paired = set.intersection(*[{r["id"] for r in rows if r["variant"] == v} for v in variants])
    log = folder / "interruptions.log"
    interruptions = log.read_text().splitlines() if log.exists() else []
    model = json.loads((folder / "metrics.json").read_text())["model"]
    lines = ["# TextFlow AI · Live comparison", "",
             f"{len(paired)} of 30 paired cases · {len(rows)} stored runs · interruptions recorded: {len(interruptions)}",
             "", f"Both variants use {model}, temperature 0.2, identical schemas, system rules and controller. "
             "Only the routing and operation prompts differ. Order alternates by case. "
             "These tables include only cases with records for both variants. "
             "An em dash means insufficient observations. Timing includes SDK retries and excludes between-run pauses.",
             "", "Interrupted attempts are logged separately and excluded from the paired tables. "
             "Execution success counts a completed clarification as a response. Routing compares task order and clarification status. "
             "Entity scores use normalized names, dates, locations and organizations on valid extractions. "
             "One run per condition on synthetic data cannot establish general superiority.", ""]
    attempts = len(rows) + len(interruptions)
    if attempts:
        completed = sum(r["status"] == "ok" for r in rows)
        lines += [f"Including interrupted runs, {completed}/{attempts} attempts completed "
                  f"({100 * completed / attempts:.2f}%). Internal SDK retries stay within a single attempt.", ""]
    for lang in ("All", "EN", "AR"):
        group = [r for r in rows if r["id"] in paired and lang in ("All", r["language"])]
        scores = [summarize([r for r in group if r["variant"] == v]) for v in variants]
        for v, summary in zip(variants, scores):
            times = [r["seconds"] for r in group if r["variant"] == v and r["status"] == "ok"]
            summary["median_seconds"] = round(median(times), 3) if times else None
        lines += [f"## {lang} · {len(group)//2} pairs", "",
                  "| Measure | Baseline | Custom |", "|---|---:|---:|"]
        for label, key in METRICS:
            a, b = [s[key] if s[key] is not None else "—" for s in scores]
            lines.append(f"| {label} | {a} | {b} |")
        lines.append("")
    lines += ["## Cases to inspect", ""]
    issues = [r for r in rows if not r["route_correct"] or r["category_correct"] is False
              or r["entity_exact"] is False]
    for r in issues:
        lines.append(f"- {r['id']} ({r['variant']}) · {r['status']} · route {r['route_correct']} · "
                     f"category {r['category_correct']} · entity match {r['entity_exact']}")
    if not issues:
        lines.append("No automated mismatches among stored runs so far.")
    lines += ["", "## Human assessment", "", "Run python -m evaluation.review to calculate scores from human ratings. "
              "Blank ratings are missing observations and never count as zero."]
    (folder / "comparison.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    report(FOLDER)
