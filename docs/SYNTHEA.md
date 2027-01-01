# Using Synthea

[Synthea](https://github.com/synthetichealth/synthea) simulates patients from birth to death and exports their health records. It produces structured data, not the note text this project needs, so `generate_data.py` writes the notes from Synthea's facts.

## Steps

**1. Install Java 17 or newer.** On a Mac with Homebrew:

```bash
brew install --cask temurin@21
java -version
```

**2. Download Synthea** into its own folder, outside this project:

```bash
mkdir -p ~/synthea && cd ~/synthea
curl -L -O https://github.com/synthetichealth/synthea/releases/download/master-branch-latest/synthea-with-dependencies.jar
```

**3. Generate patients.**

```bash
java -jar synthea-with-dependencies.jar -p 500 -s 42 -a 35-85 \
  --exporter.csv.export=true \
  --exporter.csv.included_files=patients.csv,conditions.csv,medications.csv,observations.csv \
  --exporter.fhir.export=false \
  --exporter.hospital.fhir.export=false \
  --exporter.practitioner.fhir.export=false \
  Washington
```

| Option | Meaning |
|---|---|
| `-p 500` | 500 living patients. Some who died are added on top. |
| `-s 42` | Random seed, to help make runs repeatable |
| `-a 35-85` | Age range |
| `exporter.csv...` | Write CSV, and only the four files this project reads |
| `Washington` | State whose population to imitate |

In testing this took about a minute and used about 120 MB. Without `included_files` it used almost 600 MB.

**4. Write notes from those patients.** From this project's folder, with its environment active:

```bash
python scripts/generate_data.py --difficulty hard --n 60 --dev 20 \
  --synthea-dir ~/synthea/output/csv --out data/notes_synthea_hard.jsonl

python scripts/evaluate.py --data data/notes_synthea_hard.jsonl
```

## What the importer does

- Keeps patients who have a diagnosis in `vocab.py` and take a listed drug for it.
- Joins prescription renewals into one course. Synthea writes a new row for each renewal, so the newest row's start date is the last refill, not when treatment began.
- Uses the latest recorded smoking status.

Diagnoses, dates, drugs, ages, and smoking status come from Synthea. The note wording, relatives, missing facts, and hard-case details are added by this project. In hard notes, that includes the other conditions, switched drugs, and earlier courses.

## Things to know

- The mix is uneven. In a 500-patient run, most eligible patients had hypertension or high cholesterol, few had diabetes, and almost no smoking records showed a current smoker. Use the built-in patients when you need every case covered.
- Notes from Synthea patients are not harder. Difficulty comes from `--difficulty`.
- A [2019 validation study](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6416981/) found that Synthea does not model departures from standard care or their consequences. Do not draw clinical conclusions from it.
- Keep the raw export out of Git. It is large, and anyone can recreate it with the command above.
