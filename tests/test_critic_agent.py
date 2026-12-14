import pytest

from src.agents.critic_agent import (
    calculate_review_score,
    finalize_review,
)
from src.agents.schemas import ReviewOutput, ReviewScoreBreakdown


def make_review(
    *,
    scores=None,
    issues=None,
    coverage="Complete",
    approved=False,
):
    scores = scores or {
        "requirements_coverage": 25,
        "evidence_traceability": 25,
        "architecture_quality": 20,
        "risk_analysis_quality": 15,
        "internal_consistency": 10,
        "assumptions_transparency": 5,
    }

    return ReviewOutput(
        approved=approved,
        score=None,
        issues=issues or [],
        recommendations=[],
        evidence_coverage=coverage,
        score_breakdown=ReviewScoreBreakdown(**scores),
    )


def test_score_breakdown_calculates_exactly_100():
    review = make_review()
    assert calculate_review_score(review) == 100


def test_score_breakdown_calculates_weighted_total():
    review = make_review(scores={
        "requirements_coverage": 20,
        "evidence_traceability": 18,
        "architecture_quality": 16,
        "risk_analysis_quality": 12,
        "internal_consistency": 8,
        "assumptions_transparency": 4,
    })
    assert calculate_review_score(review) == 78


def test_score_of_80_is_approved():
    scores = {
        "requirements_coverage": 20,
        "evidence_traceability": 20,
        "architecture_quality": 15,
        "risk_analysis_quality": 10,
        "internal_consistency": 10,
        "assumptions_transparency": 5,
    }
    result = finalize_review(make_review(scores=scores))
    assert result.score == 80
    assert result.approved is True


def test_score_below_80_cannot_be_approved():
    scores = {
        "requirements_coverage": 23,
        "evidence_traceability": 20,
        "architecture_quality": 16,
        "risk_analysis_quality": 10,
        "internal_consistency": 5,
        "assumptions_transparency": 5,
    }
    result = finalize_review(make_review(scores=scores))
    assert result.score == 79
    assert result.approved is False


def test_findings_remain_recorded_but_do_not_block_score_approval():
    result = finalize_review(
        make_review(issues=["A verified architecture gap exists."])
    )
    assert result.score == 100
    assert result.approved is True
    assert result.issues == ["A verified architecture gap exists."]


@pytest.mark.parametrize("coverage", ["Partial", "Insufficient"])
def test_incomplete_evidence_does_not_override_score_threshold(coverage):
    result = finalize_review(make_review(coverage=coverage))
    assert result.score == 100
    assert result.approved is True


def test_unknown_evidence_coverage_is_rejected():
    with pytest.raises(ValueError, match="Invalid evidence_coverage"):
        finalize_review(make_review(coverage="Good"))


def test_llm_supplied_approval_cannot_override_python_decision():
    result = finalize_review(
        make_review(
            scores={
                "requirements_coverage": 10,
                "evidence_traceability": 10,
                "architecture_quality": 10,
                "risk_analysis_quality": 10,
                "internal_consistency": 5,
                "assumptions_transparency": 5,
            },
            approved=True,
        )
    )
    assert result.score == 50
    assert result.approved is False
