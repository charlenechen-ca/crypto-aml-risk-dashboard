"""Deterministic synthetic cases used by the review lab.

No customer, banking, or OpenAI data is used. Labels exist only to demonstrate
rule evaluation; they are not ground truth from a production environment.
"""

from copy import deepcopy


BASE_FEATURES = {
    "shared_device": 0,
    "shared_payee": 0,
    "shared_ip": 0,
    "api_networks": 1,
    "velocity_ratio": 1.0,
    "account_age_days": 180,
    "coordinated_events": 0,
    "ownership_mismatch": False,
    "same_org": False,
    "verified_workspace": False,
    "expected_payee": False,
    "documented_api_architecture": False,
    "prior_abuse_link": False,
}


CASES = [
    {
        "id": "CASE-001",
        "title": "Coordinated payout ring",
        "scenario": "Coordinated abuse",
        "organization": "Northstar Hospitality Group",
        "account_count": 4,
        "is_abuse": True,
        "features": {
            "shared_device": 3,
            "shared_payee": 3,
            "shared_ip": 2,
            "velocity_ratio": 4.2,
            "account_age_days": 12,
            "coordinated_events": 5,
            "prior_abuse_link": True,
        },
        "evidence": [
            "Three recently created accounts route payouts to the same external payee.",
            "Five account events occur within a narrow time window across two networks.",
            "One linked account was previously associated with a confirmed abuse case.",
        ],
    },
    {
        "id": "CASE-002",
        "title": "API credential used across networks",
        "scenario": "API access misuse",
        "organization": "Helio Automation",
        "account_count": 3,
        "is_abuse": True,
        "features": {
            "api_networks": 4,
            "velocity_ratio": 5.5,
            "account_age_days": 8,
            "coordinated_events": 4,
            "prior_abuse_link": True,
        },
        "evidence": [
            "One API credential appears on four distinct networks within one hour.",
            "Request volume reaches 5.5 times the account's short historical baseline.",
            "The usage pattern is not covered by an approved architecture change.",
        ],
    },
    {
        "id": "CASE-003",
        "title": "Vendor identity mismatch",
        "scenario": "Impersonation risk",
        "organization": "Alder Supply Co.",
        "account_count": 2,
        "is_abuse": True,
        "features": {
            "ownership_mismatch": True,
            "account_age_days": 45,
            "velocity_ratio": 1.4,
        },
        "evidence": [
            "The submitted organization name does not match the domain registration evidence.",
            "The ownership document and external registry extract name different controllers.",
            "No shared-device or transaction-velocity signal is present.",
        ],
    },
    {
        "id": "CASE-004",
        "title": "Verified multi-store operator",
        "scenario": "Legitimate shared infrastructure",
        "organization": "Cedar Hotels",
        "account_count": 5,
        "is_abuse": False,
        "features": {
            "shared_device": 3,
            "shared_payee": 2,
            "shared_ip": 3,
            "velocity_ratio": 1.8,
            "account_age_days": 120,
            "same_org": True,
            "verified_workspace": True,
            "expected_payee": True,
        },
        "evidence": [
            "All stores belong to one verified organization and use a documented workspace.",
            "The shared payee matches the approved centralized finance arrangement.",
            "Activity remains within each store's expected operating pattern.",
        ],
    },
    {
        "id": "CASE-005",
        "title": "Documented product launch",
        "scenario": "Legitimate velocity change",
        "organization": "Juniper Software",
        "account_count": 2,
        "is_abuse": False,
        "features": {
            "api_networks": 2,
            "velocity_ratio": 4.0,
            "account_age_days": 20,
            "same_org": True,
            "verified_workspace": True,
            "documented_api_architecture": True,
        },
        "evidence": [
            "A documented launch explains the sudden increase in request volume.",
            "Two network egress points match the approved deployment architecture.",
            "The organization and workspace have completed verification.",
        ],
    },
    {
        "id": "CASE-006",
        "title": "Routine account activity",
        "scenario": "Normal activity",
        "organization": "Maple Research",
        "account_count": 1,
        "is_abuse": False,
        "features": {},
        "evidence": [
            "No shared identifier, ownership mismatch, or velocity signal is present.",
            "Observed activity is consistent with the verified account profile.",
        ],
    },
    {
        "id": "CASE-007",
        "title": "Coordinated account creation",
        "scenario": "Coordinated abuse",
        "organization": "Unrelated shell profiles",
        "account_count": 4,
        "is_abuse": True,
        "features": {
            "shared_device": 2,
            "shared_ip": 4,
            "velocity_ratio": 3.2,
            "account_age_days": 5,
            "coordinated_events": 6,
            "prior_abuse_link": True,
        },
        "evidence": [
            "Four new accounts appear from related infrastructure within the same review window.",
            "Six creation and access events show coordinated timing.",
            "A prior confirmed-abuse relationship strengthens the escalation rationale.",
        ],
    },
    {
        "id": "CASE-008",
        "title": "Approved shared finance service",
        "scenario": "Legitimate shared payee",
        "organization": "Rowan Services",
        "account_count": 3,
        "is_abuse": False,
        "features": {
            "shared_device": 2,
            "shared_payee": 3,
            "account_age_days": 240,
            "same_org": True,
            "verified_workspace": True,
            "expected_payee": True,
        },
        "evidence": [
            "A shared finance service is documented for three accounts in one organization.",
            "The payee and workspace are consistent with approved onboarding records.",
        ],
    },
    {
        "id": "CASE-009",
        "title": "Unverified seller cohort",
        "scenario": "Ambiguous new accounts",
        "organization": "Independent marketplace sellers",
        "account_count": 3,
        "is_abuse": False,
        "features": {
            "shared_device": 2,
            "velocity_ratio": 3.5,
            "account_age_days": 10,
        },
        "evidence": [
            "Two sellers share a device but have no verified organizational relationship.",
            "Activity rises quickly after account creation, with no coordinated event pattern.",
            "The case remains a deliberate false positive for control-evaluation purposes.",
        ],
    },
    {
        "id": "CASE-010",
        "title": "Low-signal access misuse",
        "scenario": "Low-signal abuse",
        "organization": "Lakeside Media",
        "account_count": 2,
        "is_abuse": True,
        "features": {
            "coordinated_events": 2,
            "account_age_days": 90,
        },
        "evidence": [
            "The synthetic abuse label is not supported by any active high-weight rule.",
            "Two weak timing events do not meet the coordination threshold.",
            "This case is retained to demonstrate a false negative and the limits of rules.",
        ],
    },
]


def get_cases():
    """Return independent case dictionaries with complete default features."""
    cases = deepcopy(CASES)
    for case in cases:
        case["features"] = {**BASE_FEATURES, **case["features"]}
        case["status"] = "Open"
    return cases


def get_case(case_id):
    """Return one synthetic case by identifier."""
    return next(case for case in get_cases() if case["id"] == case_id)


def shared_identifier(case):
    """Choose the most useful relationship label for the evidence graph."""
    features = case["features"]
    if features["shared_payee"] >= 2:
        return "Shared payee", "PAYEE-118"
    if features["shared_device"] >= 2:
        return "Shared device", "DEVICE-042"
    if features["api_networks"] >= 2:
        return "API credential", "KEY-7F2A"
    if features["ownership_mismatch"]:
        return "Ownership evidence", "REGISTRY-MISMATCH"
    if features["shared_ip"] >= 2:
        return "Shared network", "NET-10.24"
    return "Review context", "CASE-CONTEXT"


def build_timeline(case):
    """Create a short, deterministic event timeline from case evidence."""
    account_count = case["account_count"]
    events = []
    for index, evidence in enumerate(case["evidence"]):
        hour = 9 + index * 2
        account_number = index % account_count + 1
        events.append(
            {
                "Time (UTC)": f"2026-12-22 {hour:02d}:15",
                "Account": f"{case['id']}-A{account_number}",
                "Evidence": evidence,
                "Source": "Synthetic event log" if index != 1 else "Analyst evidence review",
            }
        )
    return events
