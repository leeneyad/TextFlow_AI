"""Offline regression tests for selecting text versions."""
import json

import pytest

from agent import AgentError, FIELDS, run_agent
from tests.test_agent import FakeBackend, route


@pytest.mark.parametrize("version, origin", [("default", 0), ("original", 0), ("summarize", 1)])
def test_dates_after_summary(version, origin):
    original = "Applications open May 1 and close May 30."
    summary = "Applications open in May."
    response = json.loads(route(["summarize", "extract"]))
    response["tasks"][1]["input"] = version
    backend = FakeBackend(json.dumps(response), summary, json.dumps({f: [] for f in FIELDS}))
    result = run_agent(backend, "Summarize and extract dates", original)
    assert backend.calls[2][1]["source_text"] == [original, summary][origin]
    assert result["steps"][1]["input_step"] == origin
    assert result["final_text"] == summary
    assert result["tasks"] == ["summarize", "extract"]


def test_classify_earlier_correction_after_summary():
    response = json.loads(route(["correct", "summarize", "classify"]))
    response["tasks"][2]["input"] = "correct"
    backend = FakeBackend(json.dumps(response), "Corrected", "Summary",
                          '{"category":"Education","reason":"School"}')
    result = run_agent(backend, "Correct, summarize and classify the correction", "Original")
    assert backend.calls[3][1]["source_text"] == "Corrected"
    assert result["final_text"] == "Summary"


@pytest.mark.parametrize("invalid", ["rewrite", "extract", None, []])
def test_bad_reference_stops_before_execution(invalid):
    response = json.loads(route(["summarize", "extract"]))
    response["tasks"][1]["input"] = invalid
    backend = FakeBackend(json.dumps(response))
    with pytest.raises(AgentError):
        run_agent(backend, "Summarize and extract", "Original")
    assert len(backend.calls) == 1
