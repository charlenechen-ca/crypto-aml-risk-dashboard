"""Validation and audit-entry creation for human-in-the-loop review."""

from datetime import datetime, timezone


ACTIONS = ("Approve", "Restrict", "Suspend", "Escalate")
REASON_CODES = (
    "Evidence supports legitimate activity",
    "Coordinated account relationships",
    "Access behavior inconsistent with verified profile",
    "Identity or ownership evidence mismatch",
    "Insufficient evidence — second review required",
)


def validate_decision(action, reason_code, note):
    if action not in ACTIONS:
        raise ValueError("Select a supported disposition.")
    if reason_code not in REASON_CODES:
        raise ValueError("Select a supported reason code.")
    cleaned_note = " ".join(note.split())
    if len(cleaned_note) < 12:
        raise ValueError("Add an investigation note of at least 12 characters.")
    if len(cleaned_note) > 1000:
        raise ValueError("Keep the investigation note under 1,000 characters.")
    return cleaned_note


def create_audit_entry(case_id, control_version, action, reason_code, note, now=None):
    cleaned_note = validate_decision(action, reason_code, note)
    timestamp = now or datetime.now(timezone.utc)
    return {
        "Timestamp (UTC)": timestamp.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "Case": case_id,
        "Control": control_version.upper(),
        "Disposition": action,
        "Reason code": reason_code,
        "Investigation note": cleaned_note,
    }
