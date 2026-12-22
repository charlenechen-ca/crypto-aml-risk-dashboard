# Account Integrity Review Lab

A synthetic, human-in-the-loop investigation workspace built with Streamlit. The project extends the repository's original AML scenario-scoring concept into account-integrity review: linked-account evidence, explainable controls, analyst dispositions, and audit export.

**This is a portfolio prototype. It uses no customer or production platform data and does not perform real enforcement.**

## Core review loop

**Queue → Evidence → Rule explanation → Human disposition → Audit export**

The workspace supports:

- **Coordinated abuse:** shared devices, payees, networks, event timing, and prior-abuse relationships.
- **API access misuse:** credential use across networks and deviations from a new account's activity baseline.
- **Identity evidence mismatch:** inconsistent organization, domain, or ownership evidence.
- **Human review:** Approve, Restrict, Suspend, or Escalate with a required reason code and investigation note.
- **Control evaluation:** case-level true positives, false positives, false negatives, and true negatives across three rule versions.

## Why the project is not a generic scoring dashboard

A risk score never triggers an account action by itself. The analyst can inspect the account relationship graph, review positive signals and contextual adjustments, read the evidence timeline, and document a proportionate disposition. Audit entries can be exported as CSV for the current session.

The case set intentionally retains an ambiguous false positive and a low-signal false negative. A relationship is treated as an investigative lead, not proof of abuse.

## Control versions

| Version | Logic | Evaluation purpose |
| --- | --- | --- |
| V1 | Shared identifiers and velocity | Establish a simple baseline and expose context-free false positives |
| V2 | Coordination behavior plus verified workspace, expected payee, and deployment context | Test whether business evidence improves triage |
| V3 | Analyst feedback from prior confirmed abuse and stronger organization context | Demonstrate a human-feedback control iteration |

All weights are illustrative product logic. They are not regulatory thresholds, legal conclusions, or generalized model-performance claims.

## Project structure

```text
app.py                 Streamlit investigation workspace
src/data.py            Ten deterministic synthetic cases and evidence timelines
src/rules.py           Versioned positive signals and contextual adjustments
src/graph.py           Account relationship visualization
src/workflow.py        Disposition validation and audit-entry creation
src/evaluation.py      Case-level control evaluation
tests/                 Rules, workflow, evaluation, and data-integrity tests
```

## Run locally

```bash
git clone https://github.com/charlenechen-ca/crypto-aml-risk-dashboard.git
cd crypto-aml-risk-dashboard
python -m pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
pytest -q
```

## Session and data boundaries

- All organizations, accounts, labels, relationships, and evidence are synthetic.
- Decisions are stored only in Streamlit session memory. Refreshing, reconnecting, or restarting may clear them.
- There is no database, authentication, external enforcement integration, or production appeal workflow.
- The project does not implement sanctions screening or real third-party identity verification.
- The original cryptocurrency price-forecasting content is not part of this branch's account-integrity prototype.

## Resume-safe description

> Built a synthetic account-integrity investigation prototype with linked-account analysis, explainable rule controls, and a human-in-the-loop disposition workflow; added reason-coded audit records and case-level evaluation across three control versions.

This description should only be used for functionality present in the reviewed branch. It does not claim production deployment or real customer investigations.
