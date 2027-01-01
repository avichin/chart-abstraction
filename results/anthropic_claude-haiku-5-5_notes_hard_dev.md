Model: anthropic:claude-haiku-5-5 | data: notes_hard | split: dev | notes: 20

| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |
|---|---|---|---|---|
| primary_diagnosis | 73.7% | 73.7% | 100.0% | 100.0% |
| diagnosis_date | 72.2% | 72.2% | 100.0% | 100.0% |
| medication | 72.2% | 72.2% | 100.0% | 100.0% |
| medication_start_date | 72.2% | 72.2% | 100.0% | 100.0% |
| smoking_status | 93.3% | 93.3% | 100.0% | 100.0% |
| overall | 76.1% | 76.1% | 100.0% | 100.0% |

| Per note | Baseline | Workflow |
|---|---|---|
| Model calls | 1.00 | 1.05 |
| Seconds | 1.42 | 1.51 |
| Input tokens | 2750 | 2892 |
| Output tokens | 357 | 375 |

- Fields sent to review: 4.0%
- Wrong fields caught by review: 4.8%
- Accuracy of auto-accepted fields: 79.2%
- Wrong fields nobody would see: 20
- Correct fields sent to review anyway: 3

| Case | Notes | Baseline wrong | Workflow wrong | Sent to review |
|---|---|---|---|---|
| diagnosis_date:conflicting | 3 | 0 | 0 | 0 |
| diagnosis_date:month_only | 2 | 0 | 0 | 0 |
| diagnosis_date:relative | 1 | 0 | 0 | 1 |
| diagnosis_date:season | 1 | 0 | 0 | 0 |
| diagnosis_date:year_only | 1 | 0 | 0 | 0 |
| medication:brand_name | 3 | 0 | 0 | 0 |
| medication:stopped_today | 1 | 0 | 0 | 0 |
| medication:switched_today | 1 | 0 | 0 | 0 |
| medication_start_date:dose_change | 3 | 0 | 0 | 0 |
| medication_start_date:restarted | 3 | 0 | 0 | 0 |
| primary_diagnosis:only_suspected | 6 | 5 | 5 | 0 |
| primary_diagnosis:suspected_other | 6 | 0 | 0 | 0 |
| smoking_status:copied_forward | 1 | 0 | 0 | 0 |
| smoking_status:household_only | 6 | 1 | 1 | 1 |
| smoking_status:occasional | 1 | 0 | 0 | 0 |
| smoking_status:pack_years | 3 | 0 | 0 | 0 |
| smoking_status:relapsed | 3 | 0 | 0 | 0 |
| smoking_status:vaping | 2 | 0 | 0 | 0 |
