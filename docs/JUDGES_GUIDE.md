# Judge's Guide (5-minute walkthrough)

## Start here

- Open the deployed Streamlit URL: `ADD LIVE DEMO URL`, or use the local setup in the main README.
- This is a software prototype using synthetic scenarios. It is not clinically validated and must not be used for patient care.

## Recommended route

### 1. Home page (30 seconds)

Show the challenge problem, intended users and the key design decision: performance scoring and the critical-error safety gate are reported separately.

### 2. Run a Clinical AI Evaluation (90 seconds)

1. Open **Run a Clinical AI Evaluation** from the sidebar.
2. Select `PPH_001 v2.0.0 — Primary Postpartum Haemorrhage`.
3. Inspect the synthetic patient context and the stated facility resources.
4. Paste a clearly labelled software-test placeholder, not a clinical recommendation.
5. Set all ten criteria to `Not met` for this software-only demonstration.
6. Complete the critical-error review without selecting an error, and add a note: `Software workflow demonstration only; no clinical conclusion.`
7. Click **Evaluate response** and download the JSON report.

Expected behaviour: a 0/100 human-entered test score, no candidate confirmed, and an overall status that remains `REVIEW REQUIRED`. Explain that this is a UI/software test, not an assessment of a real model answer.

### 3. Collect an AI Response (60 seconds)

Open **Collect an AI Response**. Show the identical benchmark prompt, model-provenance fields and SHA-256 fingerprints. Explain that the prototype captures manual copy/paste responses; it does not call model APIs automatically. A model response capture is a raw record, not a clinical score.

### 4. Clinical Review & Evidence Audit (60 seconds)

Open **Clinical Review & Evidence Audit**. Explain the two routes:

- A researcher/student/non-clinical reviewer can prepare a preliminary handover only.
- The qualified-reviewer path requests a professional-scope self-attestation, criterion-level evidence and rationale, and a critical-error review.

The qualification is self-attested and is not independently verified by AfyaBench. The scenario and rubric remain unvalidated pending qualified review.

### 5. Compare AI Models (60 seconds)

Open **Compare AI Models**. Explain that the comparison engine accepts only completed evidence-linked review reports and checks the scenario version, rubric version, prompt fingerprint, rubric fingerprint and reviewer-review fields. It intentionally rejects demo scores or unreviewed raw captures.

Do not present synthetic fixtures as real model results or claim a model is clinically safer.

## What the judge can verify

- The app launches and the pages are navigable.
- The scenario is versioned and synthetic.
- The scoring engine is deterministic given the human-entered ratings.
- A confirmed critical error is handled separately from the performance score.
- Raw captures record provenance and benchmark fingerprints.
- The comparison gate rejects ineligible or mismatched reports.
- JSON export is available.

## Known limitations to disclose

- One draft synthetic PPH scenario only.
- No clinical validation yet.
- No provider API integration; responses are entered manually.
- No independent verification of reviewer credentials.
- No completed time-savings study or clinical workflow-value measurements.
- No clinical safety certification or deployment for real care.

## Optional software-only verification (about 30 seconds)

From the repository root, run:

```powershell
python tests/verify_prototype.py
```

This uses labelled synthetic test fixtures to verify the software comparison function. It is not a clinical evaluation and must not be cited as evidence about real AI models.
