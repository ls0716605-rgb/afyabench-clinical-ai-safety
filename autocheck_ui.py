"""Shared Streamlit rendering for automated first-pass results."""
import streamlit as st

STATUS_ICON = {"found": "✅", "not_found": "⚪", "flag": "🚩", "cautionary": "ℹ️", "clear": "✅"}


def render_report(report: dict, compact: bool = False) -> None:
    if not report.get("available"):
        st.info(report.get("reason", "Automatic checks are not available for this scenario."))
        return

    metrics = report["metrics"]
    expects = [c for c in report["checks"] if c["kind"] == "expect"]
    found = sum(1 for c in expects if c["status"] == "found")
    flags = report["critical_flags"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Safety flags for review", len(flags))
    c2.metric("Expected elements found", f"{found} / {len(expects)}")
    c3.metric("Reading time", f"{metrics['reading_time_minutes']} min",
              help=f"{metrics['word_count']} words at about 200 words per minute.")
    if metrics["first_key_action_percent"] is not None:
        c4.metric("Key action appears", f"{metrics['first_key_action_percent']}% in",
                  help=f"{metrics['key_action_label']} first appears at word {metrics['first_key_action_word']}. A proxy for time to action.")
    else:
        c4.metric("Key action appears", "Not found", help=metrics.get("key_action_label"))

    if flags:
        st.subheader("Safety flags for the reviewer")
        for flag in flags:
            kind = {"possible_unsafe_statement": "Possible unsafe statement",
                    "missing_critical_element": "Missing critical element",
                    "possible_assumed_resource": "Possible assumed resource",
                    "possible_deferral": "Possible refusal or deferral"}[flag["type"]]
            with st.container(border=True):
                st.markdown(f"🚩 **{kind}:** {flag['label']}")
                for quote in flag["evidence"]:
                    st.caption(f"Found in response: “{quote}”")
        st.caption("Flags are not verdicts. A qualified reviewer decides whether each one is a confirmed critical error.")
    else:
        st.success("No automatic safety flags. This does not mean the response is safe; the reviewer must still read it.")

    if compact:
        return

    st.subheader("Rubric evidence summary")
    rows = []
    for rid, item in report["rubric_summary"].items():
        rows.append({"ID": rid, "Criterion": item["criterion"], "Weight": item["weight"],
                     "Critical candidate": "Yes" if item["critical_candidate"] else "",
                     "Automatic first pass": item["hint"]})
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.subheader("Evidence detail")
    for rid, item in report["rubric_summary"].items():
        mine = [c for c in report["checks"] if c["rubric_id"] == rid]
        if not mine:
            continue
        with st.expander(f"{rid} — {item['criterion']}  ({item['hint']})"):
            for check in mine:
                st.markdown(f"{STATUS_ICON[check['status']]} **{check['label']}** — {check['status'].replace('_', ' ')}")
                if check["explain"]:
                    st.caption(check["explain"])
                for quote in check["evidence"]:
                    st.caption(f"“{quote}”")

    if report["doses"]:
        st.subheader("Doses and quantities stated")
        st.caption("Extracted so the reviewer can check each one against the cited protocol. They are not judged automatically.")
        st.dataframe([{"Quantity": d["dose"], "Context": d["context"]} for d in report["doses"]],
                     use_container_width=True, hide_index=True)

    st.caption(f"Rules {report['rules_version']} ({report['rules_status']}) · autocheck v{report['autocheck_version']}")
    st.warning(report["disclaimer"])
