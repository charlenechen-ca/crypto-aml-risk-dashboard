"""Continuous KYB & Ownership Integrity Monitor — official public data only."""

import pandas as pd
import streamlit as st

from src.audit import DECISIONS, list_decisions, record_decision
from src.clients.companies_house import CompaniesHouseClient
from src.clients.gleif import GLEIFClient
from src.clients.http import ConfigurationError, SourceError
from src.clients.ofac import load_entries, load_metadata, refresh_ofac
from src.graph import build_ownership_graph
from src.matching import screen_name


st.set_page_config(page_title="KYB & Ownership Integrity Monitor", layout="wide")
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
    :root { --bg:#050810; --panel:#0c1220; --raised:#111a2b; --border:#263451;
      --text:#e2e8f0; --muted:#a3b0c2; --cyan:#22d3ee; --mint:#34d399; --amber:#fbbf24; }
    .stApp { background:var(--bg); color:var(--text); font-family:'IBM Plex Sans',sans-serif; }
    [data-testid="stHeader"] { background:var(--bg); }
    [data-testid="stSidebar"] { background:#080d18; border-right:1px solid var(--border); }
    h1,h2,h3 { color:var(--text); letter-spacing:-0.02em; }
    h1 { font-size:2rem !important; } h2 { font-size:1.35rem !important; } h3 { font-size:1.08rem !important; }
    p,label,.stMarkdown { font-size:1rem; line-height:1.55; }
    .kicker { color:var(--cyan); font:600 .75rem 'IBM Plex Mono',monospace; letter-spacing:.16em; text-transform:uppercase; }
    .subtitle { color:var(--muted); max-width:78ch; margin:.35rem 0 1rem; }
    .status { color:var(--mint); font:500 .75rem 'IBM Plex Mono',monospace; letter-spacing:.07em; text-transform:uppercase; }
    .decision-boundary { border-top:1px solid var(--border); border-bottom:1px solid var(--border);
      padding:.75rem 0; margin:.75rem 0; color:var(--muted); }
    [data-testid="stMetric"] { background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:.85rem 1rem; }
    [data-testid="stMetricLabel"] { color:var(--muted); font-family:'IBM Plex Mono',monospace; }
    [data-testid="stMetricValue"] { color:var(--text); font-family:'IBM Plex Mono',monospace; }
    [data-testid="stTabs"] button { font-family:'IBM Plex Mono',monospace; font-size:.82rem; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:var(--cyan); }
    .stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button { min-height:44px;
      border-radius:8px; border:1px solid var(--cyan); background:var(--cyan); color:#082f49; font-weight:650; }
    button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible { outline:2px solid var(--amber) !important; outline-offset:2px !important; }
    [data-testid="stDataFrame"] { border:1px solid var(--border); border-radius:8px; }
    [data-testid="stAlert"] { background:var(--raised); border:1px solid var(--border); color:var(--text); }
    div[data-baseweb="select"] > div,input,textarea { background:var(--panel) !important; color:var(--text) !important; border-color:var(--border) !important; }
    code { font-family:'IBM Plex Mono',monospace; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_gleif_search(name, country, limit):
    return GLEIFClient().search(name, country, limit)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_gleif_bundle(lei):
    return GLEIFClient().get_bundle(lei)


@st.cache_resource(show_spinner=False)
def cached_ofac_entries(list_sha):
    return load_entries()


def candidate_rows(candidates):
    return [
        {
            "Score": item.score,
            "Strength": item.strength,
            "Matched name": item.matched_name,
            "Basis": item.match_basis,
            "Listed name": item.listed_name,
            "SDN ID": item.sanctions_id,
            "Type": item.entry_type,
            "Program": item.program,
        }
        for item in candidates
    ]


def render_decision_form(key, subject_name, subject_id, candidates, evidence):
    st.subheader("Analyst adjudication")
    st.caption("Record a review decision, not an automated sanctions determination. Do not enter confidential customer data.")
    with st.form(key, clear_on_submit=True):
        decision = st.selectbox("Review decision", DECISIONS)
        rationale = st.text_area(
            "Corroboration rationale",
            placeholder="Document identifiers compared, conflicting evidence, and why the candidate is dismissed or escalated.",
            height=140,
            max_chars=2000,
        )
        submitted = st.form_submit_button("Persist review decision", width="stretch")
    if submitted:
        try:
            audit_id = record_decision(
                subject_name,
                subject_id,
                decision,
                rationale,
                {**evidence, "candidates": [item.public_dict() for item in candidates]},
            )
            st.success(f"Review decision persisted as audit record {audit_id}.")
        except ValueError as error:
            st.error(str(error))


st.markdown('<div class="kicker">Official Public Data / Evidence-Led Review</div>', unsafe_allow_html=True)
st.title("Continuous KYB & Ownership Integrity Monitor")
st.markdown(
    '<div class="subtitle">Legal-entity discovery, published parent relationships, OFAC SDN and alias screening, '
    'and persistent analyst adjudication. No synthetic entities, no fraud labels, and no automatic enforcement.</div>',
    unsafe_allow_html=True,
)
st.markdown('<div class="status">● Public-data prototype · candidate matches require corroboration</div>', unsafe_allow_html=True)

metadata = load_metadata()
ch_client = CompaniesHouseClient()
with st.sidebar:
    st.header("Source controls")
    st.markdown("**GLEIF**  \nKeyless LEI API")
    st.markdown(f"**Companies House**  \n{'Configured' if ch_client.configured else 'API key required'}")
    st.markdown(f"**OFAC SDN cache**  \n{'Loaded' if metadata else 'Not loaded'}")
    if st.button("Download / refresh OFAC SDN", width="stretch"):
        try:
            with st.spinner("Downloading and validating official SDN and alias files…"):
                metadata = refresh_ofac()
            cached_ofac_entries.clear()
            st.success(f"Loaded {metadata['sdn_records']:,} SDN records and {metadata['alias_records']:,} aliases.")
        except SourceError as error:
            st.error(str(error))
    threshold = st.slider("Candidate similarity threshold", 70, 100, 85, 1)
    st.divider()
    st.caption("OFAC files are cached locally. GLEIF responses are cached for one hour. Audit records use local SQLite.")

entries = cached_ofac_entries(metadata["sha256"]) if metadata else []
metric_cols = st.columns(4)
metric_cols[0].metric("SDN records", f"{metadata['sdn_records']:,}" if metadata else "Not loaded")
metric_cols[1].metric("Published aliases", f"{metadata['alias_records']:,}" if metadata else "Not loaded")
metric_cols[2].metric("Match threshold", threshold)
metric_cols[3].metric("Persisted reviews", len(list_decisions(500)))

st.divider()
gleif_tab, screening_tab, ch_tab, audit_tab = st.tabs(
    ["GLEIF entity & ownership", "OFAC candidate screening", "Companies House", "Audit & provenance"]
)

with gleif_tab:
    st.subheader("Legal-entity discovery")
    with st.form("gleif_search_form"):
        search_cols = st.columns([3, 1, 1])
        legal_name = search_cols[0].text_input("Legal entity name", placeholder="Enter the registered legal name")
        country = search_cols[1].text_input("Country", max_chars=2, placeholder="GB")
        limit = search_cols[2].selectbox("Result limit", [5, 10, 20], index=1)
        include_sole = st.checkbox("Include sole proprietors", value=False)
        search_submitted = st.form_submit_button("Search GLEIF", width="stretch")
    if search_submitted:
        try:
            with st.spinner("Retrieving official GLEIF records…"):
                results = cached_gleif_search(legal_name, country, limit)
            if not include_sole:
                results = [item for item in results if item.category != "SOLE_PROPRIETOR"]
            st.session_state.gleif_results = results
            st.session_state.pop("selected_lei", None)
        except (SourceError, ValueError) as error:
            st.error(str(error))

    results = st.session_state.get("gleif_results", [])
    if not results:
        st.info("Search GLEIF to retrieve real legal-entity records. Empty results are shown as empty; no fallback entities are supplied.")
    else:
        options = {item.lei: item for item in results}
        selected_lei = st.selectbox(
            "Select a legal entity",
            options=list(options),
            format_func=lambda lei: f"{options[lei].legal_name} · {lei} · {options[lei].jurisdiction}",
            key="selected_lei",
        )
        try:
            bundle = cached_gleif_bundle(selected_lei)
            entity = bundle.subject
            st.subheader(entity.legal_name)
            facts = [
                {"Field": "LEI", "Value": entity.lei},
                {"Field": "Entity status", "Value": entity.status or "Not published"},
                {"Field": "Jurisdiction", "Value": entity.jurisdiction or "Not published"},
                {"Field": "Category", "Value": entity.category or "Not published"},
                {"Field": "Legal form", "Value": entity.legal_form or "Not published"},
                {"Field": "Registration authority", "Value": entity.registration_authority or "Not published"},
                {"Field": "Registration identifier", "Value": entity.registration_id or "Not published"},
                {"Field": "Legal-address city / country", "Value": " / ".join(filter(None, [entity.city, entity.country])) or "Not published"},
                {"Field": "Retrieved at", "Value": entity.retrieved_at},
            ]
            st.dataframe(pd.DataFrame(facts), hide_index=True, width="stretch")
            st.markdown(f"[Open official GLEIF record]({entity.source_url})")

            st.subheader("Published ownership relationships")
            st.caption("GLEIF Level 2 relationship data is not a complete UBO determination and contains no inferred ownership percentages.")
            st.plotly_chart(build_ownership_graph(bundle), width="stretch", config={"displayModeBar": False})
            if not bundle.direct_parent:
                st.info("No direct-parent relationship is published for this record. This is not evidence that no parent exists.")
            if not bundle.ultimate_parent:
                st.info("No ultimate-parent relationship is published for this record. Reporting exceptions and missing relationships require separate review.")

            st.subheader("Entity and parent candidate screening")
            all_candidates = []
            candidate_entities = []
            if not entries:
                st.info("Load the official OFAC SDN and alias files from the sidebar to screen this entity and its published parents.")
            else:
                for reviewed_entity in bundle.entities():
                    candidates = screen_name(reviewed_entity.legal_name, entries, threshold, entity_only=True)
                    for candidate in candidates:
                        all_candidates.append(candidate)
                        candidate_entities.append(reviewed_entity.legal_name)
                if all_candidates:
                    rows = candidate_rows(all_candidates)
                    for row, reviewed_name in zip(rows, candidate_entities):
                        row["Reviewed entity"] = reviewed_name
                    st.warning("Name-similarity candidates are investigative leads, not confirmed sanctions matches.")
                    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
                else:
                    st.info("No candidates met the selected threshold in this SDN snapshot. This is not a universal sanctions clearance.")
                render_decision_form(
                    "gleif_decision_form",
                    entity.legal_name,
                    entity.lei,
                    all_candidates,
                    {
                        "workflow": "GLEIF entity and published-parent review",
                        "entity": entity.public_dict(),
                        "direct_parent": bundle.direct_parent.public_dict() if bundle.direct_parent else None,
                        "ultimate_parent": bundle.ultimate_parent.public_dict() if bundle.ultimate_parent else None,
                        "ofac": metadata,
                        "threshold": threshold,
                    },
                )
        except (SourceError, ValueError) as error:
            st.error(str(error))

with screening_tab:
    st.subheader("Direct OFAC SDN and alias screening")
    st.caption("This screen covers the cached SDN list only. It does not include non-SDN consolidated programs or other jurisdictions.")
    with st.form("ofac_screen_form"):
        query = st.text_input("Name to screen", placeholder="Enter an entity name")
        entity_only = st.checkbox("Entity records only", value=True)
        screen_submitted = st.form_submit_button("Screen cached SDN list", width="stretch", disabled=not entries)
    if screen_submitted:
        try:
            st.session_state.screen_query = query
            st.session_state.screen_candidates = screen_name(query, entries, threshold, entity_only=entity_only)
            st.session_state.screen_metadata = metadata
            st.session_state.screen_threshold = threshold
        except ValueError as error:
            st.error(str(error))

    if "screen_candidates" in st.session_state:
        candidates = st.session_state.screen_candidates
        query = st.session_state.screen_query
        st.markdown(f"**Reviewed name:** {query}")
        if candidates:
            st.warning("Candidate only. Compare legal identifiers, jurisdiction, addresses, and other authoritative evidence before any decision.")
            st.dataframe(pd.DataFrame(candidate_rows(candidates)), hide_index=True, width="stretch")
        else:
            st.info("No candidates met the selected threshold in this SDN snapshot. No conclusion is made about other lists or future designations.")
        render_decision_form(
            "ofac_decision_form",
            query,
            "DIRECT-NAME-SCREEN",
            candidates,
            {
                "workflow": "Direct OFAC SDN name screen",
                "query": query,
                "ofac": st.session_state.screen_metadata,
                "threshold": st.session_state.screen_threshold,
            },
        )

with ch_tab:
    st.subheader("Companies House registry and PSC")
    if not ch_client.configured:
        st.info(
            "Companies House is not configured. Set CH_API_KEY in the runtime environment to enable live registry and PSC queries. "
            "The application does not scrape the public website or substitute sample companies."
        )
        st.code("export CH_API_KEY='your-companies-house-key'", language="bash")
    with st.form("companies_house_form"):
        company_number = st.text_input("UK company number", placeholder="Eight-character company number")
        ch_submitted = st.form_submit_button(
            "Retrieve registry and PSC records",
            width="stretch",
            disabled=not ch_client.configured,
        )
    if ch_submitted:
        try:
            with st.spinner("Retrieving Companies House records…"):
                st.session_state.ch_bundle = ch_client.get_bundle(company_number)
        except (SourceError, ConfigurationError, ValueError) as error:
            st.error(str(error))

    if "ch_bundle" in st.session_state:
        bundle = st.session_state.ch_bundle
        profile = bundle["profile"]
        address = profile.get("registered_office_address") or {}
        facts = [
            {"Field": "Company name", "Value": profile.get("company_name", "")},
            {"Field": "Company number", "Value": profile.get("company_number", "")},
            {"Field": "Status", "Value": profile.get("company_status", "Not published")},
            {"Field": "Created", "Value": profile.get("date_of_creation", "Not published")},
            {"Field": "Jurisdiction", "Value": profile.get("jurisdiction", "Not published")},
            {"Field": "Type", "Value": profile.get("type", "Not published")},
            {"Field": "SIC codes", "Value": ", ".join(profile.get("sic_codes", [])) or "Not published"},
            {"Field": "Registered locality / country", "Value": " / ".join(filter(None, [address.get("locality"), address.get("country")])) or "Not published"},
            {"Field": "Retrieved at", "Value": bundle["retrieved_at"]},
        ]
        st.dataframe(pd.DataFrame(facts), hide_index=True, width="stretch")
        st.subheader("Persons with Significant Control — minimized view")
        psc_rows = [
            {
                "Name": item.get("name", "Not published"),
                "Kind": item.get("kind", ""),
                "Nature of control": "; ".join(item.get("natures_of_control", [])),
                "Country of residence": item.get("country_of_residence", ""),
                "Notified on": item.get("notified_on", ""),
                "Ceased on": item.get("ceased_on", ""),
            }
            for item in bundle["psc"]
        ]
        if psc_rows:
            st.dataframe(pd.DataFrame(psc_rows), hide_index=True, width="stretch")
            st.caption("Dates of birth, full addresses, and other non-required fields are intentionally excluded from this view.")
        else:
            st.info("No PSC items were returned. Review PSC statements and registry context before treating the ownership picture as complete.")
        for url in bundle["source_urls"]:
            st.markdown(f"[Official Companies House resource]({url})")

with audit_tab:
    st.subheader("Source provenance")
    provenance_cols = st.columns(3)
    provenance_cols[0].markdown("**GLEIF**\n\nKeyless API; entity and published parent records; one-hour application cache.")
    provenance_cols[1].markdown("**OFAC**\n\nOfficial SDN and alias files; local snapshot hash and download timestamp.")
    provenance_cols[2].markdown("**Companies House**\n\nLive API only when CH_API_KEY is configured; no web scraping fallback.")
    if metadata:
        st.json(metadata)
    else:
        st.info("No OFAC snapshot has been loaded in this runtime.")

    st.subheader("Persistent review audit")
    decisions = list_decisions(500)
    if decisions:
        audit_df = pd.DataFrame(decisions)
        display_df = audit_df.drop(columns=["evidence_json"])
        st.dataframe(display_df, hide_index=True, width="stretch")
        st.download_button(
            "Download complete audit CSV",
            data=audit_df.to_csv(index=False).encode("utf-8"),
            file_name="kyb-review-audit.csv",
            mime="text/csv",
        )
        st.caption("CSV includes the evidence snapshot JSON for each review. Application records are append-only; SQLite file permissions remain a deployment responsibility.")
    else:
        st.info("No analyst decisions have been persisted in this runtime.")

    st.subheader("Decision boundaries")
    st.markdown(
        """
- A similar name is a **candidate**, not a confirmed sanctions match.
- No candidate in one cached list is not a universal clearance.
- A registry discrepancy is not proof of a shell company, fraud, or illicit ownership.
- GLEIF parent relationships are published relationship records, not a complete UBO analysis.
- This prototype does not enforce account restrictions, provide legal advice, or replace authorized compliance review.
        """
    )
