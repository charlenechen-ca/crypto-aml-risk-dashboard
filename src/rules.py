"""Explainable, versioned controls for synthetic account-integrity cases."""

VERSION_LABELS = {
    "v1": "V1 · Identifier and velocity rules",
    "v2": "V2 · + behavior and business context",
    "v3": "V3 · + analyst feedback",
}


def risk_tier(score):
    if score >= 70:
        return "Critical"
    if score >= 40:
        return "High"
    if score >= 20:
        return "Medium"
    return "Low"


def evaluate_case(case, version="v3"):
    """Return a clamped score and every positive or contextual rule contribution.

    Weights are illustrative product logic, not regulatory thresholds or a claim
    that any single signal proves fraud.
    """
    if version not in VERSION_LABELS:
        raise ValueError(f"Unknown control version: {version}")

    f = case["features"]
    hits = []

    def add(code, label, points, active):
        if active:
            hits.append({"Rule": code, "Evidence / adjustment": label, "Points": points})

    device_weight = 30 if version == "v1" else 20
    payee_weight = 30 if version == "v1" else 20
    network_weight = 20 if version == "v1" else 10

    add(
        "R1",
        f"Shared device appears across {f['shared_device']} accounts",
        device_weight,
        f["shared_device"] >= 2,
    )
    add(
        "R2",
        f"Shared payee appears across {f['shared_payee']} accounts",
        payee_weight,
        f["shared_payee"] >= 2,
    )
    add(
        "R3",
        f"Shared network appears across {f['shared_ip']} accounts",
        network_weight,
        f["shared_ip"] >= 2,
    )
    add(
        "R4",
        f"API credential is observed on {f['api_networks']} networks",
        25,
        f["api_networks"] >= 2,
    )
    add(
        "R5",
        "Organization, domain, or ownership evidence is inconsistent",
        40,
        f["ownership_mismatch"],
    )
    add(
        "R6",
        f"Activity reaches {f['velocity_ratio']}× baseline on a new account"
        if version != "v1"
        else f"Activity reaches {f['velocity_ratio']}× baseline",
        25,
        f["velocity_ratio"] >= 3
        and (version == "v1" or f["account_age_days"] < 30),
    )
    add(
        "R7",
        f"{f['coordinated_events']} events meet the synthetic coordination window",
        25,
        version in {"v2", "v3"} and f["coordinated_events"] >= 3,
    )
    add(
        "R8",
        "Analyst feedback links the case to prior confirmed abuse",
        25,
        version == "v3" and f["prior_abuse_link"],
    )

    shared_identifier_present = any(
        f[key] >= 2 for key in ("shared_device", "shared_payee", "shared_ip")
    )
    add(
        "C1",
        "Verified same-organization workspace reduces identifier-only suspicion",
        -10 if version == "v2" else -20,
        version in {"v2", "v3"}
        and f["same_org"]
        and f["verified_workspace"]
        and shared_identifier_present,
    )
    add(
        "C2",
        "Expected centralized payee is supported by onboarding evidence",
        -20,
        version in {"v2", "v3"} and f["expected_payee"] and f["shared_payee"] >= 2,
    )
    add(
        "C3",
        "Documented deployment architecture explains multiple API networks",
        -20,
        version in {"v2", "v3"}
        and f["documented_api_architecture"]
        and f["api_networks"] >= 2,
    )

    raw_score = sum(hit["Points"] for hit in hits)
    score = max(0, min(100, raw_score))
    return {
        "case_id": case["id"],
        "version": version,
        "score": score,
        "raw_score": raw_score,
        "tier": risk_tier(score),
        "hits": hits,
    }
