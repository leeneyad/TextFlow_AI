"""Network-free integration checks for retries, exports and evaluation."""
import csv
import json
from pathlib import Path

import httpx
import pytest
from google.genai.errors import APIError

from agent import GeminiBackend, run_agent, FIELDS
from evaluation.evaluate import counts, evaluate_case, summarize
from exports import result_text
from evaluation.review import prepare, score
from tests.test_agent import FakeBackend, route


@pytest.mark.parametrize("codes", [[503, 200], [503, 503, 503], [429], [403]])
def test_retry_policy(monkeypatch, codes):
    calls = []
    def send(client, request, **kwargs):
        code = codes[len(calls)]
        calls.append(code)
        payload = {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]} if code == 200 else {
            "error": {"code": code, "message": "offline simulation"}}
        return httpx.Response(code, json=payload, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    backend = GeminiBackend("offline-placeholder", "gemini-3.1-flash-lite")
    try:
        if codes[-1] == 200:
            assert backend.generate("Test", {}) == "OK"
        else:
            with pytest.raises(APIError):
                backend.generate("Test", {})
        assert calls == codes
    finally:
        backend.client.close()


def test_export_preserves_all_results():
    info = {f: [] for f in FIELDS}
    info["names"] = ["ليلى"]
    backend = FakeBackend(route(["extract", "rewrite"]), json.dumps(info), "نص جديد")
    data = run_agent(backend, "استخرج ثم أعد الصياغة", "ليلى")
    assert "ليلى" in result_text(data) and "نص جديد" in result_text(data)


def test_micro_scores_and_missing_results():
    assert counts({"names": ["A", "B"]}, {"names": ["a", "C"]}) == (1, 1, 1)
    case = dict(id="mock", language="AR", group="extract", request="extract",
                source="A", expected_tasks=["extract"], reference="A",
                expected_entities={"names": ["A"]}, expected_clarification=False)
    failure = evaluate_case(case, FakeBackend("invalid"))
    assert failure["status"] == "error:AgentError"
    assert summarize([failure])["entity_micro_f1_pct"] is None
    good = dict(failure, status="ok", entity_counts=(2, 1, 2), entity_exact=False)
    metrics = summarize([good, failure])
    assert metrics["entity_micro_precision_pct"] == 66.67
    assert metrics["entity_micro_recall_pct"] == 50
    assert metrics["entity_micro_f1_pct"] == 57.14
    assert metrics["execution_success_pct"] == 50


def test_blind_ratings(tmp_path):
    rows = [dict(id="T", variant="custom", status="ok", output={"clarification": "Which?", "steps": []})]
    prepare(tmp_path, rows, {"T": dict(request="?", source="abc", reference="clarify")})
    assert score(tmp_path)["custom"]["quality_pct"] is None
    path = tmp_path / "human_review.csv"
    with path.open(encoding="utf-8-sig") as f:
        sheet = list(csv.reader(f))
    assert "variant" not in sheet[0]
    sheet[1][5:9] = ["2", "2", "1", "1"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(sheet)
    assert score(tmp_path)["custom"]["quality_pct"] == 75


def test_dataset_balance():
    cases = json.loads((Path(__file__).resolve().parents[1] / "evaluation" / "test_dataset.json").read_text(encoding="utf8"))
    assert len({c["id"] for c in cases}) == len(cases) == 30
    for language in ("AR", "EN"):
        assert sum(c["language"] == language for c in cases) == 15

@pytest.mark.parametrize("variant", ["baseline", "custom"])
def test_full_evaluation_pipeline_offline(variant):
    """The answers here are scripted from labels. Never report them as measured scores."""
    from unittest.mock import Mock
    from evaluation.evaluate import Baseline, write_outputs
    cases = json.loads((Path(__file__).resolve().parents[1] / "evaluation" / "test_dataset.json").read_text(encoding="utf8"))
    backend_type = Baseline if variant == "baseline" else GeminiBackend
    backend = backend_type.__new__(backend_type)
    backend.client = Mock()
    backend.model = "offline"
    rows = []
    for case in cases:
        tasks = case["expected_tasks"]
        replies = [route(tasks, case["expected_clarification"])]
        for task in tasks:
            if task == "classify":
                replies.append(json.dumps({"category": case["expected_category"], "reason": "fixture"}))
            elif task == "extract":
                replies.append(json.dumps({f: case["expected_entities"].get(f, []) for f in FIELDS}))
            else:
                replies.append("simulated text")
        generate = backend.client.models.generate_content
        generate.side_effect = [Mock(text=text) for text in replies]
        row = evaluate_case(case, backend)
        assert row["status"] == "ok", case["id"]
        assert row["route_correct"]
        rows.append(row)
    metrics = summarize(rows)
    assert metrics["classification_cases"] == 6
    assert metrics["valid_extractions"] == 7
    assert metrics["entity_micro_f1_pct"] == 100
