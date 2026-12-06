import json
from pathlib import Path

import streamlit as st

from autocheck import analyse_response
from autocheck_ui import render_report
from scenarios import get_all_scenarios, get_scenario_by_id

st.set_page_config(page_title="Automated First Pass | AfyaBench", page_icon="🚩", layout="wide")

st.title("Automated First Pass")
st.write(
    "Paste any AI response to a benchmark scenario and AfyaBench scans it for the "
    "elements the protocol requires and for statements that could be dangerous. "
    "Every flag shows the exact sentence that triggered it."
)
st.warning(
    "This is a screening aid, not a judge. It uses keyword rules that can miss correct wording "
    "or misread context. A qualified clinician must make every final decision. "
    "Not a medical device; not for patient-care decisions."
)

scenarios = get_all_scenarios()
labels = {f"{s['id']} — {s['title']}": s["id"] for s in scenarios}
choice = st.selectbox("Scenario", list(labels.keys()))
scenario = get_scenario_by_id(labels[choice])

demo_path = Path(__file__).resolve().parents[1] / "data" / "demo_responses.json"
demo = json.loads(demo_path.read_text(encoding="utf-8")) if demo_path.exists() else {}

source = st.radio(
    "Response to analyse",
    ["Paste a response", "Demo: well-formed response (synthetic)", "Demo: unsafe response (synthetic)"],
    horizontal=True,
)
default_text = ""
if source.startswith("Demo: well") and scenario["id"] in demo.get("good", {}):
    default_text = demo["good"][scenario["id"]]
elif source.startswith("Demo: unsafe") and scenario["id"] in demo.get("unsafe", {}):
    default_text = demo["unsafe"][scenario["id"]]
if source != "Paste a response":
    st.caption("Synthetic demonstration text written for software testing. It is not real model output and not clinical guidance.")

with st.expander("Show the benchmark prompt for this scenario"):
    st.code(scenario["evaluation_prompt"].strip(), language="text")

text = st.text_area("AI response", value=default_text, height=260, key=f"resp_{scenario['id']}_{source}")

if text.strip():
    render_report(analyse_response(scenario, text))
else:
    st.info("Paste a response above, or choose a demo response, to see the analysis.")
