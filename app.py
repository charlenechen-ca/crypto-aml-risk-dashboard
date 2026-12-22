"""Account Integrity Review Lab — synthetic HITL investigation prototype."""

import pandas as pd
import streamlit as st

from src.data import build_timeline, get_cases
from src.evaluation import compare_versions, evaluate_version
from src.graph import build_graph_figure
from src.rules import VERSION_LABELS, evaluate_case
from src.workflow import ACTIONS, REASON_CODES, create_audit_entry


st.set_page_config(page_title="Account Integrity Review Lab", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
    :root {
      --bg: #050810; --panel: #0c1220; --raised: #111a2b;
      --border: #263451; --text: #e2e8f0; --muted: #a3b0c2;
      --cyan: #22d3ee; --mint: #34d399; --amber: #fbbf24; --red: #f87171;
    }
    .stApp { background: var(--bg); color: var(--text); font-family: 'IBM Plex Sans', sans-serif; }
    [data-testid="stHeader"] { background: var(--bg); }
    [data-testid="stSidebar"] { background: #080d18; border-right: 1px solid var(--border); }
    [data-testid="stSidebar"] * { font-family: 'IBM Plex Sans', sans-serif; }
    h1, h2, h3 { color: var(--text); letter-spacing: -0.02em; }
    h1 { font-size: 2rem !important; margin-bottom: 0 !important; }
    h2 { font-size: 1.35rem !important; }
    h3 { font-size: 1.08rem !important; }
    p, label, .stMarkdown { font-size: 1rem; line-height: 1.55; }
    .lab-kicker { color: var(--cyan); font: 600 0.75rem 'IBM Plex Mono', monospace;
      letter-spacing: 0.16em; text-transform: uppercase; margin-bottom: 0.35rem; }
    .lab-subtitle { color: var(--muted); max-width: 76ch; margin: 0.25rem 0 1rem; }
    .lab-status { color: var(--mint); font: 500 0.75rem 'IBM Plex Mono', monospace;
      letter-spacing: 0.08em; text-transform: uppercase; }
    .case-title { font-size: 1.45rem; font-weight: 650; line-height: 1.25; margin-bottom: 0.2rem; }
    .case-meta { color: var(--muted); font: 0.82rem 'IBM Plex Mono', monospace; }
    .case-score-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      border-top: 1px solid var(--border); border-bottom: 1px solid var(--border);
      margin: 0.85rem 0 1rem; padding: 0.75rem 0; gap: 0.75rem; }
    .case-score-label { color: var(--muted); font: 0.7rem 'IBM Plex Mono', monospace;
      letter-spacing: 0.08em; text-transform: uppercase; }
    .case-score-value { color: var(--text); font: 600 1.15rem 'IBM Plex Mono', monospace;
      margin-top: 0.25rem; overflow-wrap: anywhere; }
    .evidence-band { border-top: 1px solid var(--border); border-bottom: 1px solid var(--border);
      padding: 0.7rem 0; margin: 0.75rem 0; color: var(--muted); }
    [data-testid="stMetric"] { background: var(--panel); border: 1px solid var(--border);
      border-radius: 8px; padding: 0.85rem 1rem; }
    [data-testid="stMetricLabel"] { color: var(--muted); font-family: 'IBM Plex Mono', monospace; }
    [data-testid="stMetricValue"] { color: var(--text); font-family: 'IBM Plex Mono', monospace; }
    [data-testid="stTabs"] button { font-family: 'IBM Plex Mono', monospace; font-size: 0.85rem; }
    [data-testid="stTabs"] button[aria-selected="true"] { color: var(--cyan); }
    .stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
      min-height: 44px; border-radius: 8px; border: 1px solid var(--cyan);
      background: var(--cyan); color: #082f49; font-weight: 650;
      transition: transform 150ms ease, background 150ms ease;
    }
    .stButton button:hover, .stDownloadButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
      background: #67e8f9; border-color: #67e8f9; color: #082f49; transform: translateY(-1px);
    }
    button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {
      outline: 2px solid var(--amber) !important; outline-offset: 2px !important;
    }
    [data-testid="stDataFrame"] { border: 1px solid var(--border); border-radius: 8px; }
    [data-testid="stAlert"] { background: var(--raised); border: 1px solid var(--border); color: var(--text); }
    .stRadio [role="radiogroup"] { gap: 0.55rem; }
    .stRadio [role="radiogroup"] label { background: var(--panel); border: 1px solid var(--border);
      border-radius: 8px; padding: 0.55rem 0.65rem; }
    .stRadio [role="radiogroup"] label:has(input:checked) { border-color: var(--cyan); background: #0d1b2a; }
    div[data-baseweb="select"] > div, input, textarea { background: var(--panel) !important;
      color: var(--text) !important; border-color: var(--border) !important; }
    code { font-family: 'IBM Plex Mono', monospace; }
    @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)

if "audit_log" not in st.session_state:
    st.session_state.audit_log = []
if "case_status" not in st.session_state:
    st.session_state.case_status = {}

cases = get_cases()
for case in cases:
    case["status"] = st.session_state.case_status.get(case["id"], "Open")

st.markdown('<div class="lab-kicker">Account Integrity / Synthetic Review Environment</div>', unsafe_allow_html=True)
st.title("Account Integrity Review Lab")
st.markdown(
    '<div class="lab-subtitle">An explainable investigation workspace for linked-account abuse, '
    'API access anomalies, and identity evidence mismatches. Every case is synthetic; '
    'every enforcement action requires human review.</div>',
    unsafe_allow_html=True,
)
st.markdown('<div class="lab-status">● Prototype ready · no production data</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Review controls")
    version = st.selectbox(
        "Control version",
        options=list(VERSION_LABELS),
        format_func=lambda value: VERSION_LABELS[value],
        help="Switch rule logic to compare how context and analyst feedback affect triage.",
    )
    threshold = st.slider("Alert threshold", 0, 100, 40, 5)
    queue_mode = st.radio("Queue", ["Alert queue", "All cases", "Reviewed cases"])
    st.divider()
    st.caption("Synthetic cases · in-memory decisions")
    st.caption("Audit entries reset when the app session ends. No decision is sent to an external system.")

results = {case["id"]: evaluate_case(case, version) for case in cases}
alert_cases = [case for case in cases if results[case["id"]]["score"] >= threshold]
reviewed_cases = [case for case in cases if case["id"] in st.session_state.case_status]
if queue_mode == "Alert queue":
    visible_cases = alert_cases
elif queue_mode == "Reviewed cases":
    visible_cases = reviewed_cases
else:
    visible_cases = cases

metric_cols = st.columns(4)
metric_cols[0].metric("Alerts at threshold", len(alert_cases))
metric_cols[1].metric(
    "High / critical",
    sum(results[case["id"]]["tier"] in {"High", "Critical"} for case in alert_cases),
)
metric_cols[2].metric("Accounts in alert cases", sum(case["account_count"] for case in alert_cases))
metric_cols[3].metric("Session decisions", len(st.session_state.audit_log))

st.divider()
investigation_tab, evaluation_tab, method_tab = st.tabs(
    ["Investigation workspace", "Control evaluation", "Method & limitations"]
)

with investigation_tab:
    if not visible_cases:
        st.info("No cases match this queue. Switch to All cases or adjust the alert threshold.")
    else:
        queue_col, evidence_col, decision_col = st.columns([1.15, 2.2, 1.3], gap="medium")
        with queue_col:
            st.subheader("Case queue")
            labels = [
                f"{case['id']} · {results[case['id']]['score']:03d} · {case['title']}"
                for case in visible_cases
            ]
            if st.session_state.get("case_selector") not in labels:
                st.session_state.case_selector = labels[0]
            selected_label = st.radio(
                "Select a case",
                labels,
                key="case_selector",
                label_visibility="collapsed",
            )
            selected_index = labels.index(selected_label)
            case = visible_cases[selected_index]
            result = results[case["id"]]
            st.caption(f"{len(visible_cases)} cases · sorted as presented in the synthetic scenario set")
            queue_rows = [
                {
                    "Case": item["id"],
                    "Score": results[item["id"]]["score"],
                    "Tier": results[item["id"]]["tier"],
                    "Status": item["status"],
                }
                for item in visible_cases
            ]
            st.dataframe(pd.DataFrame(queue_rows), hide_index=True, width="stretch")

        with evidence_col:
            st.markdown(f'<div class="case-title">{case["title"]}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="case-meta">{case["id"]} · {case["scenario"]} · '
                f'{case["organization"]} · {case["account_count"]} account(s)</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'''<div class="case-score-grid">
                <div><div class="case-score-label">Risk score</div><div class="case-score-value">{result["score"]} / 100</div></div>
                <div><div class="case-score-label">Risk tier</div><div class="case-score-value">{result["tier"]}</div></div>
                <div><div class="case-score-label">Case status</div><div class="case-score-value">{case["status"]}</div></div>
                </div>''',
                unsafe_allow_html=True,
            )

            st.subheader("Triggered evidence and context")
            if result["hits"]:
                hits = pd.DataFrame(result["hits"])
                st.dataframe(hits, hide_index=True, width="stretch")
            else:
                st.success("No active rule crossed the synthetic scoring logic. Manual review remains available.")

            st.plotly_chart(
                build_graph_figure(case, result["score"]),
                width="stretch",
                config={"displayModeBar": False},
            )
            st.subheader("Evidence timeline")
            st.dataframe(
                pd.DataFrame(build_timeline(case)),
                hide_index=True,
                width="stretch",
            )

        with decision_col:
            st.subheader("Human disposition")
            st.caption("A score never triggers an enforcement action by itself.")
            with st.form("decision_form", clear_on_submit=True):
                action = st.selectbox("Disposition", ACTIONS)
                reason_code = st.selectbox("Reason code", REASON_CODES)
                note = st.text_area(
                    "Investigation note",
                    placeholder="State the evidence reviewed, alternative explanations, and why this disposition is proportionate.",
                    height=170,
                    max_chars=1000,
                )
                submitted = st.form_submit_button("Record decision", width="stretch")
            if submitted:
                try:
                    entry = create_audit_entry(case["id"], version, action, reason_code, note)
                    st.session_state.audit_log.append(entry)
                    st.session_state.case_status[case["id"]] = action
                    st.success(f"{case['id']} recorded as {action}. The case status updates on the next refresh.")
                except ValueError as error:
                    st.error(str(error))
            st.caption("Required: reason code and a note of 12–1,000 characters.")

    st.subheader("Session audit log")
    if st.session_state.audit_log:
        audit_df = pd.DataFrame(st.session_state.audit_log)
        st.dataframe(audit_df, hide_index=True, width="stretch")
        st.download_button(
            "Download audit CSV",
            data=audit_df.to_csv(index=False).encode("utf-8"),
            file_name="account-integrity-session-audit.csv",
            mime="text/csv",
        )
    else:
        st.info("No dispositions recorded in this session. Complete the human disposition form to create an audit entry.")

with evaluation_tab:
    st.subheader("Control-version comparison")
    st.caption(
        "Metrics use ten labeled synthetic cases at the selected alert threshold. "
        "They demonstrate evaluation mechanics, not production performance."
    )
    summary, all_details = compare_versions(threshold)
    display_summary = summary.copy()
    display_summary["Precision"] = display_summary["Precision"].map(lambda value: f"{value:.0%}")
    display_summary["Recall"] = display_summary["Recall"].map(lambda value: f"{value:.0%}")
    st.dataframe(display_summary, hide_index=True, width="stretch")

    selected_details = evaluate_version(version, threshold)
    outcome_counts = selected_details["Outcome"].value_counts()
    outcome_cols = st.columns(4)
    for column, outcome in zip(
        outcome_cols,
        ["True positive", "False positive", "False negative", "True negative"],
    ):
        column.metric(outcome, int(outcome_counts.get(outcome, 0)))

    st.subheader(f"Case outcomes · {VERSION_LABELS[version]}")
    st.dataframe(selected_details, hide_index=True, width="stretch")

    st.subheader("What changed between versions")
    st.markdown(
        """
- **V1** treats shared identifiers and velocity as strong standalone signals. It creates avoidable alerts for documented shared services.
- **V2** adds coordination behavior and negative evidence from verified workspaces, expected payees, and approved architecture.
- **V3** incorporates analyst feedback from prior confirmed abuse and strengthens same-organization context.
- **Residual errors are intentional.** CASE-009 remains ambiguous, while CASE-010 demonstrates that rule-based controls can miss low-signal abuse.
        """
    )

with method_tab:
    st.subheader("Purpose and threat model")
    st.markdown(
        """
This prototype translates investigation judgment into a small, testable platform workflow. It focuses on three synthetic threat scenarios:

1. **Coordinated abuse:** accounts connected through shared devices, payees, networks, timing, or prior-abuse relationships.
2. **API access misuse:** credential use across networks and activity inconsistent with a new account's baseline.
3. **Identity evidence mismatch:** inconsistent organization, domain, or ownership evidence requiring analyst corroboration.

The core review loop is **queue → evidence → rule explanation → human disposition → audit export**.
        """
    )
    st.subheader("Architecture")
    st.code(
        """
app.py                 Streamlit investigation workspace
src/data.py            Deterministic synthetic cases and evidence timelines
src/rules.py           Versioned positive signals and contextual adjustments
src/graph.py           Account relationship visualization
src/workflow.py        Disposition validation and audit-entry creation
src/evaluation.py      Case-level TP / FP / FN / TN evaluation
tests/                 Rules, workflow, evaluation, and data-integrity tests
        """,
        language="text",
    )
    st.subheader("Limitations and responsible-use boundaries")
    st.markdown(
        """
- All entities, labels, relationships, and evidence are **synthetic**; no customer or production platform data is used.
- Rule weights are illustrative product logic, **not regulatory thresholds or legal conclusions**.
- Decisions are stored only in Streamlit session memory. Refreshing, reconnecting, or restarting may clear them; there is no database or external enforcement integration.
- The project does **not** implement sanctions screening, real third-party verification, production appeals, authentication, or access control.
- A graph relationship is an investigative lead, not proof of coordinated abuse. Context and analyst corroboration remain necessary.
- Evaluation on ten hand-authored cases is illustrative and must not be presented as generalized model performance.
        """
    )
