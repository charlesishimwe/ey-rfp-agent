import pytest
from pydantic import ValidationError

from src.agents.schemas import ReviewEvidence, ReviewFinding, ReviewOutput


def valid_finding(**overrides):
    data = {
        "finding_id": "ISS-TEST-001",
        "category": "architecture_quality",
        "description": "The proposed interface behavior is not sufficiently specified.",
        "source_evidence": [
            {
                "source_type": "requirement",
                "source_reference": "FR-02",
                "evidence_excerpt": (
                    "The system must allow users to submit questions "
                    "through a web-based interface."
                ),
            },
            {
                "source_type": "architecture_component",
                "source_reference": "Web Interface",
                "evidence_excerpt": (
                    "The component exposes a web interface for question submission."
                ),
            },
        ],
        "evidence_observed": "The component description names a web interface but omits its request contract.",
        "consequence": "The interface cannot be assessed for request validation and error handling.",
        "correction_approaches": [
            "Specify the request and response contract, including validation and error behavior.",
            "Define an API interface specification and verify it with interface-level tests.",
        ],
    }
    data.update(overrides)
    return data


def test_review_finding_accepts_two_distinct_correction_approaches():
    finding = ReviewFinding.model_validate(valid_finding())

    assert len(finding.correction_approaches) == 2
    assert len(finding.source_evidence) == 2
    assert finding.source_evidence[0].source_reference == "FR-02"
    assert finding.source_evidence[1].source_type == "architecture_component"


@pytest.mark.parametrize(
    "approaches",
    [
        [],
        ["Only one approach"],
        ["One", "Two", "Three"],
        ["Same approach", " same   APPROACH "],
        ["Valid approach", "   "],
    ],
)
def test_review_finding_rejects_invalid_correction_approaches(approaches):
    with pytest.raises(ValidationError):
        ReviewFinding.model_validate(
            valid_finding(correction_approaches=approaches)
        )


def test_review_finding_allows_architecture_weakness_without_requirement_id():
    finding = ReviewFinding.model_validate(
        valid_finding(
            source_evidence=[
                {
                    "source_type": "architecture_component",
                    "source_reference": "Human Escalation",
                    "evidence_excerpt": (
                        "Identify questions that require human escalation."
                    ),
                }
            ]
        )
    )

    assert len(finding.source_evidence) == 1
    assert finding.source_evidence[0].source_type == "architecture_component"


def test_review_finding_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ReviewFinding.model_validate(
            valid_finding(unverified_claim="not allowed")
        )


def test_review_output_accepts_structured_findings_without_breaking_legacy_fields():
    finding = ReviewFinding.model_validate(valid_finding())

    review = ReviewOutput.model_validate(
        {
            "approved": False,
            "score": None,
            "findings": [finding.model_dump()],
            "issues": [],
            "recommendations": [],
            "evidence_coverage": "Partial",
            "score_breakdown": {
                "requirements_coverage": 10,
                "evidence_traceability": 10,
                "architecture_quality": 10,
                "risk_analysis_quality": 5,
                "internal_consistency": 5,
                "assumptions_transparency": 2,
            },
        }
    )

    assert len(review.findings) == 1
    assert len(review.findings[0].correction_approaches) == 2
    assert review.issues == []
    assert review.recommendations == []


@pytest.mark.parametrize(
    "evidence",
    [
        [],
        [{"source_type": "requirement", "source_reference": "", "evidence_excerpt": "text"}],
        [{"source_type": "requirement", "source_reference": "FR-02", "evidence_excerpt": ""}],
        [{"source_type": "invented_source", "source_reference": "X-01", "evidence_excerpt": "text"}],
    ],
)
def test_review_finding_rejects_invalid_source_evidence(evidence):
    with pytest.raises(ValidationError):
        ReviewFinding.model_validate(valid_finding(source_evidence=evidence))


def test_review_evidence_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ReviewEvidence.model_validate(
            {
                "source_type": "risk",
                "source_reference": "RISK-001",
                "evidence_excerpt": "Risk evidence.",
                "invented": True,
            }
        )


def test_review_finding_supports_cross_section_evidence():
    finding = ReviewFinding.model_validate(
        valid_finding(
            source_evidence=[
                {
                    "source_type": "requirement",
                    "source_reference": "NFR-04",
                    "evidence_excerpt": "The system must provide logging and monitoring.",
                },
                {
                    "source_type": "risk",
                    "source_reference": "RISK-001",
                    "evidence_excerpt": "The mitigation proposes monitoring each stage.",
                },
            ]
        )
    )

    assert {item.source_type for item in finding.source_evidence} == {
        "requirement",
        "risk",
    }
