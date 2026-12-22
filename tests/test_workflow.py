from datetime import datetime, timezone

import pytest

from src.workflow import ACTIONS, create_audit_entry, validate_decision


def test_every_action_creates_a_complete_audit_entry():
    timestamp = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)
    for action in ACTIONS:
        entry = create_audit_entry(
            "CASE-001",
            "v3",
            action,
            "Insufficient evidence — second review required",
            "  Reviewed   all synthetic evidence and documented the rationale.  ",
            now=timestamp,
        )
        assert entry["Disposition"] == action
        assert entry["Control"] == "V3"
        assert entry["Timestamp (UTC)"] == "2026-12-22T15:00:00+00:00"
        assert "  " not in entry["Investigation note"]


def test_short_note_is_rejected():
    with pytest.raises(ValueError, match="at least 12"):
        validate_decision("Approve", "Evidence supports legitimate activity", "short")


def test_invalid_action_and_reason_are_rejected():
    with pytest.raises(ValueError):
        validate_decision("Delete", "Evidence supports legitimate activity", "A sufficiently detailed note")
    with pytest.raises(ValueError):
        validate_decision("Approve", "Unknown", "A sufficiently detailed note")
