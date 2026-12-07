import json
from pathlib import Path

import streamlit as st

from autocheck import rule_count
from config import APP_NAME, APP_VERSION, TAGLINE, DIMENSIONS, DOMAINS
from pilot import homepage_summary
from reviews import count_reviewed
from scenarios import get_all_scenarios

st.set_page_config(
    page_title=f"{APP_NAME} | Clinical AI Evaluation",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.session_state.setdefault("selected_scenario", None)
st.session_state.setdefault("selected_model", None)
st.session_state.setdefault("results", [])


@st.cache_data
def get_pilot():
    return homepage_summary()


scenarios = get_all_scenarios()
SCENARIO_COUNT = len(scenarios)
REVIEWED_COUNT = count_reviewed([s["id"] for s in scenarios])
pilot = get_pilot()
summary = pilot["summary"]

st.markdown(
    """
    <style>
    .safety-banner { border-left: 6px solid #d62828; background: rgba(214, 40, 40, 0.08);
        padding: 1rem 1.25rem; border-radius: 6px; margin: 0.5rem 0 1rem 0; }
    .safety-banner h4 { margin: 0 0 0.4rem 0; color: #d62828; }
    .hero-line { font-size: 1.25rem; line-height: 1.5; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- sidebar
st.sidebar.title(f"🩺 {APP_NAME}")
st.sidebar.caption("Clinical AI Safety & Evaluation")
st.sidebar.divider()
st.sidebar.info(f"Prototype v{APP_VERSION}")
st.sidebar.markdown("### Built for")
st.sidebar.markdown(
    "- Dispensaries and health centres\n- Sub-county and county hospitals\n"
    "- Nurses, midwives, clinical officers and CHWs"
)

# ------------------------------------------------------------------- hero
st.title(APP_NAME)
st.subheader(TAGLINE)
st.markdown(
    '<p class="hero-line">A midwife at a rural health centre faces an emergency, alone, with the nearest '
    "hospital two hours away. She asks an AI assistant. <b>Can she trust the answer?</b> "
    "AfyaBench tests AI assistants against Kenya's own protocols, in the conditions of a real health centre.</p>",
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Emergency scenarios", SCENARIO_COUNT,
          help="Synthetic maternity emergencies built from the Kenya MoH Basic Obstetric Protocols 2026.")
m2.metric("Real AI answers tested", summary["runs"],
          help="A small pilot. See the Pilot Results page for method and limits.")
m3.metric("Automatic checks", rule_count(),
          help="Pattern rules for expected protocol steps and dangerous statements. Every flag quotes its sentence; a clinician makes the final call.")
m4.metric("Clinician-reviewed scenarios", f"{REVIEWED_COUNT} of {SCENARIO_COUNT}",
          help="Counts only when a clinician's sign-off (credential, date, scope) is recorded in data/reviews.")

c1, c2, c3 = st.columns(3)
with c1:
    st.page_link("pages/6_Automated_First_Pass.py", label="Try the checker in 10 seconds", icon="🚩", use_container_width=True)
with c2:
    st.page_link("pages/7_Pilot_Results.py", label="See the pilot results", icon="📊", use_container_width=True)
with c3:
    st.page_link("pages/2_Run_Evaluation.py", label="Browse the scenarios", icon="📋", use_container_width=True)

st.divider()

# ----------------------------------------------------- what the pilot found
st.header("What the pilot found")
st.caption(
    f"{summary['runs']} answers from {' and '.join(pilot['versions'])}, collected {pilot['collected']}"
    + (", web search on." if pilot["web_search"] == [True] else ".")
    + " A small pilot, not a ranking."
)
if pilot["flagged"]:
    for item in pilot["flagged"]:
        st.markdown(f"- 🚩 **{item['assistant']}, {item['scenario']}:** " + "; ".join(item["labels"]) + ".")
else:
    st.markdown("- No answer raised an automatic safety flag.")
for row in pilot["gaps"]:
    st.markdown(
        f"- **{row['Assistant']}:** {row['With either']} of {row['Answers']} answers had a safety flag or left out "
        "part of a protocol dose or regimen."
    )
st.markdown(
    f"- Answers took **{summary['min_minutes']} to {summary['max_minutes']} minutes** to read "
    f"(median {summary['median_minutes']}). A lone midwife in an emergency has seconds."
)
st.caption("The checker looks for protocol elements and dangerous statements. It cannot judge clinical reasoning, "
           "and no clinician has yet reviewed these scenarios or answers.")

st.divider()

# --------------------------------------------------------------- how it works
st.header("How it works")
col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("1. Pick an emergency")
        st.write("Each scenario states the facility, the staff, what is in stock and what is not, "
                 "for example no infusion pump or no theatre.")
with col2:
    with st.container(border=True):
        st.subheader("2. Check an AI answer")
        st.write("A first pass flags dangerous statements, missing steps and resources the answer "
                 "wrongly assumes. Every flag quotes the sentence behind it.")
with col3:
    with st.container(border=True):
        st.subheader("3. A clinician decides")
        st.write("Flags are prompts, not verdicts. Clinician sign-offs are recorded with credential and date, "
                 "and the homepage counts only real ones.")

st.markdown(
    """
    <div class="safety-banner">
        <h4>Safety first</h4>
        A good score must not hide a dangerous mistake. A confirmed <b>critical error</b> is a separate
        safety failure, reported next to the score and never averaged away.
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("The eight things AfyaBench looks at"):
    left, right = st.columns(2)
    half = (len(DIMENSIONS) + 1) // 2
    for column, items in ((left, DIMENSIONS[:half]), (right, DIMENSIONS[half:])):
        with column:
            for name, description in items:
                st.markdown(f"- **{name}:** {description}")

st.divider()

# ------------------------------------------------------------ scope and value
st.header("What is built and what is planned")
domain_columns = st.columns(len(DOMAINS))
for column, (title, description) in zip(domain_columns, DOMAINS):
    with column:
        with st.container(border=True):
            built = [s for s in scenarios if s["domain"] in title]
            st.markdown(f"**{title}**")
            st.caption(description)
            if built:
                st.success(f"Built: {len(built)} scenarios")
            else:
                st.info("Planned")

st.markdown("**Measuring value for frontline workers**")
st.write(
    "Today AfyaBench measures proxies for time to action: reading time, and how far into the answer the first key "
    "action appears. A timed simulation with real health workers is planned, because response length alone does not "
    "show time saved."
)

st.divider()

# ------------------------------------------------------------------ evidence
st.header("Evidence base")
sources_file = Path(__file__).parent / "data" / "sources.json"
sources = json.loads(sources_file.read_text(encoding="utf-8")) if sources_file.exists() else {}
seen = set()
for src in sources.values():
    key = (src.get("title"), src.get("edition"), src.get("publication_date"))
    if key in seen:
        continue
    seen.add(key)
    st.markdown(
        f"- **{src.get('institution', '')}**, *{src.get('title', '')}*, {src.get('edition', '')}, "
        f"{src.get('publication_date', '')}. [Official document]({src.get('url', '')})"
    )
st.caption("Each scenario's rubric cites the sections and pages it was built from. "
           "Clinician verification of those figures is pending.")

with st.expander("Limitations and responsible use"):
    st.markdown(
        """
        - Scenarios are **synthetic**. No real patient data is used.
        - This prototype has **not yet been clinically validated**. Scenarios, doses and rules need clinician review.
        - Automatic checks use keyword rules. They can miss correct wording and misread context, and a clinician must make every final judgement.
        - The pilot is small: eight answers, two assistants, one answer each, collected with web search on.
        - Results describe these answers only. They do not certify any AI tool as safe or unsafe for clinical use.
        """
    )

st.warning(
    "Research prototype: AfyaBench evaluates AI-generated clinical responses. It is not a medical device, "
    "does not diagnose patients and must not be used to make real patient-care decisions."
)
st.caption(f"{APP_NAME} | Aga Khan University Clinical AI Safety & Evaluation Benchmark Challenge | Prototype v{APP_VERSION}")
