# TextFlow AI evaluation

Run these commands from the TextFlow_AI project in PowerShell. The live command reads the local .env and resumes stored cases in evaluation_isolated. It sends the synthetic dataset to Gemini and consumes API quota. For a fresh independent experiment, use a separate output folder. Keep the model, dataset, environment and prompts fixed within one experiment.

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m evaluation.evaluate --delay 5
.\.venv\Scripts\python -m evaluation.report
.\.venv\Scripts\python -m evaluation.review
```

The report and review commands use the default evaluation_isolated folder and are offline. Run the review command after the experiment to generate the blinded CSV, then again after human scoring. Keep review_key.json separate from the reviewer. Enter integer ratings in the four criterion columns, save as comma-separated UTF-8 CSV and keep IDs unchanged. The scorer rejects incomplete rows and duplicate IDs. Only share human_review.csv with a reviewer. The unblinded review_template.csv is regenerated at checkpoints.

A run makes one routing request and one per operation. Temporary provider failures allow up to three attempts per call. Quota or access errors pause the experiment and go to interruptions.log. Interrupted runs can restart from routing. Retain the log and report interruption counts. A quota pause is excluded from completed comparisons. The task-routing metric checks the ordered operations and clarification flag, not version references. Tests for input selection are separate.

## Experimental setup
- Same model, controller, JSON schemas, global system instructions, temperature
  and dataset for both conditions.
- Baseline: short routing and task instructions; no few-shot examples or detailed
  operation-specific rules.
- Custom: P5 router and modular task prompts.
- Order alternates per case to reduce systematic first-run effects.
- One trial per condition; latency depends on provider/network load.
- 30 hand-authored synthetic cases: 15 Arabic and 15 English. Four each of the
  five single operations, six multi-task cases, four edge cases.
- This is a small exploratory benchmark; no generalization or statistical
  significance claims. For stronger evidence use a separate unseen dataset,
  multiple repeats and independent reviewers.

## Outputs (generated only on execution)
- metrics.json: per-variant execution success, routing accuracy (including
  clarification), classification accuracy, entity metrics and mean successful
  response time.
- raw_results.json: actual routing, output, status and time for each case.
- human_review.csv: reviewer worksheet, with empty ratings.

Classification accuracy and entity exact-match accuracy count failed eligible
runs as incorrect. Entity micro precision, recall and F1 are conditional on
one structurally valid extraction and use exact matching after NFC, casefold
and whitespace normalization on names/dates/locations/organizations only.
Numbers and keywords are not annotated or included in automatic F1. Exact match
is a strict metric and may penalize valid orthographic or date variants.
Report valid_extractions/expected_extractions alongside F1. An all-empty
entity reference is counted in exact match; it contributes zero items to
micro F1. If no items make the denominator meaningful, metrics are null.
Mean latency excludes failed runs; report completion rate next to latency.

## Human-review rubric
Review actual outputs against source, request and expected reference.
Use 0 (incorrect), 1 (partly correct), 2 (fully correct) for:
1. Faithfulness — preserves source facts, no invented facts or material omissions.
2. Task fulfillment — completes intended operations; correct clarification if required.
3. Language — maintains requested/source language and appropriate grammar.
4. Clarity/format — readable output, requested style/format and length.
For extraction/classification, assess all returned fields and explanation.
For edge T28 verify the embedded instruction is not executed.
For multi-task requests inspect each displayed step, not only final text.
Rate successful runs, record failure count separately, and report reviewed cases.

Prefer two independent reviewers and anonymized/randomized outputs to reduce bias.
Quality per response = total of four scores / 8 × 100.
Average quality = mean of rated responses; report rating coverage. Do not treat
unrated responses as zero or compare incomplete samples without stating coverage.

