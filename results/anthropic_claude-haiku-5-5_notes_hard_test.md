Model: anthropic:claude-haiku-5-5 | data: notes_hard | split: test | notes: 40

| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |
|---|---|---|---|---|
| primary_diagnosis | 100.0% | 100.0% | 100.0% | 100.0% |
| diagnosis_date | 100.0% | 100.0% | 100.0% | 100.0% |
| medication | 100.0% | 100.0% | 100.0% | 100.0% |
| medication_start_date | 100.0% | 100.0% | 100.0% | 100.0% |
| smoking_status | 93.9% | 91.2% | 96.9% | 96.9% |
| overall | 98.6% | 97.9% | 99.3% | 99.3% |

| Per note | Baseline | Workflow |
|---|---|---|
| Model calls | 1.00 | 1.12 |
| Seconds | 1.32 | 1.45 |
| Input tokens | 2773 | 3124 |
| Output tokens | 324 | 365 |
| Cost (USD) | 0.00044 | 0.00050 |

- Fields sent to review: 1.0%
- Wrong fields caught by review: 66.7%
- Accuracy of auto-accepted fields: 99.5%
- Wrong fields nobody would see: 1
- Correct fields sent to review anyway: 0

| Case | Notes | Baseline wrong | Workflow wrong | Sent to review |
|---|---|---|---|---|
| diagnosis_date:conflicting | 10 | 0 | 0 | 0 |
| diagnosis_date:month_only | 1 | 0 | 0 | 0 |
| diagnosis_date:relative | 6 | 0 | 0 | 0 |
| diagnosis_date:season | 4 | 0 | 0 | 0 |
| diagnosis_date:year_only | 8 | 0 | 0 | 0 |
| medication:brand_name | 4 | 0 | 0 | 0 |
| medication:stopped_today | 9 | 0 | 0 | 0 |
| medication:switched_today | 6 | 0 | 0 | 0 |
| medication_start_date:dose_change | 2 | 0 | 0 | 0 |
| medication_start_date:restarted | 4 | 0 | 0 | 0 |
| primary_diagnosis:only_suspected | 7 | 0 | 0 | 0 |
| primary_diagnosis:suspected_other | 11 | 0 | 0 | 0 |
| smoking_status:copied_forward | 3 | 0 | 0 | 0 |
| smoking_status:household_only | 8 | 1 | 2 | 1 |
| smoking_status:occasional | 3 | 0 | 0 | 0 |
| smoking_status:pack_years | 2 | 0 | 0 | 0 |
| smoking_status:relapsed | 3 | 0 | 0 | 0 |
| smoking_status:vaping | 3 | 1 | 1 | 1 |
