"""Plain-text download including structured results in their execution order."""
import json


def result_text(data):
    sections = [data["final_text"]]
    for index, step in enumerate(data["steps"], 1):
        value = step["result"]
        if isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False, indent=2)
        origin = step["input_step"] or "original"
        sections.append(f'{index}. {step["task"]} (input: {origin})\n{value}')
    return "\n\n".join(sections)
