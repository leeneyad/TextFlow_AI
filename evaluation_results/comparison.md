# TextFlow AI · Live comparison

30 of 30 paired cases · 60 stored runs · interruptions recorded: 1

Both variants use gemini-3.1-flash-lite, temperature 0.2, identical schemas, system rules and controller. Only the routing and operation prompts differ. Order alternates by case. These tables include only cases with records for both variants. An em dash means insufficient observations. Timing includes SDK retries and excludes between-run pauses.

Interrupted attempts are logged separately and excluded from the paired tables. Execution success counts a completed clarification as a response. Routing compares task order and clarification status. Entity scores use normalized names, dates, locations and organizations on valid extractions. One run per condition on synthetic data cannot establish general superiority.

Including interrupted runs, 60/61 attempts completed (98.36%). Internal SDK retries stay within a single attempt.

## All · 30 pairs

| Measure | Baseline | Custom |
|---|---:|---:|
| Completed runs | 30 | 30 |
| Execution success (%) | 100.0 | 100.0 |
| Exact task routing (%) | 100.0 | 100.0 |
| Classification cases | 6 | 6 |
| Classification accuracy (%) | 100.0 | 100.0 |
| Expected extractions | 7 | 7 |
| Valid extractions | 7 | 7 |
| Exact entity sets (%) | 71.43 | 85.71 |
| Micro precision (%) | 89.47 | 94.74 |
| Micro recall (%) | 89.47 | 94.74 |
| Micro F1 (%) | 89.47 | 94.74 |
| Mean successful time (s) | 15.078 | 20.341 |
| Median successful time (s) | 5.059 | 8.72 |

## EN · 15 pairs

| Measure | Baseline | Custom |
|---|---:|---:|
| Completed runs | 15 | 15 |
| Execution success (%) | 100.0 | 100.0 |
| Exact task routing (%) | 100.0 | 100.0 |
| Classification cases | 3 | 3 |
| Classification accuracy (%) | 100.0 | 100.0 |
| Expected extractions | 3 | 3 |
| Valid extractions | 3 | 3 |
| Exact entity sets (%) | 100.0 | 100.0 |
| Micro precision (%) | 100.0 | 100.0 |
| Micro recall (%) | 100.0 | 100.0 |
| Micro F1 (%) | 100.0 | 100.0 |
| Mean successful time (s) | 20.536 | 22.134 |
| Median successful time (s) | 6.043 | 8.009 |

## AR · 15 pairs

| Measure | Baseline | Custom |
|---|---:|---:|
| Completed runs | 15 | 15 |
| Execution success (%) | 100.0 | 100.0 |
| Exact task routing (%) | 100.0 | 100.0 |
| Classification cases | 3 | 3 |
| Classification accuracy (%) | 100.0 | 100.0 |
| Expected extractions | 4 | 4 |
| Valid extractions | 4 | 4 |
| Exact entity sets (%) | 50.0 | 75.0 |
| Micro precision (%) | 77.78 | 88.89 |
| Micro recall (%) | 77.78 | 88.89 |
| Micro F1 (%) | 77.78 | 88.89 |
| Mean successful time (s) | 9.621 | 18.548 |
| Median successful time (s) | 3.552 | 14.602 |

## Cases to inspect

- T20 (custom) · ok · route True · category None · entity match False
- T20 (baseline) · ok · route True · category None · entity match False
- T26 (baseline) · ok · route True · category None · entity match False

## Human assessment

Run review.py to calculate scores from human ratings. Blank ratings are missing observations and never count as zero.