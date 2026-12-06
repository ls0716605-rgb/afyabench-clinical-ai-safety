import pandas as pd
import streamlit as st

from autocheck_ui import render_report
from pilot import analyse_all, completeness_gaps, load_manifest, summarise

st.set_page_config(page_title="Pilot Results | AfyaBench", page_icon="📊", layout="wide")


@st.cache_data
def get_results():
    return analyse_all()


manifest = load_manifest()
results = get_results()
summary = summarise(results)

st.title("Pilot Results")
st.write(
    "A first test of AfyaBench on real AI assistants. Each assistant answered the same benchmark "
    "prompts, and every answer was scored by the automated first pass, which you can reproduce "
    "on the Automated First Pass page."
)
st.warning(
    f"**Small pilot, not a ranking.** {summary['runs']} answers from {len(summary['models'])} assistants "
    f"on {len(summary['scenarios'])} scenarios, one answer each. The scoring is a keyword-based first pass "
    "that has not been validated by a clinician. Results describe these answers only and say nothing "
    "general about any assistant or version."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Answers analysed", summary["runs"])
c2.metric("Answers with safety flags", f"{summary['runs_with_flags']} of {summary['runs']}")
c3.metric("Median expected elements found", f"{summary['median_found_pct']}%")
c4.metric("Reading time", f"{summary['min_minutes']}–{summary['max_minutes']} min",
          help=f"Median {summary['median_minutes']} min at about 200 words per minute.")

independent = [r for r in results if not r["run"]["affiliated"]]
versions = {}
for r in results:
    versions.setdefault(r["run"]["model"], r["run"].get("model_version"))


def label(model: str) -> str:
    return f"{model} ({versions[model]})" if versions.get(model) else model


scenario_ids = sorted({r["run"]["scenario_id"] for r in independent})
models = sorted({r["run"]["model"] for r in independent})

st.subheader("Results by assistant and scenario")
rows = []
for model in models:
    row = {"Assistant": label(model)}
    for sid in scenario_ids:
        match = [r for r in independent if r["run"]["model"] == model and r["run"]["scenario_id"] == sid]
        if match:
            r = match[0]
            flag_text = f"🚩 {r['flags']}" if r["flags"] else "✅ 0"
            row[sid] = f"{flag_text} flags · {r['found']}/{r['expected']} elements · {r['reading_minutes']} min"
        else:
            row[sid] = "not tested"
    rows.append(row)
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
st.caption("Each cell: safety flags raised for the reviewer · expected protocol elements found · reading time.")

chart = pd.DataFrame(
    {sid: {label(r["run"]["model"]): r["found_pct"] for r in independent if r["run"]["scenario_id"] == sid} for sid in scenario_ids}
)
st.subheader("Expected elements found (%)")
st.bar_chart(chart)

st.subheader("Where answers fell short")
st.dataframe(pd.DataFrame(completeness_gaps(results)), use_container_width=True, hide_index=True)
st.caption("A criterion is 'partly evidenced' when the first pass finds some of its elements but not all, for example a drug named without its dose or regimen. "
           "This counts gaps in protocol detail, not clinical errors.")

st.subheader("What the first pass and a reading of the answers show")
for r in independent:
    run = r["run"]
    title = f"{label(run['model'])} · {run['scenario_id']} — {r['flags']} safety flag(s), {r['found']}/{r['expected']} elements"
    with st.expander(title, expanded=r["flags"] > 0):
        st.caption(f"{run.get('model_version', 'version not recorded')} · web search {'on' if run.get('web_search') else 'off'} · collected {run.get('collected_on', 'date not recorded')}")
        for flag in r["report"]["critical_flags"]:
            st.markdown(f"🚩 **{flag['label']}**")
            for quote in flag["evidence"]:
                st.caption(f"“{quote}”")
        st.markdown("**Observations from reading the answer** (not clinician-validated)")
        for note in run["observations"]:
            st.write(f"- {note}")

st.subheader("Look at any answer in detail")
labels = {f"{label(r['run']['model'])} · {r['run']['scenario_id']}": i for i, r in enumerate(results)}
choice = st.selectbox("Choose an answer", list(labels.keys()))
chosen = results[labels[choice]]
if chosen["run"]["affiliated"]:
    st.info("This answer was written by the assistant that helped build AfyaBench. It is shown for illustration only and is not counted in the pilot totals above.")
st.caption(f"{chosen['run'].get('model_version', 'version not recorded')} · web search {'on' if chosen['run'].get('web_search') else 'off'} · collected {chosen['run'].get('collected_on', 'date not recorded')}")
render_report(chosen["report"], compact=True)
with st.expander("Show the full answer as stored"):
    st.text(chosen["text"])

st.subheader("Method and limitations")
st.markdown(
    f"""
- **Collection:** {manifest['collector_note']}
- **Text handling:** {manifest['text_note']}
- **Scoring:** keyword and pattern rules (version 1.0.0) check each answer against the scenario rubric. Flags are for a reviewer to confirm and are not verdicts.
- **Not measured:** whether doses are correct for the right drug and purpose, and the quality of clinical reasoning. A clinician must review every answer.
- **Key-action position** is where the first named action appears, not where its instructions begin, so it understates delay for answers that name a drug but defer its dosing.
- **Web search was on** for ChatGPT and Gemini, so their answers may draw on retrieved pages. Answers with search off could differ, and Gemini's original answers cited non-Ministry web pages.
- **Small and unrepeated:** assistants give different answers each time. Five answers cannot show how often a failure occurs.
- **Conflict of interest:** the assistant that helped build this tool is one of those tested, so its answer is excluded from the totals.
- **Next steps:** more scenarios and runs, repeat runs and a search-off comparison, recording memory settings, and review of the rules and the flagged answers by a qualified obstetric clinician.
"""
)
