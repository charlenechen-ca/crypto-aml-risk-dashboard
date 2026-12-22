import pytest

from src.data import get_case
from src.rules import evaluate_case, risk_tier


def test_shared_service_is_suppressed_by_business_context():
    case = get_case("CASE-004")
    assert evaluate_case(case, "v1")["score"] >= 40
    assert evaluate_case(case, "v2")["score"] < 40
    assert evaluate_case(case, "v3")["score"] < 40


def test_prior_abuse_feedback_increases_v3_score():
    case = get_case("CASE-001")
    assert evaluate_case(case, "v3")["raw_score"] > evaluate_case(case, "v2")["raw_score"]


def test_identity_mismatch_remains_explainable_without_graph_signal():
    result = evaluate_case(get_case("CASE-003"), "v3")
    assert result["score"] == 40
    assert [hit["Rule"] for hit in result["hits"]] == ["R5"]


def test_scores_are_clamped_and_tiered():
    result = evaluate_case(get_case("CASE-001"), "v3")
    assert result["score"] == 100
    assert result["raw_score"] >= 100
    assert risk_tier(result["score"]) == "Critical"


def test_unknown_version_is_rejected():
    with pytest.raises(ValueError):
        evaluate_case(get_case("CASE-001"), "v4")
