# 6. Prototype

## 6.1 Introduction
TextFlow AI is a Python-based prototype of an AI Agent for Automated Text
Management. The implementation combines a pre-trained Gemini Flash-Lite model,
custom-designed prompts, a task-routing controller and a Streamlit user interface.

## 6.2 Implementation Architecture
The system consists of five modules:
1. User interface: collects a natural-language request and source text.
2. Input validation: checks that required inputs are present and within length limits.
3. Intent detection: requests a structured plan containing ordered supported tasks.
4. Agent controller: selects task-specific prompts and executes the ordered plan
   through the Gemini API. Transformation operations update the working text;
   classification and extraction preserve their structured results separately.
5. Output validation and presentation: verifies JSON structure, displays text
   and metadata, and supports JSON and plain-text export.

## 6.3 Workflow
User input → Validation → Intent detection → Task routing → Task-specific prompts
→ Gemini API → Output validation → Results. Ambiguous requests return a
clarification question instead of proceeding with an unsupported operation.

## 6.4 Technologies
Python, Streamlit, Google Gen AI SDK, Gemini Flash-Lite (configurable model ID),
and JSON. No additional model training is required.

## 6.5 Implemented Features
- Automatic task selection based on natural-language instructions.
- Summarization, classification, correction, rewriting and extraction.
- Sequential processing and separate metadata outputs.
- Arabic and English input and task instructions.
- Input constraints, invalid output handling and API error feedback.
- Exportable results and recorded response times.

## 6.6 Implementation Verification
Twelve offline unit tests passed using scripted responses. These tests verify the
controller's handling of routing, chaining, classification, extraction, invalid
JSON, missing inputs, length limits and clarification. A live API key and
dependencies are required to validate end-to-end behavior. The quality of the
model's responses will be assessed during the Testing and Evaluation phase.
