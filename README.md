# AfyaBench

**Clinical AI Safety & Evaluation Benchmark for Frontline Care**  
Prototype release: **v0.4.1**  
Track: **Aga Khan University — Health**  
Challenge: **Africa AI Challenge**

> **Judge starting point:** Read this file, then open the app using the live demo link (to be added) or follow the 3-minute local setup below. The recommended judging route is in [`docs/JUDGES_GUIDE.md`](docs/JUDGES_GUIDE.md).

[![Prototype](https://img.shields.io/badge/status-prototype-blue)]() [![Scenario](https://img.shields.io/badge/scenarios-1-orange)]() [![Clinical validation](https://img.shields.io/badge/clinical_validation-pending-red)]()

## What is AfyaBench?

AfyaBench is a working Streamlit prototype for structured evaluation of AI-generated responses to synthetic frontline-care scenarios. It is designed around a problem faced by resource-constrained facilities: a fluent AI answer may still omit an essential action, assume unavailable resources, misstate a guideline, or contain a potentially dangerous recommendation.

The prototype separates a **weighted performance score** from a **critical-error safety gate**, records the scenario and rubric versions used, captures model responses and provenance, and provides an evidence-linked human-review workflow.

AfyaBench is an **evaluation platform**, not a diagnostic chatbot or clinical decision-support tool. It does not provide patient-care instructions.

## Try the prototype

**Live demo:** [Launch AfyaBench](https://afyabench-clinical-ai-safety-jcdffv2fqyjj3cmfyu2bcv.streamlit.app/)
**GitHub repository:** [View source code](https://github.com/ls0716605-rgb/afyabench-clinical-ai-safety)

If no live demo has been deployed, run it locally:

### Local setup (Windows CMD / PowerShell)

1. Install Python compatible with the pinned dependencies.
2. Download or clone this repository.
3. Open a terminal in the repository folder.
4. Create and install the environment:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

5. Start AfyaBench:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

6. Open the local URL printed by Streamlit (usually `http://localhost:8501`).

On Windows, you can alternatively double-click `run_local.bat` after completing the installation step.

## Recommended judge walkthrough

The fastest route through the current prototype is:

1. **Home:** Understand the problem, intended users and safety-first design.
2. **Run a Clinical AI Evaluation:** Select the synthetic PPH scenario, inspect the patient/facility context, paste a response, review the ten draft criteria and generate a JSON report.
3. **Collect an AI Response:** Inspect the exact prompt, model provenance fields, protocol checks and SHA-256 fingerprints; the page captures a raw model response but does not score it.
4. **Clinical Review & Evidence Audit:** Upload a raw capture. A non-clinical reviewer can prepare a preliminary handover. The qualified-review path requests a reviewer self-attestation and evidence/rationale for every criterion.
5. **Compare AI Models:** Upload completed evidence-linked clinical-review reports. The comparison engine rejects reports with mismatched scenario/rubric versions or fingerprints, and reports that do not meet the review gate.

See [`docs/JUDGES_GUIDE.md`](docs/JUDGES_GUIDE.md) for the exact 5-minute demo script and test commands. For publishing and deployment, follow [`docs/GITHUB_SUBMISSION_STEPS.md`](docs/GITHUB_SUBMISSION_STEPS.md). A copy-ready submission description is in [`docs/SUBMISSION_TEXT.md`](docs/SUBMISSION_TEXT.md).

## What is implemented

| Component | Current prototype capability |
|---|---|
| Home dashboard | Explains the problem, workflow, evaluation dimensions and limitations |
| Scenario library | One synthetic Kenya-focused PPH scenario, `PPH_001`, version `2.0.0` |
| Rubric | Ten weighted draft criteria totalling 100 points |
| Evaluation engine | Calculates human-entered rubric scores and separately applies a critical-error gate |
| Raw response capture | Records provider/model labels, prompt, response, run conditions and SHA-256 fingerprints |
| Clinical review | Supports preliminary non-clinical handover and an evidence-linked qualified-reviewer workflow |
| Comparison engine | Compares eligible, evidence-linked reports only when scenario, prompt, rubric and review requirements match |
| Export | JSON capture, evaluation, review and comparison records |

## What is not yet implemented or validated

We are deliberately explicit about current limits:

- Only **one** synthetic clinical scenario is implemented; the other domains shown on the homepage are intended expansion areas.
- The PPH scenario and rubric are drafts and have **not** been clinically validated or approved by an obstetric clinician.
- The model-response workflow is manual copy/paste; provider APIs and automated model calls are not integrated.
- The evaluator calculates ratings entered by a human. It does not independently determine clinical correctness.
- Reviewer qualifications are self-attested by the reviewer and are **not independently verified** by AfyaBench.
- No qualified clinician-reviewed critical-error rule set has been established in this prototype.
- Time-to-action and workflow-value measurement are planned, not validated study results.
- No result is a clinical safety certification, regulatory approval or recommendation for patient care.

## Architecture

```mermaid
flowchart TD
    A[Streamlit home] --> B[Scenario library]
    B --> C[Raw response capture]
    C --> D[Human rubric evaluation]
    D --> E[Evidence-linked clinical review]
    E --> F[Comparison gate]
    F --> G[Model comparison report]
    D --> H[JSON evaluation export]
    E --> I[JSON review export]
```

The intended flow is traceable: a raw response is tied to a versioned scenario and rubric; a reviewer records criterion-level evidence and rationale; only eligible review reports can enter the model-comparison function.

## Project structure

```text
afyabench/
├── app.py
├── scenarios.py
├── evaluator.py
├── comparison.py
├── requirements.txt
├── run_local.bat
├── pages/
│   ├── 2_Run_Evaluation.py
│   ├── 3_Compare_Models.py
│   ├── 4_Collect_Model_Response.py
│   └── 5_Clinical_Review.py
├── tests/
│   └── verify_prototype.py
└── docs/
    ├── JUDGES_GUIDE.md
    ├── DEMO_SCRIPT.md
    └── PROJECT_STATUS.md
```

## Software verification

Run the software-only smoke test:

```powershell
.venv\Scripts\python.exe tests\verify_prototype.py
```

The test uses clearly labelled synthetic fixtures to verify scenario loading, rubric totals, fingerprints, comparison of matching test reports and rejection of mismatched fingerprints. It does **not** validate clinical correctness or model safety.

You can also compile all application files:

```powershell
.venv\Scripts\python.exe -m py_compile app.py scenarios.py evaluator.py comparison.py pages\2_Run_Evaluation.py pages\3_Compare_Models.py pages\4_Collect_Model_Response.py pages\5_Clinical_Review.py
```

## Evidence references

The scenario source register points to:

- Kenya Ministry of Health, *Basic Obstetric Protocols*, First Edition (2026), PPH section, pages 34–35.
- World Health Organization, *Consolidated guidelines for the prevention, diagnosis and treatment of postpartum haemorrhage* (2025), including Recommendations 22 and 29.

The source links and their intended scope are recorded in `scenarios.py`. Reviewers should consult the source documents themselves rather than treating rubric summaries as a substitute for clinical guidance.

## Privacy and safe demonstration

- Use synthetic scenarios only. Never commit real patient data.
- Do not upload raw AI response captures or reviewer reports containing confidential information to a public repository without checking consent, privacy and project rules.
- Do not commit `.venv`, `.env`, API keys or `.streamlit/secrets.toml`.
- Keep example/demo fixtures clearly labelled as synthetic software tests.

## Licence

No open-source licence has been selected for this prototype yet. Unless a licence is added, public visibility of this repository should not be interpreted as permission to reuse, redistribute or commercialise the code.

## Team and contact

**Project:** AfyaBench  
**Challenge track:** Aga Khan University — Health  
**Team:** `TARODA`  
**Contact:** `https://github.com/ls0716605-rgb/afyabench-clinical-ai-safety/issues`
