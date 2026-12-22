# Continuous KYB & Ownership Integrity Monitor

A real-public-data KYB investigation prototype built with Streamlit. It combines GLEIF legal-entity and published parent records, official OFAC SDN primary names and aliases, optional Companies House registry / PSC retrieval, and persistent analyst adjudication.

**No synthetic companies, fabricated PSC records, fraud labels, or automatic enforcement.** A similar name is always presented as a candidate requiring corroboration, not a confirmed sanctions match.

## Investigation workflows

### GLEIF entity and ownership review

1. Search the official GLEIF API by legal name and optional country.
2. Select a real LEI record and inspect status, jurisdiction, legal form, registration authority, and source timestamp.
3. Retrieve direct and ultimate parent entities only when GLEIF publishes those relationships.
4. Screen the subject and published parents against the cached OFAC SDN list and aliases.
5. Persist an analyst decision with the entity evidence, list snapshot, threshold, and candidates.

### Direct OFAC candidate screening

- Download and validate the official `sdn.csv` and `alt.csv` files.
- Join aliases to primary SDN records.
- Normalize Unicode, punctuation, and spacing; rank similarity candidates with conservative subset handling.
- Record an analyst dismissal, escalation, or second-review requirement with an evidence snapshot.

### Companies House registry and PSC

When `CH_API_KEY` is configured, the application retrieves a live company profile and PSC list through the official API. The interface minimizes PSC fields and excludes dates of birth and full addresses. Without a key, the integration remains explicitly disabled; the app does not scrape the website or insert fallback companies.

## Engineering controls

- Bounded HTTP timeouts and retries for transient responses.
- Atomic OFAC cache replacement only after both files pass schema and row-count validation.
- Snapshot timestamp, source URLs, SHA-256 hash, and row counts.
- One-hour GLEIF application cache to reduce repeated requests.
- Append-only application audit records in local SQLite, including JSON evidence snapshots.
- Automated tests using recorded **real official public responses**, not invented entities.

## Project structure

```text
app.py                           Streamlit investigation workspace
src/clients/gleif.py             GLEIF entity and published parent retrieval
src/clients/ofac.py              OFAC SDN / alias download, validation, and cache
src/clients/companies_house.py   Optional authenticated registry and PSC client
src/matching.py                  Conservative candidate generation
src/models.py                    Shared entity, entry, and candidate models
src/audit.py                     Persistent analyst decisions and evidence snapshots
src/graph.py                     Published parent-relationship visualization
tests/fixtures/                  Recorded official public API / file samples
```

## Run locally

```bash
git clone https://github.com/charlenechen-ca/crypto-aml-risk-dashboard.git
cd crypto-aml-risk-dashboard
git checkout kyb-ubo-integrity
python -m pip install -r requirements.txt
streamlit run app.py
```

The GLEIF and OFAC workflows require no API key. Use **Download / refresh OFAC SDN** in the sidebar before screening.

To enable Companies House:

```bash
export CH_API_KEY='your-companies-house-key'
streamlit run app.py
```

Optional runtime paths:

```bash
export KYB_CACHE_DIR='.cache'
export KYB_AUDIT_DB='.cache/kyb_audit.db'
```

Never commit API keys, cached audit databases, or confidential analyst notes.

## Tests

```bash
pytest -q
```

The GLEIF fixture is a recorded official response for two public Barclays LEI records retrieved on 2026-12-22. The OFAC fixtures contain the first records and aliases from the official files downloaded on the same date. Network access is not required for the test suite.

## Official sources

- GLEIF API: https://www.gleif.org/en/lei-data/gleif-api
- OFAC Sanctions List Service: https://ofac.treasury.gov/sanctions-list-service
- Companies House Public Data API: https://developer-specs.company-information.service.gov.uk/

Review the current source terms and attribution requirements before redistribution or commercial use.

## Decision boundaries and limitations

- This branch screens **OFAC SDN primary names and aliases only**. It does not include the non-SDN consolidated list, other jurisdictions, PEP data, or adverse media.
- No candidate in one cached list is not a universal clearance. List freshness and scope are part of every review.
- Name similarity is not identity resolution. Confirm or dismiss candidates using independent authoritative identifiers.
- GLEIF parent relationships are not a complete UBO determination. Missing relationships and reporting exceptions require additional review.
- Registry discrepancies are not proof of fraud or shell-company status.
- This is a local, single-user portfolio prototype. It does not include authentication, RBAC, multi-user concurrency control, production secrets management, or account enforcement.
- Companies House live retrieval cannot be verified in this runtime until a valid API key is supplied.
