Model: anthropic:claude-haiku-5-5 | split: dev | notes: 15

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
| Seconds | 1.59 | 1.53 |
| Input tokens | 1972 | 1972 |
| Output tokens | 370 | 370 |

- Fields sent to review: 9.3%
- Wrong fields caught by review: n/a
- Accuracy of auto-accepted fields: 100.0%
- Wrong fields nobody would see: 0
