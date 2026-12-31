# TextFlow AI · MEU

This English and Arabic Streamlit application uses Gemini Flash-Lite to plan and perform up to five operations per request. It supports summaries, corrections, rewriting, classification and extraction.

## Windows quick start

Open TextFlow_AI in VS Code. On a fresh installation, run the following in PowerShell using Python 3.13.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set GEMINI_API_KEY locally in .env and keep GEMINI_MODEL set to gemini-3.1-flash-lite. Never commit .env. Start the app with the existing environment.

```powershell
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8521
```

Open http://127.0.0.1:8521, select a sample or enter text, and press Run agent. A live run sends the instruction and required text to Google. Use only non-sensitive data. Quotas depend on project settings. Keep this server local, since anyone with access can consume your quota.

## How planning works

Gemini receives the instruction alone for routing. Python validates the plan before execution. Version 0 stores the original. Each transformation saves a new version, while classification and extraction return separate fields. These analyses use the original unless the request names another version. For example, compare “Summarize and extract dates from the original” with “Summarize and extract dates from the summary.” Each result shows its input step. The TXT export includes step results and JSON includes structured fields and timings.

Prompt rules and schema checks cannot guarantee factual correctness or eliminate prompt injection. Verify results before relying on them.

## Testing

```powershell
.\.venv\Scripts\python -m pytest -q
```

The tests are offline. Running `python -m scripts.check_gemini` separately sends a live connection check. See [the evaluation guide](docs/README_P7.md) for the 30-case study, resume instructions and human scoring. The P6 document describes the earlier prototype.

## Task isolation revision

The router alone receives the full instruction. Each executor receives only its step constraints and the selected text version. A guard rejects common entity sections added to transformed prose. It is a heuristic and cannot detect every possible mixed response. In the UI, use the copy icon in the final text block. The TXT and JSON downloads retain the full execution record.

The historical evaluation_results folder and P7 documents describe the earlier version. Do not use those metrics for this revision. The current `python -m evaluation.evaluate`, `python -m evaluation.report` and `python -m evaluation.review` commands default to evaluation_isolated. To evaluate this revision separately, run `python -m evaluation.evaluate` with the same model and dataset, then `python -m evaluation.report` and `python -m evaluation.review`. Only `python -m evaluation.evaluate` sends live requests. Keep the archived T23 responses available for the offline regression suite.

## Project layout

Run commands from the project root with the virtual environment active.

- `app.py` launches the Streamlit UI. It uses `agent.py`, `prompts.py` and `exports.py`.
- `tests/` contains the offline suite. Run `python -m pytest -q`.
- `evaluation/` contains the benchmark dataset, runner, reports and human scoring tools.
- `scripts/` contains the live connection check and dataset builder. Running `python -m scripts.build_dataset` overwrites `evaluation/test_dataset.json`.
- `docs/` contains the [prototype](docs/P6_Prototype.md), [historical results](docs/P7_Testing_and_Evaluation.md) and [evaluation guide](docs/README_P7.md).
- `evaluation_results/` holds archived results used by regression tests. New evaluations write to `evaluation_isolated/`.
- `previews/` contains screenshots. `TextFlow_Learning/` contains separate exercises.
