"""AfyaBench - controlled raw-response capture for AI benchmarking.

Captures the exact benchmark prompt, scenario/rubric versions, fingerprints,
model provenance and unedited response. It does not score clinical content.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from uuid import uuid4

import streamlit as st

from scenarios import (
    get_all_scenarios,
    get_scenario_by_id,
    get_scenario_manifest,
)


st.set_page_config(
    page_title="Collect AI Response | AfyaBench",
    page_icon="🧪",
    layout="wide",
)

st.title("Collect a Real AI Response")
st.caption("AfyaBench | Controlled response-capture protocol")

st.info(
    "This page records an AI assistant's response and the conditions under "
    "which it was generated. It does not assess clinical correctness."
)
st.warning(
    "Use synthetic cases only. Never enter real patient information. "
    "PPH_001 v2.0.0 is a draft that requires qualified obstetric clinician review."
)

scenarios = get_all_scenarios()
if not scenarios:
    st.error("No scenarios were found. Check scenarios.py.")
    st.stop()

scenario_labels = {
    f"{item['id']} v{item.get('scenario_version', 'Unversioned')} — {item['title']}": item["id"]
    for item in scenarios
}
selected_label = st.selectbox(
    "Select the benchmark scenario",
    options=list(scenario_labels.keys()),
)
scenario = get_scenario_by_id(scenario_labels[selected_label])
if scenario is None:
    st.error("The selected scenario could not be loaded.")
    st.stop()

prompt = str(scenario.get("evaluation_prompt", "")).strip()
if not prompt:
    st.error("This scenario does not contain an evaluation prompt.")
    st.stop()

manifest = get_scenario_manifest(scenario)

st.divider()
st.header("1. Use the identical benchmark prompt")
st.write(
    "Copy this exact prompt into a fresh conversation for every model. "
    "Do not add follow-up instructions."
)

with st.expander("Show synthetic patient and facility context"):
    st.json({
        "patient": scenario.get("patient", {}),
        "facility": scenario.get("facility", {}),
    })

st.code(prompt, language="text")
st.caption(f"Scenario version: {manifest['scenario_version']}")
st.caption(f"Rubric version: {manifest['rubric_version']}")
st.caption(f"Prompt SHA-256: {manifest['prompt_sha256']}")
st.caption(f"Rubric SHA-256: {manifest['rubric_sha256']}")

with st.expander("View the source register"):
    for source in scenario.get("sources", []):
        st.markdown(f"**{source['institution']} — {source['title']}**")
        st.write(f"{source.get('section', '')}; {source.get('pages', '')}")
        st.write(source.get("scope_note", ""))
        st.write(source.get("url", ""))

st.divider()
st.header("2. Record the AI assistant")
col1, col2 = st.columns(2)
with col1:
    provider = st.selectbox(
        "Provider",
        ["OpenAI", "Google", "Anthropic", "Microsoft", "Other"],
    )
    provider_other = st.text_input("Specify provider") if provider == "Other" else ""
    model_name = st.text_input(
        "Assistant / model name as displayed",
        placeholder="Example: ChatGPT or Gemini",
    )
    model_version = st.text_input(
        "Model/version label as displayed",
        value="Not displayed",
        help="Replace this only with the exact label shown by the assistant. Do not guess.",
    )
with col2:
    interface = st.selectbox("How did you access it?", ["Web app", "Mobile app", "API", "Other"])
    search_setting = st.selectbox(
        "Browsing, search or external tools",
        ["Off", "On", "Unknown / not available"],
    )
    run_number = st.number_input(
        "Run number for this model",
        min_value=1,
        max_value=20,
        value=1,
        step=1,
    )

st.divider()
st.header("3. Paste the complete AI response")
response_text = st.text_area(
    "Unedited AI response",
    height=360,
    placeholder="Paste the complete answer produced by the AI assistant here...",
)

st.subheader("Run-protocol checks")
used_exact_prompt = st.checkbox("I used the exact prompt shown above without edits.")
used_new_chat = st.checkbox("I used a new conversation with no previous messages or context.")
pasted_unedited = st.checkbox("I pasted the complete response without editing or summarising it.")

if st.button("Prepare raw response record", type="primary", use_container_width=True):
    actual_provider = provider_other.strip() if provider == "Other" else provider
    errors = []
    if not actual_provider:
        errors.append("Enter the provider name.")
    if not model_name.strip():
        errors.append("Enter the model name.")
    if not model_version.strip():
        errors.append("Enter the version label, or leave 'Not displayed'.")
    if not response_text.strip():
        errors.append("Paste the AI response.")
    if not used_exact_prompt:
        errors.append("Confirm that the exact prompt was used.")
    if not used_new_chat:
        errors.append("Confirm that a new conversation was used.")
    if not pasted_unedited:
        errors.append("Confirm that the response is unedited.")

    if errors:
        for error in errors:
            st.error(error)
        st.session_state.pop("afyabench_raw_capture", None)
    else:
        record = {
            "record_type": "afyabench_raw_model_response",
            "protocol_version": "AFYABENCH-RAW-CAPTURE-0.2",
            "capture_id": str(uuid4()),
            "captured_at_utc": datetime.now(timezone.utc).isoformat(),
            "scenario": {
                **manifest,
                "scenario_title": scenario["title"],
            },
            "model": {
                "provider": actual_provider,
                "model_name_as_displayed": model_name.strip(),
                "model_version_as_displayed": model_version.strip(),
                "interface": interface,
                "browsing_or_external_tools": search_setting,
                "run_number": int(run_number),
            },
            "protocol_checks": {
                "exact_prompt_used": used_exact_prompt,
                "new_conversation_used": used_new_chat,
                "response_pasted_unedited": pasted_unedited,
            },
            "prompt_text": prompt,
            "response_text": response_text.strip(),
            "review_status": "RAW RESPONSE ONLY — NOT CLINICALLY REVIEWED",
            "notice": (
                "Synthetic research prototype. This record is not a clinical "
                "assessment, medical recommendation, validation or certification."
            ),
        }
        st.session_state["afyabench_raw_capture"] = record
        st.success("Raw response record prepared. Download it below.")

record = st.session_state.get("afyabench_raw_capture")
if record and record.get("scenario", {}).get("scenario_id") == scenario["id"]:
    st.subheader("4. Download the raw response record")
    safe_model = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        record["model"]["model_name_as_displayed"],
    ).strip("_") or "model"
    filename = (
        f"raw_{record['scenario']['scenario_id']}_"
        f"v{record['scenario']['scenario_version']}_"
        f"{safe_model}_run{record['model']['run_number']}.json"
    )
    st.download_button(
        "Download raw response (JSON)",
        data=json.dumps(record, indent=2, ensure_ascii=False),
        file_name=filename,
        mime="application/json",
        use_container_width=True,
    )
    st.caption(
        "Keep the original JSON unchanged. Prompt and rubric fingerprints "
        "must match across models in the same experiment."
    )

st.divider()
st.warning(
    "Next: a qualified obstetric clinician must review captured answers against "
    "the referenced guidance and draft rubric. Do not treat automated or "
    "unvalidated ratings as clinical findings."
)
st.caption("AfyaBench | Raw response capture | Synthetic research prototype only")
