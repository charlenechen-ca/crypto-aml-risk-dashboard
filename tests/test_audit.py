import pytest

from src.audit import list_decisions, record_decision


def test_review_and_evidence_persist_across_connections(tmp_path, monkeypatch):
    monkeypatch.setenv("KYB_AUDIT_DB", str(tmp_path / "audit.db"))
    evidence = {
        "source": "GLEIF",
        "source_url": "https://api.gleif.org/api/v1/lei-records/2549003Q5J2G7ALNU316",
        "retrieved_at": "2026-12-22T00:00:00+00:00",
    }
    audit_id = record_decision(
        "BARCLAYS BANK PLC",
        "2549003Q5J2G7ALNU316",
        "Escalate — corroboration required",
        "Compare the legal entity identifier and registry evidence before disposition.",
        evidence,
    )
    rows = list_decisions()
    assert rows[0]["id"] == audit_id
    assert rows[0]["subject_name"] == "BARCLAYS BANK PLC"
    assert '"source": "GLEIF"' in rows[0]["evidence_json"]


def test_short_rationale_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("KYB_AUDIT_DB", str(tmp_path / "audit.db"))
    with pytest.raises(ValueError, match="at least 20"):
        record_decision(
            "BARCLAYS BANK PLC",
            "2549003Q5J2G7ALNU316",
            "Escalate — corroboration required",
            "Too short",
            {},
        )
