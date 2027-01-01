Model: anthropic:claude-haiku-5-5 | data: notes | split: dev | notes: 15

| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |
|---|---|---|---|---|
| primary_diagnosis | 100.0% | 100.0% | 100.0% | 100.0% |
| diagnosis_date | 100.0% | 100.0% | 100.0% | 100.0% |
| medication | 100.0% | 100.0% | 100.0% | 100.0% |
| medication_start_date | 100.0% | 100.0% | 100.0% | 100.0% |
| smoking_status | 100.0% | 100.0% | 100.0% | 100.0% |
| overall | 100.0% | 100.0% | 100.0% | 100.0% |

| Per note | Baseline | Workflow |
|---|---|---|
| Model calls | 1.00 | 1.00 |
| Seconds | 1.59 | 1.57 |
| Input tokens | 2442 | 2442 |
| Output tokens | 369 | 369 |

- Fields sent to review: 0.0%
- Wrong fields caught by review: n/a
- Accuracy of auto-accepted fields: 100.0%
- Wrong fields nobody would see: 0
- Correct fields sent to review anyway: 0
