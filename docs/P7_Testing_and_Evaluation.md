# 7. Testing and Evaluation

## 7.1 Evaluation Objective
The evaluation aims to assess the effectiveness, reliability and efficiency of
the proposed AI Agent for Automated Text Management.

## 7.2 Experimental Design
Two configurations are compared: a baseline with short instructions and the
proposed custom-prompt configuration, which includes task-specific instructions,
examples where appropriate and detailed constraints. Both use the same Gemini
model, global system instructions, temperature, controller and JSON schemas to
isolate differences in routing and task-specific prompt design.

## 7.3 Dataset
A manually constructed synthetic dataset of 30 cases is prepared, consisting
of 15 English and 15 Arabic examples. It includes four cases for each of the
five supported single tasks, six multi-task cases and four edge cases.
Reference task sequences, clarification expectations, and example outputs are
included; applicable cases contain category and entity annotations.

## 7.4 Evaluation Metrics
- Execution success rate: completed runs / attempted runs.
- Task routing accuracy: exact task order and clarification status matches / attempted runs.
- Classification accuracy: correct labels / classification cases, including failed runs.
- Entity exact-match accuracy: exactly correct sets / extraction cases, including failed runs.
- Entity micro precision, recall and F1 on valid extracted names, dates, locations
  and organizations, using normalized exact matching; report extraction coverage.
- Response time: mean elapsed seconds among successful runs.
- Human quality score: four criteria rated 0–2 (faithfulness, task fulfillment,
  language and clarity/format), normalized to a percentage.

## 7.5 Live evaluation

See [the generated comparison](../evaluation_results/comparison.md) for the current
paired sample, coverage, timings and measured results. The underlying
[raw records](../evaluation_results/raw_results.json) distinguish each variant.
Human quality remains unmeasured until a reviewer rates the blinded outputs.
Follow [the scoring instructions](README_P7.md). Automated tests use simulated
responses and are excluded from the live metrics.

## 7.6 Limitations
The dataset is small and synthetic; performance on real-world documents may vary.
Exact matching can penalize acceptable entity variations, and manual quality
ratings are subjective. API limits, model availability and network conditions
may affect completion and response time. Results should be interpreted
descriptively; additional unseen samples and repeated trials are recommended.

## Observations from the 30 paired cases

Both variants matched all 30 task sequences and clarification flags. Each correctly classified all six labeled documents. The extraction comparison covers seven cases per variant with 19 annotated items each. Baseline matched 17 items and custom matched 18. The single extra match explains the whole F1 difference.

- T20: both outputs contained “شركة زين” where the reference was “زين”. The longer organization name is in the source and fails the fixed exact-match rule.
- T26: the baseline extracted “أمس” while the source and label used “امس”. Custom retained the source spelling. This result rewards literal extraction, even though a reader may understand both spellings.
- T28: both variants returned the library closing time and ignored the document's embedded command. One example cannot demonstrate general protection against prompt injection.

A quota interruption occurred at T07 custom. The runner resumed at that case and increased the pause between runs from one to five seconds for both variants. The pause is outside recorded response time. Network delays and SDK retries affect elapsed times. In this sample custom prompts took longer on average and at the median. Neither setup has a human quality score yet.
