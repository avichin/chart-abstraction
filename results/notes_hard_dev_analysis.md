## Initial Results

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

Used the following to print exact errors:
```bash
python -c "
import json
from chart_abstraction.evaluation import is_correct
for line in open('results/anthropic_claude-haiku-5-5_notes_hard_dev.jsonl'):
    r = json.loads(line)
    for field, gold in r['gold'].items():
        got = r['workflow']['values'][field]
        if not is_correct(field, got, gold):
            print(r['note_id'], field, '| got:', got, '| expected:', gold, '|', r['tags'])
"
```

---

## Review Analysis

Approximately 20/21 errors come from **only_suspected** (visit is for unconfirmed diagnosis, e.g. "possible COPD").

Wrong fields nobody would see: 20
Wrong fields caught by review: 4.8%

$$\frac{20}{x} = \frac{1}{0.048}$$

| Case | Notes | Workflow incorrect |
|---|---|---|
| primary_diagnosis:only_suspected | 6 | 5 |
| smoking_status:household_only | 6	| 1 |

Recall = 100% meaning every error was a value given when the correct answer should have been null.

Looking at precision:

| Field	| Precision	| Correct / given |	Incorrect |
|---|---|---|---|
| primary_diagnosis| 73.7% | 14 / 19 | 5 |
| diagnosis_date | 72.2% | 13 / 18 | 5 |
| medication | 72.2% | 13 / 18 | 5 |
| medication_start_date | 72.2%	| 13 / 18 | 5 | 
| smoking_status | 93.3% | 14 / 15 | 1 |

Diagnosis, date, and medication errors could have only occurred in notes when correct answer should be null. 

### Errors

H003 primary_diagnosis | got: Chronic obstructive pulmonary disease | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H003 diagnosis_date | got: 2009-08-08 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H003 medication | got: umeclidinium | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H003 medication_start_date | got: 2009-08-28 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H005 primary_diagnosis | got: Type 2 diabetes mellitus | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:occasional']

H005 diagnosis_date | got: 2008-08-17 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:occasional']

H005 medication | got: metformin | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:occasional']

H005 medication_start_date | got: 2008-09-06 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:occasional']

H010 smoking_status | got: never | expected: None | ['medication_start_date:restarted', 'diagnosis_date:relative', 'primary_diagnosis:suspected_other', 'smoking_status:household_only']

H011 primary_diagnosis | got: Chronic obstructive pulmonary disease | expected: None | ['**primary_diagnosis:only_suspected'**, 'smoking_status:vaping']

H011 diagnosis_date | got: 2010-11-26 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:vaping']

H011 medication | got: umeclidinium | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:vaping']

H011 medication_start_date | got: 2010-12-16 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:vaping']

H014 primary_diagnosis | got: Chronic obstructive pulmonary disease | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H014 diagnosis_date | got: 2010-08-16 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H014 medication | got: tiotropium | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H014 medication_start_date | got: 2010-09-05 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:relapsed']

H018 primary_diagnosis | got: Type 2 diabetes mellitus | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:copied_forward']

H018 diagnosis_date | got: 2012-03-07 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:copied_forward']

H018 medication | got: metformin | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:copied_forward']

H018 medication_start_date | got: 2012-03-27 | expected: None | [**'primary_diagnosis:only_suspected'**, 'smoking_status:copied_forward']

---

## Fix

Update primary diagnosis rule for recording conditions.

`prompts.py` 

replaced

Do not record a condition that is only suspected, possible, or being tested for. If that is the only candidate, the diagnosis, medication, and both dates are null.

with

Do not record a condition that is only suspected, possible, or being tested for. If the visit is for a suspected condition, the diagnosis, medication, and both dates are null, even if the note lists other established conditions or their medications.

`ABSTRACTION_RULES.md` 

replaced

| The only candidate is suspected | Null for the diagnosis, medication, and both dates |
 
with

| The visit is for a suspected condition | Null for the diagnosis, medication, and both dates, even if other established conditions or their medications are listed |

---

### Results After Fix 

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
