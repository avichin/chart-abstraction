Model: anthropic:claude-haiku-5-5 | data: notes_hard | split: dev | notes: 20

| Field | Baseline precision | Workflow precision | Baseline recall | Workflow recall |
|---|---|---|---|---|
| primary_diagnosis | 93.3% | 93.3% | 100.0% | 100.0% |
| diagnosis_date | 92.9% | 92.9% | 100.0% | 100.0% |
| medication | 92.9% | 92.9% | 100.0% | 100.0% |
| medication_start_date | 92.9% | 92.9% | 100.0% | 100.0% |
| smoking_status | 86.7% | 92.9% | 92.9% | 92.9% |
| overall | 91.7% | 93.0% | 98.5% | 98.5% |

| Per note | Baseline | Workflow |
|---|---|---|
| Model calls | 1.00 | 1.00 |
| Seconds | 1.38 | 1.33 |
| Input tokens | 2770 | 2770 |
| Output tokens | 335 | 332 |
| Cost (USD) | 0.00044 | 0.00044 |

- Fields sent to review: 1.0%
- Wrong fields caught by review: 20.0%
- Accuracy of auto-accepted fields: 96.0%
- Wrong fields nobody would see: 4
- Correct fields sent to review anyway: 0

| Case | Notes | Baseline wrong | Workflow wrong | Sent to review |
|---|---|---|---|---|
| diagnosis_date:conflicting | 3 | 0 | 0 | 0 |
| diagnosis_date:month_only | 2 | 0 | 0 | 0 |
| diagnosis_date:relative | 1 | 0 | 0 | 0 |
| diagnosis_date:season | 1 | 0 | 0 | 0 |
| diagnosis_date:year_only | 1 | 0 | 0 | 0 |
| medication:brand_name | 3 | 0 | 0 | 0 |
| medication:stopped_today | 1 | 0 | 0 | 0 |
| medication:switched_today | 1 | 0 | 0 | 0 |
| medication_start_date:dose_change | 3 | 0 | 0 | 0 |
| medication_start_date:restarted | 3 | 0 | 0 | 0 |
| primary_diagnosis:only_suspected | 6 | 1 | 1 | 0 |
| primary_diagnosis:suspected_other | 6 | 0 | 0 | 0 |
| smoking_status:copied_forward | 1 | 0 | 0 | 0 |
| smoking_status:household_only | 6 | 1 | 0 | 0 |
| smoking_status:occasional | 1 | 0 | 0 | 0 |
| smoking_status:pack_years | 3 | 0 | 0 | 0 |
| smoking_status:relapsed | 3 | 0 | 0 | 0 |
| smoking_status:vaping | 2 | 1 | 1 | 1 |
