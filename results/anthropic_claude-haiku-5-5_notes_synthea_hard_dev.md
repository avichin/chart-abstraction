Model: anthropic:claude-haiku-5-5 | data: notes_synthea_hard | split: dev | notes: 20

| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |
|---|---|---|---|---|
| primary_diagnosis | 100.0% | 100.0% | 100.0% | 100.0% |
| diagnosis_date | 100.0% | 100.0% | 100.0% | 100.0% |
| medication | 100.0% | 100.0% | 100.0% | 100.0% |
| medication_start_date | 100.0% | 100.0% | 100.0% | 100.0% |
| smoking_status | 100.0% | 94.1% | 100.0% | 94.1% |
| overall | 100.0% | 98.8% | 100.0% | 98.8% |

| Per note | Baseline | Workflow |
|---|---|---|
| Model calls | 1.00 | 1.00 |
| Seconds | 1.39 | 1.37 |
| Input tokens | 2780 | 2780 |
| Output tokens | 344 | 343 |

- Fields sent to review: 1.0%
- Wrong fields caught by review: 100.0%
- Accuracy of auto-accepted fields: 100.0%
- Wrong fields nobody would see: 0
- Correct fields sent to review anyway: 0

| Case | Notes | Baseline wrong | Workflow wrong | Sent to review |
|---|---|---|---|---|
| diagnosis_date:conflicting | 3 | 0 | 0 | 0 |
| diagnosis_date:month_only | 2 | 0 | 0 | 0 |
| diagnosis_date:relative | 3 | 0 | 0 | 0 |
| diagnosis_date:season | 3 | 0 | 0 | 0 |
| diagnosis_date:year_only | 2 | 0 | 0 | 0 |
| medication:brand_name | 1 | 0 | 0 | 0 |
| medication:stopped_today | 1 | 0 | 0 | 0 |
| medication:switched_today | 7 | 0 | 0 | 0 |
| medication_start_date:dose_change | 6 | 0 | 0 | 0 |
| medication_start_date:restarted | 2 | 0 | 0 | 0 |
| primary_diagnosis:only_suspected | 2 | 0 | 0 | 0 |
| primary_diagnosis:suspected_other | 5 | 0 | 0 | 0 |
| smoking_status:copied_forward | 2 | 0 | 0 | 0 |
| smoking_status:household_only | 3 | 0 | 0 | 0 |
| smoking_status:pack_years | 2 | 0 | 0 | 0 |
| smoking_status:vaping | 4 | 0 | 1 | 1 |
