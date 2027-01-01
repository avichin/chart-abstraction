# Abstraction rules

These rules decide the right answer when a note is unclear. The answer key follows them, and `prompts.py` gives the model the same rules. If you change one here, change it in both places.

## General

1. Record only what the note states. Otherwise, the answer is null.
2. Every value needs a verbatim quote.
3. Record facts about the patient, never about relatives or household members.

## Primary diagnosis

| Situation | Record |
|---|---|
| A condition is labeled the primary problem | That condition |
| Nothing is labeled | The established condition named in the reason for visit |
| Other conditions are also listed | Ignore them, whatever order they appear in |
| "Possible," "suspected," or awaiting tests | Not recorded |
| The visit is for a suspected condition | Null for the diagnosis, medication, and both dates, even if other established conditions or their medications are listed |

## Dates

| The note says | Record |
|---|---|
| March 3, 2019 or 03/03/2019 | `2019-03-03` |
| March 2019 | `2019-03` |
| 2019, or spring of 2019 | `2019` |
| "A few years ago" | Null |
| The problem list and the patient's memory disagree | The problem list |

Never fill in a missing day or month. An invented January 1 looks exact and cannot be told apart from a real one later.

## Medication

| Situation | Record |
|---|---|
| Several medications | The one that treats the primary diagnosis |
| A brand name | The generic name |
| Switched at this visit | The new drug, starting on the date given |
| Stopped at this visit, no replacement | Null for the drug and its start date |
| Stopped, then restarted | The restart date |
| Dose changed | The original start date |

## Smoking status

| Situation | Record |
|---|---|
| Occasional or social smoking | `current` |
| Quit, then relapsed | `current` |
| Smoked before, not now | `former` |
| Vapes, never smoked tobacco | `never` |
| Copied-forward text disagrees with today's | Today's |
| Only a household member smokes | Null |

## Confidence

| Level | Meaning |
|---|---|
| `high` | One clear statement supports the value, or a rule above settles it. Also used for null when the note does not mention the field. |
| `medium` | The wording needs a small, reasonable interpretation. |
| `low` | Two readings are plausible and no rule settles it. A person needs to decide. |

## Judgment calls

Some of these rules could reasonably go another way. A study of nicotine exposure would record vaping, and a drug safety study might treat a dose change as an important date. The right rule depends on what the data is for.
