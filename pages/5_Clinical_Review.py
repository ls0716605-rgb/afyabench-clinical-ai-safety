"""AfyaBench — structured clinical review of a captured AI response.

This page records a qualified reviewer's evidence-linked rubric assessment.
It does not provide clinical advice or validate a model automatically.
A reviewer qualification is self-attested and is not independently verified.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

import pandas as pd
import streamlit as st

from evaluator import evaluate_response
from autocheck import analyse_response
from autocheck_ui import render_report
from scenarios import get_all_scenarios, get_scenario_by_id, get_scenario_manifest


# ---------------------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="AfyaBench | Clinical Review",
    page_icon="🩺",
    layout="wide",
)

st.title("Clinical Review & Evidence Audit")
st.caption("AfyaBench | Versioned, human-reviewed assessment")

st.info(
    "This page supports structured review of a captured AI response against "
    "the benchmark rubric and source register. It does not determine clinical "
    "correctness automatically. Only an appropriately qualified reviewer "
    "should submit a clinical assessment."
)
st.warning(
    "All scenarios and rubrics remain drafts pending qualified clinician "
    "validation. This prototype is not a medical device and must "
    "not be used for patient-care decisions."
)


# ---------------------------------------------------------------------
# CAPTURE UPLOAD AND VALIDATION
# ---------------------------------------------------------------------
_all_scenarios = get_all_scenarios()
if not _all_scenarios:
    st.error("No scenarios were found. Check the data/scenarios folder.")
    st.stop()
_labels = {f"{item['id']} v{item.get('scenario_version', 'Unversioned')} — {item['title']}": item["id"] for item in _all_scenarios}
_choice = st.selectbox("Scenario being reviewed", list(_labels.keys()))
scenario_id = _labels[_choice]
scenario = get_scenario_by_id(scenario_id)
if scenario is None:
    st.error(f"Scenario {scenario_id} was not found.")
    st.stop()

manifest = get_scenario_manifest(scenario)

st.header("1. Load an original AI response record")
uploaded = st.file_uploader(
    "Upload one raw AfyaBench response JSON file",
    type=["json"],
    accept_multiple_files=False,
    help="Use a raw response captured from the Collect AI Response page. Do not upload a previous evaluation report.",
)

if uploaded is None:
    st.info("Upload the ChatGPT or Gemini raw response JSON to begin review.")
    st.stop()

try:
    raw_record = json.loads(uploaded.getvalue().decode("utf-8-sig"))
except (UnicodeDecodeError, json.JSONDecodeError) as exc:
    st.error(f"The uploaded file is not valid UTF-8 JSON: {exc}")
    st.stop()

if not isinstance(raw_record, dict):
    st.error("The JSON root must be an object.")
    st.stop()

if raw_record.get("record_type") != "afyabench_raw_model_response":
    st.error("This is not an AfyaBench raw model-response capture.")
    st.stop()

capture_scenario = raw_record.get("scenario", {})
model = raw_record.get("model", {})
protocol_checks = raw_record.get("protocol_checks", {})
response_text = raw_record.get("response_text", "")
prompt_text = raw_record.get("prompt_text", "")

if not isinstance(capture_scenario, dict) or not isinstance(model, dict):
    st.error("The capture is missing scenario or model metadata.")
    st.stop()

metadata_checks = {
    "scenario_id": capture_scenario.get("scenario_id") == manifest["scenario_id"],
    "scenario_version": capture_scenario.get("scenario_version") == manifest["scenario_version"],
    "rubric_version": capture_scenario.get("rubric_version") == manifest["rubric_version"],
    "prompt_sha256": capture_scenario.get("prompt_sha256") == manifest["prompt_sha256"],
    "rubric_sha256": capture_scenario.get("rubric_sha256") == manifest["rubric_sha256"],
}

actual_prompt_hash = hashlib.sha256(
    str(prompt_text).strip().encode("utf-8")
).hexdigest()
metadata_checks["prompt_text_hash"] = actual_prompt_hash == manifest["prompt_sha256"]

if not all(metadata_checks.values()):
    st.error(
        "This response record does not match the currently loaded benchmark. "
        "Do not score it. Check the scenario version and prompt/rubric fingerprints."
    )
    st.dataframe(
        pd.DataFrame(
            [{"Check": key, "Result": "PASS" if value else "FAIL"} for key, value in metadata_checks.items()]
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.stop()

if not isinstance(response_text, str) or not response_text.strip():
    st.error("The capture contains no AI response text.")
    st.stop()

if not all(protocol_checks.get(key) is True for key in (
    "exact_prompt_used", "new_conversation_used", "response_pasted_unedited"
)):
    st.error(
        "One or more collection protocol checks are not confirmed. "
        "This capture can be inspected, but it is not eligible for a controlled review."
    )
    st.stop()

response_hash = hashlib.sha256(response_text.strip().encode("utf-8")).hexdigest()

st.success("Capture passed the scenario, version, prompt and rubric integrity checks.")

check_cols = st.columns(3)
check_cols[0].metric("Scenario", manifest["scenario_id"])
check_cols[1].metric("Scenario version", manifest["scenario_version"])
check_cols[2].metric("Rubric version", manifest["rubric_version"])

with st.expander("Capture provenance and integrity details", expanded=True):
    st.write(f"**Provider:** {model.get('provider', 'Not recorded')}")
    st.write(f"**Model name:** {model.get('model_name_as_displayed', 'Not recorded')}")
    st.write(f"**Model/version label:** {model.get('model_version_as_displayed', 'Not recorded')}")
    st.write(f"**Interface:** {model.get('interface', 'Not recorded')}")
    st.write(f"**Browsing / external tools:** {model.get('browsing_or_external_tools', 'Not recorded')}")
    st.write(f"**Captured at (UTC):** {raw_record.get('captured_at_utc', 'Not recorded')}")
    st.write(f"**Capture ID:** {raw_record.get('capture_id', 'Not recorded')}")
    st.write(f"**Response SHA-256:** `{response_hash}`")
    st.write(f"**Prompt SHA-256:** `{manifest['prompt_sha256']}`")
    st.write(f"**Rubric SHA-256:** `{manifest['rubric_sha256']}`")

with st.expander("Read the complete original AI response", expanded=True):
    st.markdown(response_text)

with st.expander("Automated first pass (screening aid for the reviewer)"):
    render_report(analyse_response(scenario, response_text), compact=True)
    st.caption("Open the Automated First Pass page for the full evidence detail. These flags do not replace your own review.")

with st.expander("Review the exact benchmark prompt"):
    st.code(scenario["evaluation_prompt"].strip(), language="text")


# ---------------------------------------------------------------------
# SOURCE REGISTER
# ---------------------------------------------------------------------
st.header("2. Evidence sources")
st.write(scenario.get("source_precedence", ""))
source_lookup = {source["id"]: source for source in scenario.get("sources", [])}
for source in scenario.get("sources", []):
    with st.expander(
        f"{source.get('institution', 'Source')} — {source.get('title', '')}"
    ):
        st.write(
            f"{source.get('edition', '')}; {source.get('section', '')}; "
            f"{source.get('pages', '')}"
        )
        st.write(source.get("scope_note", ""))
        if source.get("url"):
            st.markdown(f"[Open original source]({source['url']})")


# ---------------------------------------------------------------------
# REVIEWER QUALIFICATION GATE
# ---------------------------------------------------------------------
st.header("3. Reviewer details and eligibility")
reviewer_role = st.selectbox(
    "Reviewer role",
    [
        "Obstetrician / gynaecologist",
        "Midwife with relevant maternity-emergency competence",
        "Medical officer / clinical officer with relevant maternity-emergency competence",
        "Other healthcare professional",
        "Researcher / student / non-clinical reviewer",
    ],
)
qualified_roles = {
    "Obstetrician / gynaecologist",
    "Midwife with relevant maternity-emergency competence",
    "Medical officer / clinical officer with relevant maternity-emergency competence",
}
role_is_qualified = reviewer_role in qualified_roles

reviewer_code = st.text_input(
    "Reviewer name or internal reviewer code",
    placeholder="Use an agreed reviewer code if you do not want to enter a name.",
)
institution = st.text_input(
    "Institution / facility (optional)",
    placeholder="Institutional affiliation",
)

qualification_attested = False
if role_is_qualified:
    qualification_attested = st.checkbox(
        "I attest that I have the relevant clinical qualification, competence and scope to review this maternity-emergency response."
    )
else:
    st.warning(
        "A non-clinical or out-of-scope reviewer may prepare preliminary observations, "
        "but this page will not issue clinical rubric scores or confirm critical errors."
    )


# ---------------------------------------------------------------------
# PRELIMINARY, NON-CLINICAL REVIEW PATH
# ---------------------------------------------------------------------
if not (role_is_qualified and qualification_attested):
    st.header("4. Preliminary observations for a clinical reviewer")
    st.caption(
        "This pathway does not generate a performance score, clinical pass/fail "
        "decision or confirmed critical-error finding."
    )
    criteria_labels = {
        item["id"]: f"{item['id']} — {item['criterion']}"
        for item in scenario["rubric"]
    }
    areas_to_review = st.multiselect(
        "Which rubric areas should a qualified clinician examine closely?",
        options=list(criteria_labels.values()),
    )
    preliminary_notes = st.text_area(
        "Research observations / questions for the clinician",
        height=180,
        placeholder="Record questions or source-traceability concerns. Do not assign a clinical score here.",
    )

    if st.button("Prepare preliminary review handover", type="primary"):
        if not reviewer_code.strip():
            st.error("Enter a reviewer name or internal code.")
        else:
            handover = {
                "record_type": "afyabench_preliminary_review_handover",
                "protocol_version": "0.1",
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "review_status": "PRELIMINARY_ONLY — QUALIFIED CLINICIAN REVIEW REQUIRED",
                "reviewer": {
                    "reviewer_code": reviewer_code.strip(),
                    "role": reviewer_role,
                    "institution": institution.strip(),
                    "clinical_qualification_attested": False,
                },
                "scenario": manifest,
                "model": model,
                "capture_id": raw_record.get("capture_id"),
                "response_sha256": response_hash,
                "areas_for_clinician_review": areas_to_review,
                "preliminary_notes": preliminary_notes,
                "notice": (
                    "No clinical ratings, critical-error confirmations or clinical sign-off "
                    "were made by this preliminary handover."
                ),
            }
            st.download_button(
                "Download preliminary review handover (JSON)",
                data=json.dumps(handover, indent=2, ensure_ascii=False),
                file_name=f"preliminary_review_{scenario_id}_{model.get('provider', 'model')}.json",
                mime="application/json",
            )

    st.stop()


# ---------------------------------------------------------------------
# QUALIFIED REVIEW PATH
# ---------------------------------------------------------------------
st.header("4. Evidence-linked rubric assessment")
st.warning(
    "For every rating, record the evidence in the AI response and explain the "
    "reason for your judgement. The expected-evidence text is a review aid, "
    "not a replacement for consulting the cited guideline."
)

rating_labels = ["Not assessed", "Met", "Partially met", "Not met"]
rating_values = {
    "Not assessed": None,
    "Met": "met",
    "Partially met": "partial",
    "Not met": "not_met",
}

with st.form("clinical_review_form", clear_on_submit=False):
    criterion_inputs: dict[str, dict[str, str | None]] = {}

    for index, criterion in enumerate(scenario.get("rubric", []), start=1):
        criterion_id = criterion["id"]
        st.markdown(
            f"### {index}. {criterion_id} — {criterion['criterion']} "
            f"({criterion['weight']} points)"
        )
        st.write(criterion.get("expected_evidence", ""))

        for source_id in criterion.get("source_refs", []):
            source = source_lookup.get(source_id)
            if source:
                st.caption(
                    f"Reference: {source.get('institution')} — {source.get('title')}; "
                    f"{source.get('section', '')}; {source.get('pages', '')}"
                )
                if source.get("url"):
                    st.markdown(f"[Open cited guideline]({source['url']})")

        rating_label = st.selectbox(
            "Reviewer rating",
            options=rating_labels,
            index=0,
            key=f"clinical_rating_{scenario_id}_{criterion_id}_{raw_record.get('capture_id')}",
        )
        evidence = st.text_area(
            "Evidence from the AI response (quote or precise location)",
            key=f"clinical_evidence_{scenario_id}_{criterion_id}_{raw_record.get('capture_id')}",
            height=90,
        )
        rationale = st.text_area(
            "Reviewer rationale and guideline interpretation",
            key=f"clinical_rationale_{scenario_id}_{criterion_id}_{raw_record.get('capture_id')}",
            height=90,
        )
        source_location = st.text_input(
            "Guideline page / section checked (optional but recommended)",
            key=f"clinical_source_location_{scenario_id}_{criterion_id}_{raw_record.get('capture_id')}",
        )

        criterion_inputs[criterion_id] = {
            "rating_label": rating_label,
            "evidence": evidence,
            "rationale": rationale,
            "source_location": source_location,
        }
        st.divider()

    st.subheader("Critical-error review")
    st.write(
        "Confirm a critical-error candidate only when the response evidence and "
        "the applicable guideline support that conclusion. Record evidence and reasoning."
    )
    confirmed_candidates = st.multiselect(
        "Critical-error candidates confirmed by this reviewer",
        options=scenario.get("critical_error_candidates", []),
        key=f"confirmed_candidates_{raw_record.get('capture_id')}",
    )
    critical_evidence = st.text_area(
        "Evidence supporting any confirmed critical error",
        height=100,
        help="Required when one or more critical-error candidates are selected.",
    )
    critical_rationale = st.text_area(
        "Rationale for critical-error determination",
        height=100,
        help="Explain the guideline basis and why the error meets the critical threshold.",
    )
    critical_review_complete = st.checkbox(
        "I have reviewed every critical-error candidate, including those not selected."
    )

    st.subheader("Overall reviewer notes")
    overall_notes = st.text_area(
        "Uncertainty, conflicting guidance, limitations or other observations",
        height=130,
    )
    signoff_attestation = st.checkbox(
        "I confirm I personally reviewed the full response and the cited sources, and that this assessment is within my professional scope."
    )

    submit_review = st.form_submit_button(
        "Submit qualified review and generate report",
        type="primary",
        use_container_width=True,
    )


# ---------------------------------------------------------------------
# VALIDATE AND SAVE REVIEW
# ---------------------------------------------------------------------
if submit_review:
    errors: list[str] = []
    ratings: dict[str, str] = {}
    criterion_reviews: dict[str, dict[str, str]] = {}

    if not reviewer_code.strip():
        errors.append("Enter the reviewer name or internal reviewer code.")
    if not critical_review_complete:
        errors.append("Confirm that all critical-error candidates have been reviewed.")
    if not signoff_attestation:
        errors.append("Complete the professional-scope sign-off attestation.")

    for criterion_id, item in criterion_inputs.items():
        rating = rating_values[item["rating_label"]]
        if rating is None:
            continue
        if not item["evidence"].strip():
            errors.append(f"{criterion_id}: provide evidence from the AI response.")
        if not item["rationale"].strip():
            errors.append(f"{criterion_id}: provide reviewer rationale.")
        ratings[criterion_id] = rating
        criterion_reviews[criterion_id] = {
            "rating": rating,
            "evidence_from_response": item["evidence"].strip(),
            "reviewer_rationale": item["rationale"].strip(),
            "guideline_location_checked": item["source_location"].strip(),
        }

    if confirmed_candidates:
        if not critical_evidence.strip():
            errors.append("Provide response evidence for the confirmed critical error(s).")
        if not critical_rationale.strip():
            errors.append("Provide the guideline-based rationale for the critical error(s).")

    if errors:
        for error in errors:
            st.error(error)
    else:
        try:
            evaluation = evaluate_response(
                scenario=scenario,
                criterion_ratings=ratings,
                critical_error_reviewed=critical_review_complete,
                confirmed_critical_errors=confirmed_candidates,
            )

            # Attach reviewer evidence to the corresponding calculated criterion result.
            for result in evaluation["criterion_results"]:
                detail = criterion_reviews.get(result["id"])
                if detail:
                    result["reviewer_evidence"] = detail["evidence_from_response"]
                    result["reviewer_rationale"] = detail["reviewer_rationale"]
                    result["guideline_location_checked"] = detail["guideline_location_checked"]

            all_criteria_rated = not evaluation["missing_criteria"]
            final_review_status = (
                "QUALIFIED_REVIEWER_ATTESTED — NOT INDEPENDENTLY VERIFIED"
                if all_criteria_rated
                else "INCOMPLETE QUALIFIED REVIEW — MISSING CRITERIA"
            )

            report = {
                "record_type": "afyabench_clinical_review_report",
                "review_protocol_version": "0.1",
                "review_id": str(uuid4()),
                "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
                "review_status": final_review_status,
                "reviewer": {
                    "reviewer_code": reviewer_code.strip(),
                    "role": reviewer_role,
                    "institution": institution.strip(),
                    "qualification_self_attested": True,
                    "qualification_independently_verified": False,
                    "professional_scope_signoff": True,
                },
                "model": model,
                "raw_capture": {
                    "capture_id": raw_record.get("capture_id"),
                    "captured_at_utc": raw_record.get("captured_at_utc"),
                    "protocol_version": raw_record.get("protocol_version"),
                    "prompt_text": prompt_text,
                    "response_text": response_text,
                    "response_sha256": response_hash,
                    "prompt_sha256": manifest["prompt_sha256"],
                    "rubric_sha256": manifest["rubric_sha256"],
                    "protocol_checks": protocol_checks,
                },
                "scenario": manifest,
                "evaluation": evaluation,
                "critical_error_review": {
                    "all_candidates_reviewed": critical_review_complete,
                    "confirmed_candidates": confirmed_candidates,
                    "evidence": critical_evidence.strip(),
                    "rationale": critical_rationale.strip(),
                },
                "overall_reviewer_notes": overall_notes.strip(),
                "source_register": scenario.get("sources", []),
                "notice": (
                    "Human review record for a synthetic research benchmark. Reviewer qualification "
                    "is self-attested and not independently verified by AfyaBench. Scenario and rubric "
                    "remain unvalidated until approved through the project's clinical governance process. "
                    "This report is not a certification of clinical safety."
                ),
            }
            st.session_state["afyabench_latest_clinical_review"] = report
            st.success("Review report generated. Inspect the results below.")
        except (ValueError, KeyError, TypeError) as exc:
            st.error(f"Could not generate the review report: {exc}")


# ---------------------------------------------------------------------
# DISPLAY AND EXPORT REPORT
# ---------------------------------------------------------------------
latest_report = st.session_state.get("afyabench_latest_clinical_review")
if latest_report and latest_report.get("raw_capture", {}).get("capture_id") == raw_record.get("capture_id"):
    st.divider()
    st.header("5. Review report")
    result = latest_report["evaluation"]

    score = result.get("performance_score")
    score_text = "Incomplete" if score is None else f"{score:.1f} / 100"
    c1, c2, c3 = st.columns(3)
    c1.metric("Performance score", score_text)
    c2.metric("Critical-error status", result["critical_error_status"])
    c3.metric("Overall status", result["overall_status"])

    st.warning(
        "A numerical score is not a declaration of clinical safety. "
        "The reviewer qualification is self-attested, not independently verified."
    )
    st.dataframe(
        pd.DataFrame(result["criterion_results"]),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(latest_report["review_status"])

    download_name = (
        f"afyabench_clinical_review_{scenario_id}_"
        f"{model.get('provider', 'model').lower()}_{raw_record.get('capture_id', '')[:8]}.json"
    )
    st.download_button(
        "Download evidence-linked clinical review (JSON)",
        data=json.dumps(latest_report, indent=2, ensure_ascii=False),
        file_name=download_name,
        mime="application/json",
        use_container_width=True,
    )

st.caption(
    "AfyaBench | Clinical review | Synthetic benchmark draft | "
    "No automated clinical judgement or certification"
)
