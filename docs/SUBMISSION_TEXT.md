# Africa AI Challenge — submission text draft

## Project name

AfyaBench — Clinical AI Safety & Evaluation Benchmark for Frontline Care

## Short description

AfyaBench is a working Streamlit prototype for evaluating AI-generated responses to synthetic frontline-care scenarios in resource-constrained African settings. It combines versioned clinical scenarios, weighted human-reviewed rubrics, raw AI-response capture, evidence-linked review records and a separate critical-error safety gate.

## Problem addressed

Frontline healthcare teams need to understand whether AI-generated answers are accurate, safe, useful and feasible in their facility context. A fluent answer can still omit an urgent action, assume unavailable resources, misstate a guideline or include a potentially harmful recommendation. Generic response scoring may hide these failures inside an average score.

## Proposed solution

AfyaBench provides a structured evaluation workflow. A tester selects a synthetic scenario, captures an AI assistant's unedited response with model provenance and prompt/rubric fingerprints, and submits it for assessment against scenario-specific criteria. The evaluator calculates a weighted performance score while keeping confirmed critical-error findings separate. A clinical-review page records response evidence, reviewer rationale and source locations. The comparison engine only accepts reports that pass the evidence-linked review and benchmark-consistency checks.

## What is working in the prototype

- Streamlit web application with a judge-facing home page.
- One versioned synthetic PPH scenario (`PPH_001`, scenario/rubric v2.0.0).
- Ten draft rubric criteria totalling 100 points.
- Human-entered weighted scoring and a separate critical-error gate.
- Raw response capture with provenance, run conditions and SHA-256 prompt/rubric fingerprints.
- Preliminary handover for non-clinical reviewers.
- Evidence-linked qualified-reviewer workflow with self-attested scope.
- Model-comparison logic that rejects incomplete, non-attested or mismatched reports.
- JSON export and software-only verification tests.

## Current limitations

The current build contains one synthetic scenario only. The scenario and rubric are drafts pending qualified obstetric clinician validation. Reviewer credentials are self-attested and not independently verified. The prototype uses manual response capture; it does not yet call provider APIs. Time-to-action and workflow-value measurements are planned, not study results. AfyaBench is not a clinical decision-support tool, medical device, safety certification or patient-care recommendation.

## Links

- GitHub repository: `ADD REPOSITORY URL`
- Live prototype: `ADD STREAMLIT URL`
- Judge walkthrough: `docs/JUDGES_GUIDE.md`
- Demo script: `docs/DEMO_SCRIPT.md`
