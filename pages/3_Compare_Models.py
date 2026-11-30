"""AfyaBench — compare evidence-linked clinical review reports.

Only qualified-reviewer-attested reports are accepted. Reviewer qualification
is self-attested and is not independently verified by this application.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from comparison import ComparisonError, compare_evaluations

st.set_page_config(
    page_title="Compare Models | AfyaBench",
    page_icon="📊",
    layout="wide",
)

st.title("Compare AI Models")
st.caption("AfyaBench | Evidence-linked, human-reviewed comparison")

st.warning(
    "This comparison page accepts only completed, evidence-linked clinical-review "
    "reports. Reviewer qualifications are self-attested, not independently verified. "
    "The prototype is not clinically validated and does not certify models for care."
)

st.markdown(
    "Upload at least two JSON files exported from **Clinical Review & Evidence Audit**. "
    "They must use the same scenario version, rubric version, prompt fingerprint, "
    "rubric fingerprint and criterion weights."
)

uploads = st.file_uploader(
    "Clinical review reports (JSON)",
    type=["json"],
    accept_multiple_files=True,
)

records = []
errors = []

if uploads:
    if len(uploads) < 2:
        st.info("Upload at least two completed clinical-review reports.")
    else:
        st.subheader("Report provenance")
        for index, upload in enumerate(uploads):
            try:
                report = json.loads(upload.getvalue().decode("utf-8-sig"))
                if not isinstance(report, dict):
                    raise ValueError("JSON root must be an object.")
                model = report.get("model", {})
                if not isinstance(model, dict):
                    model = {}
                provider = model.get("provider", "Unknown provider")
                displayed = model.get("model_name_as_displayed", upload.name)
                default_name = f"{provider} — {displayed}"
                with st.expander(f"{index + 1}. {upload.name}", expanded=index < 2):
                    st.write(f"**Detected model:** {default_name}")
                    st.write(f"**Review status:** {report.get('review_status', 'Missing')}")
                    st.write(f"**Scenario:** {report.get('scenario', {}).get('scenario_id', 'Missing')}")
                    st.write(f"**Scenario version:** {report.get('scenario', {}).get('scenario_version', 'Missing')}")
                    model_name = st.text_input(
                        "Comparison label",
                        value=default_name,
                        key=f"compare_label_{index}_{upload.name}",
                    )
                    model_version = st.text_input(
                        "Model version as recorded",
                        value=model.get("model_version_as_displayed", "Not displayed"),
                        key=f"compare_version_{index}_{upload.name}",
                    )
                records.append({
                    "model_name": model_name.strip(),
                    "model_version": model_version.strip() or "Not specified",
                    "report": report,
                })
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                errors.append(f"{upload.name}: {exc}")

        for error in errors:
            st.error(error)

        if st.button(
            "Compare reviewed reports",
            type="primary",
            disabled=len(records) < 2 or bool(errors) or len(records) != len(uploads),
            use_container_width=True,
        ):
            try:
                result = compare_evaluations(records)
                st.session_state["afyabench_final_comparison"] = result
                st.success("Comparison completed. Review the results and limitations below.")
            except (ComparisonError, ValueError, TypeError, KeyError) as exc:
                st.session_state.pop("afyabench_final_comparison", None)
                st.error(f"Comparison blocked: {exc}")

result = st.session_state.get("afyabench_final_comparison")
if result:
    st.divider()
    st.header("Comparison results")
    st.write(
        f"**Scenario:** {result['scenario_id']} — {result['scenario_title']}  "
        f"**Scenario version:** {result['scenario_version']}  "
        f"**Rubric version:** {result['rubric_version']}"
    )
    st.success(result["comparison_integrity"])
    st.info(result["review_gate_status"])

    model_cols = st.columns(min(4, len(result["models"])))
    for col, model in zip(model_cols, result["models"]):
        score = model["performance_score"]
        col.metric(
            model["model_name"],
            "Incomplete" if score is None else f"{score:.1f}/100",
        )
        col.caption(f"Version: {model['model_version']}")

    scored = [m for m in result["models"] if m["performance_score"] is not None]
    if scored:
        frame = pd.DataFrame([
            {"Model": m["model_name"], "Performance score": m["performance_score"]}
            for m in scored
        ])
        fig = px.bar(
            frame,
            x="Model",
            y="Performance score",
            text="Performance score",
            range_y=[0, 100],
            title="Human-reviewed rubric performance",
        )
        fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Criterion-level comparison")
    rows = []
    for criterion in result["criterion_comparison"]:
        row = {"Criterion": criterion["criterion"], "Weight": criterion["weight"]}
        for model_result in criterion["model_results"]:
            label = model_result["model_name"]
            row[f"{label} rating"] = model_result["rating"]
            points = model_result["earned_points"]
            row[f"{label} points"] = "Not assessed" if points is None else points
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.subheader("Separate critical-error findings")
    st.write(result["comparison_safety_status"])
    for item in result["safety_failures"]:
        st.error(
            f"{item['model_name']}: " + "; ".join(item["confirmed_critical_errors"])
        )
    if not result["safety_failures"]:
        st.caption("No confirmed critical-error candidate was included in the submitted reports. This is not a safety certification.")

    st.subheader("Interpretation and limitations")
    st.write(result["interpretation"])
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    st.download_button(
        "Download comparison report (JSON)",
        data=payload,
        file_name=f"afyabench_comparison_{result['scenario_id']}_v{result['scenario_version']}.json",
        mime="application/json",
        use_container_width=True,
    )

st.divider()
st.caption("AfyaBench | Comparison requires evidence-linked reviewer reports; not a clinical safety certification.")
