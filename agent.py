"""Model-independent controller, with validated routing and structured outputs."""
import json
import re
import time
from prompts import SYSTEM, TASKS, CATEGORIES, FIELDS, ROUTER, PROMPTS

class AgentError(Exception):
    pass

def obj(raw):
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        raise AgentError("The model did not return valid JSON. Please retry.") from None
    if not isinstance(data, dict):
        raise AgentError("Expected a JSON object.")
    return data

TRANSFORMS = ("correct", "rewrite", "summarize")

# Reject generated entity sections instead of silently cutting off a user's text.
ENTITY_LABEL = re.compile(
    r"^\s*(?:[-*•#]+\s*)?(?:extracted entities|entities|names|dates|organizations|"
    r"locations|keywords|الكيانات(?: المستخرجة)?|الأسماء|التواريخ|المؤسسات|الأماكن)\s*[:：]",
    re.IGNORECASE | re.MULTILINE,
)


def plain_text(text):
    """Remove paired bold markers in generated prose, preserving literal expressions."""
    return re.sub(r"(?<!\*)\*\*([^\n*]+)\*\*(?!\*)", r"\1", text.strip())


def validate_transform(raw, source):
    text = plain_text(raw)
    # A labeled form in the original may be legitimate text to correct or rewrite.
    if ENTITY_LABEL.search(text) and not ENTITY_LABEL.search(plain_text(source)):
        raise AgentError("The response mixed extracted fields into the text. Please retry.")
    if not text.strip():
        raise AgentError("Empty transformed text. Please retry.")
    return text


STEP_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "task": {"type": "STRING", "enum": list(TASKS)},
        "constraints": {"type": "STRING"},
        "input": {"type": "STRING", "enum": ["default", "original", *TRANSFORMS]},
    },
    "required": ["task", "input", "constraints"],
}


def build_plan(tasks):
    """Resolve every dependency before spending any calls on execution."""
    plan = []
    latest = {"original": 0}
    working = 0
    for position, step in enumerate(tasks, 1):
        if not isinstance(step, dict) or step.get("task") not in TASKS:
            raise AgentError("Invalid task in plan.")
        task = step["task"]
        constraints = step.get("constraints")
        if not isinstance(constraints, str) or len(constraints) > 2000:
            raise AgentError("Invalid task constraints. Please retry.")
        if task in TRANSFORMS and re.search(
            r"\b(?:extract|classify)\b|(?:^|\s)و?(?:استخرج|صنف|صنّف)\s", constraints, re.I
        ):
            raise AgentError("The plan mixed multiple operations in one step. Please retry.")
        name = step.get("input")
        if name == "default":
            input_step = working if task in TRANSFORMS else 0
        elif isinstance(name, str) and name in latest:
            input_step = latest[name]
        else:
            raise AgentError("The requested text version is unavailable. Please clarify the order.")
        plan.append((task, input_step, constraints.strip()))
        if task in TRANSFORMS:
            latest[task] = working = position
    return plan


ROUTE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "tasks": {"type": "ARRAY", "items": STEP_SCHEMA},
        "language": {"type": "STRING"},
        "needs_clarification": {"type": "BOOLEAN"},
        "clarification_question": {"type": "STRING"}
    },
    "required": ["tasks", "language", "needs_clarification", "clarification_question"]
}
CLASS_SCHEMA = {"type": "OBJECT", "properties": {
    "category": {"type": "STRING", "enum": list(CATEGORIES)},
    "reason": {"type": "STRING"}}, "required": ["category", "reason"]}
EXTRACT_SCHEMA = {"type": "OBJECT", "properties": {
    f: {"type": "ARRAY", "items": {"type": "STRING"}} for f in FIELDS},
    "required": list(FIELDS)}

class GeminiBackend:
    def __init__(self, api_key, model):
        from google import genai
        from google.genai import types
        retry = types.HttpRetryOptions(
            attempts=3, initial_delay=1, max_delay=8, exp_base=2,
            http_status_codes=[500, 502, 503, 504],
        )
        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(
            timeout=45000, retry_options=retry))
        self.model = model

    def generate(self, instruction, payload, schema=None):
        from google.genai import types
        config = {"system_instruction": SYSTEM + "\n\n" + instruction,
                  "temperature": 0.2}
        if schema:
            config.update(response_mime_type="application/json", response_schema=schema)
        response = self.client.models.generate_content(
            model=self.model, contents=json.dumps(payload, ensure_ascii=False),
            config=types.GenerateContentConfig(**config))
        if not response.text or not response.text.strip():
            raise AgentError("Gemini returned no text. Try a shorter or different input.")
        return response.text.strip()

def run_agent(backend, request, source):
    request, source = request.strip(), source.strip()
    if not request or not source:
        raise AgentError("Enter both a request and source text.")
    if len(source) > 24000 or len(request) > 2000:
        raise AgentError("Input is too long (24,000 source characters; 2,000 request characters).")
    start = time.perf_counter()
    route = obj(backend.generate(ROUTER, {"user_request": request}, ROUTE_SCHEMA))
    tasks = route.get("tasks")
    clarify = route.get("needs_clarification")
    language = route.get("language")
    question = route.get("clarification_question")
    if (not isinstance(tasks, list) or len(tasks) > 5 or
        (clarify and tasks) or
        not isinstance(clarify, bool) or not isinstance(language, str) or
        not isinstance(question, str)):
        raise AgentError("Invalid task-routing response. Please retry.")
    if clarify or not tasks:
        return {"tasks": [], "language": language, "clarification": question or
                "Please specify how you want the text processed.",
                "final_text": source, "steps": [], "seconds": round(time.perf_counter()-start, 3)}
    plan = build_plan(tasks)
    versions = {0: source}
    working = source
    steps = []
    for position, (task, input_step, constraints) in enumerate(plan, 1):
        tick = time.perf_counter()
        schema = {"classify": CLASS_SCHEMA, "extract": EXTRACT_SCHEMA}.get(task)
        raw = backend.generate("Authorized operation: " + task + "\n" + PROMPTS[task],
                               {"constraints": constraints, "source_text": versions[input_step]}, schema)
        if not isinstance(raw, str) or not raw.strip():
            raise AgentError("Empty result for " + task + ". Please retry.")
        if task == "classify":
            result = obj(raw)
            if (result.get("category") not in CATEGORIES or
                    not isinstance(result.get("reason"), str) or not result["reason"].strip()):
                raise AgentError("Invalid classification result.")
            result = {"category": result["category"], "reason": plain_text(result["reason"])}
        elif task == "extract":
            result = obj(raw)
            if any(not isinstance(result.get(f), list) or
                   any(not isinstance(x, str) or not x.strip() for x in result[f]) for f in FIELDS):
                raise AgentError("Invalid extraction result.")
            result = {f: [plain_text(x) for x in result[f]] for f in FIELDS}
        else:
            result = validate_transform(raw, versions[input_step])
            versions[position] = working = result
        steps.append({"task": task, "input_step": input_step, "result": result, "seconds": round(time.perf_counter()-tick, 3)})
    return {"tasks": [step["task"] for step in steps], "language": language, "clarification": None,
            "final_text": working, "steps": steps, "seconds": round(time.perf_counter()-start, 3)}
