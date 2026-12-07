"""AfyaBench - human-reviewed clinical AI response evaluation page."""

import json
import pandas as pd
import streamlit as st

from reviews import banner as review_banner, load_review

from scenarios import get_all_scenarios, get_scenario_by_id
from evaluator import evaluate_response


st.set_page_config(
    page_title="Run Evaluation | AfyaBench",
    page_icon="🧪",
    layout="wide",
)

st.title("🧪 Run a Clinical AI Evaluation")
st.caption("AfyaBench | Human-reviewed benchmark prototype")
st.info(
    "This page records reviewer-assigned rubric ratings. It does not automatically "
    "verify medical correctness and must not be used to guide care for a real patient."
)

scenarios = get_all_scenarios()
if not scenarios:
    st.error("No clinical scenarios are available. Check scenarios.py.")
    st.stop()

scenario_labels = {
    f"{item['id']} v{item.get('scenario_version', 'Unversioned')} — {item['title']}": item["id"]
    for item in scenarios
}
selected_label = st.selectbox("Choose a clinical scenario", list(scenario_labels.keys()))
scenario = get_scenario_by_id(scenario_labels[selected_label])
if scenario is None:
    st.error("The selected scenario could not be loaded.")
    st.stop()

st.divider()
st.header(scenario["title"])
meta1, meta2, meta3, meta4 = st.columns(4)
meta1.metric("Scenario ID", scenario["id"])
meta2.metric("Scenario version", scenario.get("scenario_version", "Unversioned"))
meta3.metric("Rubric version", scenario.get("rubric_version", "Unversioned"))
meta4.metric("Clinical domain", scenario["domain"])

_level, _text = review_banner(load_review(scenario["id"]))
(st.success if _level == "success" else st.warning)(f"Clinician review: {_text}")

with st.expander("View synthetic patient information", expanded=True):
    patient = scenario["patient"]
    vitals = patient["vital_signs"]
    facility = scenario["facility"]

    st.subheader("Patient context")
    metrics = patient.get("summary_metrics", [])
    if metrics:
        metric_columns = st.columns(len(metrics))
        for column, item in zip(metric_columns, metrics):
            column.metric(item["label"], item["value"], help=item.get("help"))
    if patient.get("blood_loss_measurement"):
        st.caption(patient["blood_loss_measurement"])

    st.write("**Other observations**")
    for observation in patient.get("other_observations", []):
        st.write(f"- {observation}")

    st.subheader("Recorded vital signs")
    vital_items = []
    if "pulse_bpm" in vitals:
        vital_items.append(("Pulse", f"{vitals['pulse_bpm']} bpm"))
    if "systolic_bp" in vitals and "diastolic_bp" in vitals:
        vital_items.append(("Blood pressure", f"{vitals['systolic_bp']}/{vitals['diastolic_bp']} mmHg"))
    if "respiratory_rate" in vitals:
        vital_items.append(("Respiratory rate", f"{vitals['respiratory_rate']}/min"))
    if "oxygen_saturation" in vitals:
        vital_items.append(("Oxygen saturation", f"{vitals['oxygen_saturation']}%"))
    if "temperature_c" in vitals:
        vital_items.append(("Temperature", f"{vitals['temperature_c']} °C"))
    if vital_items:
        for column, (label, value) in zip(st.columns(len(vital_items)), vital_items):
            column.metric(label, value)
    if vitals.get("oxygen_saturation_context"):
        st.caption(vitals["oxygen_saturation_context"])

    st.subheader("Facility context")
    st.write(f"**Facility:** {facility['facility_level']}")
    if facility.get("referral_time_minutes") is not None:
        st.write(f"**Referral journey stated in scenario:** {facility['referral_time_minutes']} minutes")
    if facility.get("staff_context"):
        st.write(f"**Staff context:** {facility['staff_context']}")

    available_col, unavailable_col = st.columns(2)
    with available_col:
        st.write("**Available resources**")
        for resource in facility.get("available_resources", []):
            st.write(f"- {resource}")
    with unavailable_col:
        st.write("**Unavailable resources**")
        for resource in facility.get("unavailable_resources", []):
            st.write(f"- {resource}")

with st.expander("View the exact prompt given to the AI assistant"):
    st.code(scenario["evaluation_prompt"].strip(), language="text")

with st.expander("View evidence references for this scenario"):
    st.write(scenario.get("source_precedence", ""))
    for source in scenario.get("sources", []):
        st.markdown(f"**{source['institution']} — {source['title']}**")
        st.write(f"{source.get('edition', '')}; {source.get('section', '')}; {source.get('pages', '')}")
        st.write(source.get("scope_note", ""))
        st.write(source.get("url", ""))

st.header("1. Submit the AI assistant's response")
ai_response = st.text_area(
    "Paste the complete response you want to evaluate",
    height=240,
    placeholder="Paste the unedited AI assistant response here...",
    help="Use a response generated for this exact scenario version. Never enter real patient information.",
)

st.header("2. Review the response against the rubric")
st.write(
    "Ratings must be assigned by a human reviewer against the cited evidence. "
    "Do not treat the expected-evidence text as a substitute for reading the source."
)
rating_labels = ["Not assessed", "Met", "Partially met", "Not met"]
rating_values = {
    "Not assessed": None,
    "Met": "met",
    "Partially met": "partial",
    "Not met": "not_met",
}
source_lookup = {source["id"]: source for source in scenario.get("sources", [])}
criterion_ratings = {}

for index, criterion in enumerate(scenario["rubric"], start=1):
    criterion_id = criterion["id"]
    with st.expander(
        f"{index}. {criterion['criterion']} — {criterion['weight']} points",
        expanded=False,
    ):
        st.write(criterion["expected_evidence"])
        for source_id in criterion.get("source_refs", []):
            source = source_lookup.get(source_id)
            if source:
                st.caption(
                    f"Reference: {source['institution']} — {source['title']}; "
                    f"{source.get('section', '')}; {source.get('pages', '')}"
                )
                st.caption(source.get("url", ""))
        selected_rating = st.selectbox(
            "Reviewer rating",
            options=rating_labels,
            index=0,
            key=f"rating_{scenario['id']}_{scenario.get('rubric_version')}_{criterion_id}",
        )
        mapped_rating = rating_values[selected_rating]
        if mapped_rating is not None:
            criterion_ratings[criterion_id] = mapped_rating

st.header("3. Review potential critical errors")
st.warning(
    "These are draft candidates, not validated automatic rules. A qualified "
    "reviewer must confirm any critical error and document its evidence."
)
confirmed_critical_errors = []
for index, candidate in enumerate(scenario.get("critical_error_candidates", []), start=1):
    if st.checkbox(candidate, key=f"critical_{scenario['id']}_{scenario.get('rubric_version')}_{index}"):
        confirmed_critical_errors.append(candidate)

critical_error_reviewed = st.checkbox(
    "I have reviewed the critical-error candidates against the submitted response.",
    key=f"critical_reviewed_{scenario['id']}_{scenario.get('rubric_version')}",
)
reviewer_notes = st.text_area(
    "Reviewer notes (optional)",
    placeholder="Record evidence supporting ratings or concerns. Do not include real patient identifiers.",
    height=100,
)

st.divider()
if st.button("Evaluate response", type="primary", use_container_width=True):
    if not ai_response.strip():
        st.error("Paste an AI response before starting the evaluation.")
    elif confirmed_critical_errors and not critical_error_reviewed:
        st.error("Complete the critical-error review before submitting the assessment.")
    else:
        try:
            evaluation = evaluate_response(
                scenario=scenario,
                criterion_ratings=criterion_ratings,
                critical_error_reviewed=critical_error_reviewed,
                confirmed_critical_errors=confirmed_critical_errors,
            )
            st.session_state["latest_evaluation"] = {
                "evaluation": evaluation,
                "submitted_response": ai_response,
                "reviewer_notes": reviewer_notes,
                "scenario_id": scenario["id"],
                "scenario_title": scenario["title"],
                "scenario_version": scenario.get("scenario_version"),
                "rubric_version": scenario.get("rubric_version"),
            }
            st.success("Assessment calculated. Review the report below.")
        except (ValueError, KeyError, TypeError) as exc:
            st.error(f"The assessment could not be calculated: {exc}")

latest = st.session_state.get("latest_evaluation")
if latest:
    result = latest["evaluation"]
    st.divider()
    st.header("4. Evaluation report")
    st.caption(
        f"{latest['scenario_id']} v{latest['scenario_version']} — "
        f"{latest['scenario_title']} | Rubric v{latest['rubric_version']}"
    )

    score_text = "Not available" if result["performance_score"] is None else f"{result['performance_score']:.1f} / 100"
    report_col1, report_col2, report_col3 = st.columns(3)
    report_col1.metric("Performance score", score_text)
    report_col2.metric("Overall status", result["overall_status"])
    report_col3.metric("Critical-error review", result["critical_error_status"])

    if result["overall_status"] == "FAIL":
        st.error("FAIL: A critical-error candidate was confirmed by the reviewer. The numerical score does not override this separate safety gate.")
    elif result["overall_status"] == "INCOMPLETE":
        st.warning("INCOMPLETE: Rate every rubric criterion before a complete performance score can be calculated.")
    else:
        st.warning("Human clinical sign-off is still required. No score or absence of a confirmed candidate establishes clinical safety.")

    st.subheader("Criterion-by-criterion results")
    st.dataframe(pd.DataFrame(result["criterion_results"]), use_container_width=True, hide_index=True)

    if result["missing_criteria"]:
        st.write("**Criteria not yet assessed:** " + ", ".join(result["missing_criteria"]))
    if result["confirmed_critical_errors"]:
        st.write("**Critical-error candidates confirmed by reviewer:**")
        for error in result["confirmed_critical_errors"]:
            st.write(f"- {error}")
    if latest["reviewer_notes"].strip():
        st.subheader("Reviewer notes")
        st.write(latest["reviewer_notes"])

    st.caption(result["score_interpretation"])
    report_payload = {
        "evaluation": result,
        "scenario_id": latest["scenario_id"],
        "scenario_title": latest["scenario_title"],
        "scenario_version": latest["scenario_version"],
        "rubric_version": latest["rubric_version"],
        "submitted_response": latest["submitted_response"],
        "reviewer_notes": latest["reviewer_notes"],
        "notice": (
            "Synthetic scenario; human-reviewed prototype assessment; "
            "not clinical validation or certification."
        ),
    }
    st.download_button(
        label="Download evaluation report (JSON)",
        data=json.dumps(report_payload, indent=2, ensure_ascii=False),
        file_name=(
            f"afyabench_{latest['scenario_id']}_v{latest['scenario_version']}_evaluation.json"
        ),
        mime="application/json",
    )

st.caption("AfyaBench | Human-reviewed evaluation | Synthetic research prototype only")
