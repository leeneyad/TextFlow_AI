"""Offline unit tests with scripted model responses. Not LLM quality evaluation."""
import unittest
import json
from agent import run_agent, AgentError, FIELDS

def route(tasks, clarify=False):
    steps = [{"task": task, "input": "default", "constraints": ""} for task in tasks]
    return json.dumps({"tasks": steps, "language": "English", "needs_clarification": clarify,
                       "clarification_question": "Which operation?" if clarify else ""})

class FakeBackend:
    def __init__(self, *outputs):
        self.outputs = iter(outputs)
        self.calls = []
    def generate(self, instruction, payload, schema=None):
        self.calls.append((instruction, payload, schema))
        return next(self.outputs)

class AgentTests(unittest.TestCase):
    def test_invalid_input_never_reaches_model(self):
        for request, source in [("  ", "Text"), ("Summarize", "  "), ("x" * 2001, "Text"), ("Summarize", "x" * 24001)]:
            with self.subTest(request_length=len(request), source_length=len(source)):
                backend = FakeBackend()
                with self.assertRaises(AgentError):
                    run_agent(backend, request, source)
                self.assertEqual(backend.calls, [])

    def test_chain(self):
        b=FakeBackend(route(["correct","summarize"]), "She goes to school.", "She attends school.")
        out=run_agent(b,"Correct then summarize","She go to school.")
        self.assertEqual(out["final_text"], "She attends school.")
        self.assertEqual(b.calls[2][1]["source_text"],"She goes to school.")
        self.assertNotIn("source_text",b.calls[0][1])
    def test_metadata_does_not_replace_text(self):
        b=FakeBackend(route(["classify","rewrite"]), '{"category":"Education","reason":"School"}',"New text")
        out=run_agent(b,"Classify and rewrite","School")
        self.assertEqual(b.calls[2][1]["source_text"],"School")
        self.assertEqual(out["steps"][0]["result"]["category"],"Education")
    def test_extraction(self):
        expected={f:[] for f in FIELDS}
        expected["locations"]=["عمّان"]
        b=FakeBackend(route(["extract"]),json.dumps(expected))
        out=run_agent(b,"استخرج المعلومات","زرت عمّان")
        self.assertEqual(out["steps"][0]["result"],expected)
        self.assertEqual(out["final_text"],"زرت عمّان")
    def test_clarification(self):
        b=FakeBackend(route([],True))
        self.assertIsNotNone(run_agent(b,"Do something","Text")["clarification"])
        self.assertEqual(len(b.calls),1)
    def test_unsupported_task_rejected(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(route(["delete"])), "Delete it", "Text")
    def test_invalid_json(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend("not json"),"Summarize","Text")
    def test_invalid_extraction(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(route(["extract"]),'{"names":"Sara"}'),"Extract","Sara")
    def test_empty_input(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(),"","Text")
    def test_bad_category(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(route(["classify"]),'{"category":"Unknown","reason":"test"}'),"Classify","Text")
    def test_invalid_router_types(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(route([{"bad":"value"}])),"Summarize","Text")
    def test_empty_output(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(route(["correct"])," "),"Correct","Text")
    def test_input_limit(self):
        with self.assertRaises(AgentError):
            run_agent(FakeBackend(),"Summarize","a"*24001)

if __name__ == "__main__":
    unittest.main()
