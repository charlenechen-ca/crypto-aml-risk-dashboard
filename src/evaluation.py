"""Case-level evaluation for the three synthetic control versions."""

import pandas as pd

from src.data import get_cases
from src.rules import VERSION_LABELS, evaluate_case


def evaluate_version(version, threshold=40):
    rows = []
    for case in get_cases():
        result = evaluate_case(case, version)
        predicted = result["score"] >= threshold
        actual = case["is_abuse"]
        if predicted and actual:
            outcome = "True positive"
        elif predicted and not actual:
            outcome = "False positive"
        elif not predicted and actual:
            outcome = "False negative"
        else:
            outcome = "True negative"
        rows.append(
            {
                "Case": case["id"],
                "Scenario": case["scenario"],
                "Score": result["score"],
                "Alert": predicted,
                "Synthetic label": "Abuse" if actual else "Legitimate",
                "Outcome": outcome,
            }
        )
    return pd.DataFrame(rows)


def summarize(details, version, threshold):
    counts = details["Outcome"].value_counts()
    tp = int(counts.get("True positive", 0))
    fp = int(counts.get("False positive", 0))
    fn = int(counts.get("False negative", 0))
    tn = int(counts.get("True negative", 0))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "Control": VERSION_LABELS[version],
        "Threshold": threshold,
        "Alerts": tp + fp,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "Precision": precision,
        "Recall": recall,
    }


def compare_versions(threshold=40):
    """Return summary metrics and case-level outcomes for every version."""
    summaries = []
    detail_frames = []
    for version in VERSION_LABELS:
        details = evaluate_version(version, threshold)
        summaries.append(summarize(details, version, threshold))
        details.insert(0, "Control", version.upper())
        detail_frames.append(details)
    return pd.DataFrame(summaries), pd.concat(detail_frames, ignore_index=True)
