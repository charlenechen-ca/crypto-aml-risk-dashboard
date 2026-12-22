from src.data import build_timeline, get_cases
from src.evaluation import compare_versions, evaluate_version


def test_synthetic_case_set_is_complete_and_unique():
    cases = get_cases()
    assert len(cases) == 10
    assert len({case["id"] for case in cases}) == 10
    assert sum(case["is_abuse"] for case in cases) == 5
    for case in cases:
        assert len(build_timeline(case)) == len(case["evidence"])


def test_context_reduces_false_positives_without_claiming_perfection():
    v1 = evaluate_version("v1", threshold=40)
    v2 = evaluate_version("v2", threshold=40)
    v1_fp = int((v1["Outcome"] == "False positive").sum())
    v2_fp = int((v2["Outcome"] == "False positive").sum())
    assert v2_fp < v1_fp
    assert v2_fp == 1
    assert int((v2["Outcome"] == "False negative").sum()) == 1


def test_summary_counts_reconcile_to_ten_cases():
    summary, details = compare_versions(threshold=40)
    assert len(details) == 30
    for _, row in summary.iterrows():
        assert row["TP"] + row["FP"] + row["FN"] + row["TN"] == 10
        assert 0 <= row["Precision"] <= 1
        assert 0 <= row["Recall"] <= 1
