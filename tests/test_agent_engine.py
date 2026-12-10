import pytest
from pydantic import ValidationError

from src.agents.engine import parse_json_response, _describe_schema_fields
from src.agents.schemas import ReviewOutput, Risk, RiskOutput


def test_valid_json_response():
    response = """
    {
        "approved": true,
        "score": 90,
        "issues": [],
        "recommendations": ["Improve documentation"],
        "evidence_coverage": "Good",
        "score_breakdown": {
            "requirements_coverage": 23,
            "evidence_traceability": 23,
            "architecture_quality": 18,
            "risk_analysis_quality": 13,
            "internal_consistency": 9,
            "assumptions_transparency": 4
        }
    }
    """

    result = parse_json_response(response, ReviewOutput)

    assert result.approved is True
    assert result.score == 90
    assert result.score_breakdown.assumptions_transparency == 4


def test_json_inside_markdown_fence():
    response = """
    ```json
    {
        "approved": true,
        "score": 85,
        "issues": [],
        "recommendations": [],
        "evidence_coverage": "Complete",
        "score_breakdown": {
            "requirements_coverage": 22,
            "evidence_traceability": 22,
            "architecture_quality": 17,
            "risk_analysis_quality": 12,
            "internal_consistency": 8,
            "assumptions_transparency": 4
        }
    }
    ```
    """

    result = parse_json_response(response, ReviewOutput)

    assert result.score == 85
    assert result.evidence_coverage == "Complete"


def test_invalid_json_is_rejected():
    with pytest.raises(ValueError):
        parse_json_response(
            "This is not JSON",
            ReviewOutput
        )


def test_invalid_schema_is_rejected():
    response = """
    {
        "approved": true,
        "score": 150,
        "issues": [],
        "recommendations": [],
        "evidence_coverage": "Good",
        "score_breakdown": {
            "requirements_coverage": 23,
            "evidence_traceability": 23,
            "architecture_quality": 18,
            "risk_analysis_quality": 13,
            "internal_consistency": 9,
            "assumptions_transparency": 4
        }
    }
    """

    with pytest.raises(Exception):
        parse_json_response(response, ReviewOutput)


def test_review_score_breakdown_requires_all_categories():
    response = """
    {
        "approved": false,
        "issues": [],
        "recommendations": [],
        "evidence_coverage": "Partial",
        "score_breakdown": {
            "requirements_coverage": 10,
            "evidence_traceability": 10,
            "architecture_quality": 10,
            "risk_analysis_quality": 5,
            "internal_consistency": 5
        }
    }
    """

    with pytest.raises(ValueError):
        parse_json_response(response, ReviewOutput)


def test_nested_schema_description_includes_all_required_risk_fields():
    description = _describe_schema_fields(RiskOutput)

    for field in (
        "risks[].risk_id",
        "risks[].category",
        "risks[].description",
        "risks[].likelihood",
        "risks[].impact",
        "risks[].mitigation",
        "risks[].evidence_or_assumption",
    ):
        assert field in description

    assert "required" in description


def test_valid_risk_output_is_accepted():
    response = """
    {
        "risks": [
            {
                "risk_id": "RISK-001",
                "category": "integration",
                "description": "An unverified integration dependency could delay delivery.",
                "likelihood": "medium",
                "impact": "high",
                "mitigation": "Validate the dependency and test the integration before deployment.",
                "evidence_or_assumption": "Professional assumption; the source does not identify a confirmed integration failure."
            }
        ]
    }
    """

    result = parse_json_response(response, RiskOutput)

    assert len(result.risks) == 1
    assert result.risks[0].risk_id == "RISK-001"
    assert result.risks[0].category == "integration"


def test_incomplete_risk_output_is_rejected_without_fabricated_defaults():
    response = """
    {
        "risks": [
            {
                "risk_id": "NFR-01",
                "description": "A requirement may not be met.",
                "likelihood": "medium",
                "impact": "high"
            }
        ]
    }
    """

    with pytest.raises(ValueError) as exc:
        parse_json_response(response, RiskOutput)

    message = str(exc.value)
    assert "category" in message
    assert "mitigation" in message
    assert "evidence_or_assumption" in message

def test_risk_schema_rejects_blank_or_whitespace_text_fields():
    valid = {
        "risk_id": "RISK-001",
        "category": "security",
        "description": "Unauthorized access may expose customer information.",
        "likelihood": "medium",
        "impact": "high",
        "mitigation": "Apply access controls and validate authorization.",
        "evidence_or_assumption": "The source requires customer information protection.",
    }

    for field in (
        "risk_id",
        "category",
        "description",
        "mitigation",
        "evidence_or_assumption",
    ):
        candidate = dict(valid)
        candidate[field] = "   "
        with pytest.raises(ValidationError):
            Risk.model_validate(candidate)


def test_risk_schema_rejects_unexpected_fields():
    valid = {
        "risk_id": "RISK-001",
        "category": "security",
        "description": "Unauthorized access may expose customer information.",
        "likelihood": "medium",
        "impact": "high",
        "mitigation": "Apply access controls and validate authorization.",
        "evidence_or_assumption": "The source requires customer information protection.",
    }

    candidate = dict(valid, fabricated_field="must not be silently discarded")

    with pytest.raises(ValidationError):
        Risk.model_validate(candidate)


def test_risk_output_rejects_unexpected_top_level_fields():
    with pytest.raises(ValidationError):
        RiskOutput.model_validate({
            "risks": [],
            "unexpected": "must not be silently discarded",
        })


def test_risk_schema_preserves_valid_text_after_whitespace_normalization():
    valid = {
        "risk_id": " RISK-001 ",
        "category": " security ",
        "description": " Unauthorized access may expose customer information. ",
        "likelihood": "medium",
        "impact": "high",
        "mitigation": " Apply access controls and validate authorization. ",
        "evidence_or_assumption": " The source requires customer information protection. ",
    }

    parsed = Risk.model_validate(valid)

    assert parsed.risk_id == "RISK-001"
    assert parsed.category == "security"
    assert parsed.description == (
        "Unauthorized access may expose customer information."
    )




def test_risk_enum_normalizes_case_and_surrounding_whitespace():
    candidate = {
        "risk_id": "RISK-001",
        "category": "integration",
        "description": "An integration dependency could delay delivery.",
        "likelihood": " MEDIUM ",
        "impact": " HIGH ",
        "mitigation": "Validate the dependency before deployment.",
        "evidence_or_assumption": (
            "Professional assumption: the dependency has not yet been validated."
        ),
    }
    risk = Risk.model_validate(candidate)
    assert risk.likelihood == "medium"
    assert risk.impact == "high"


def test_risk_enum_rejects_assumption_as_likelihood():
    candidate = {
        "risk_id": "RISK-001",
        "category": "integration",
        "description": "An integration dependency could delay delivery.",
        "likelihood": "assumption",
        "impact": "high",
        "mitigation": "Validate the dependency before deployment.",
        "evidence_or_assumption": (
            "Professional assumption: the dependency has not yet been validated."
        ),
    }
    with pytest.raises(ValidationError):
        Risk.model_validate(candidate)


def test_risk_schema_rejects_blank_evidence():
    candidate = {
        "risk_id": "RISK-001",
        "category": "integration",
        "description": "An integration dependency could delay delivery.",
        "likelihood": "medium",
        "impact": "high",
        "mitigation": "Validate the dependency before deployment.",
        "evidence_or_assumption": "   ",
    }
    with pytest.raises(ValidationError):
        Risk.model_validate(candidate)


def _critic_response(scores):
    import json

    return json.dumps({
        "approved": False,
        "issues": [],
        "recommendations": [],
        "evidence_coverage": "Partial",
        "score_breakdown": scores,
    })


def test_critic_all_zero_breakdown_gets_specific_retry_and_recovers(monkeypatch):
    from src.agents import engine

    zero_scores = {
        "requirements_coverage": 0,
        "evidence_traceability": 0,
        "architecture_quality": 0,
        "risk_analysis_quality": 0,
        "internal_consistency": 0,
        "assumptions_transparency": 0,
    }
    evidence_based_scores = {
        "requirements_coverage": 18,
        "evidence_traceability": 16,
        "architecture_quality": 13,
        "risk_analysis_quality": 10,
        "internal_consistency": 7,
        "assumptions_transparency": 4,
    }

    responses = [
        _critic_response(zero_scores),
        _critic_response(evidence_based_scores),
    ]
    prompts = []

    def fake_generate_response(prompt):
        prompts.append(prompt)
        return responses.pop(0)

    monkeypatch.setattr(engine, "generate_response", fake_generate_response)

    result = engine.run_agent(
        "critic_reviewer.txt",
        ReviewOutput,
        instructions="Evaluate the supplied solution evidence.",
    )

    assert result.score_breakdown.requirements_coverage == 18
    assert result.score_breakdown.evidence_traceability == 16
    assert len(prompts) == 2
    assert "Re-evaluate these six categories separately" in prompts[1]
    assert "Use zero only when the evidence genuinely provides no basis" in prompts[1]
    assert "Do not inflate scores" in prompts[1]


def test_critic_repeated_all_zero_breakdowns_are_still_rejected(monkeypatch):
    from src.agents import engine

    zero_scores = {
        "requirements_coverage": 0,
        "evidence_traceability": 0,
        "architecture_quality": 0,
        "risk_analysis_quality": 0,
        "internal_consistency": 0,
        "assumptions_transparency": 0,
    }

    calls = []

    def fake_generate_response(prompt):
        calls.append(prompt)
        return _critic_response(zero_scores)

    monkeypatch.setattr(engine, "generate_response", fake_generate_response)

    with pytest.raises(RuntimeError, match="all-zero score breakdown"):
        engine.run_agent(
            "critic_reviewer.txt",
            ReviewOutput,
            instructions="Evaluate the supplied solution evidence.",
        )

    assert len(calls) == 3


def test_risk_schema_failure_gets_complete_field_retry(monkeypatch):
    import json
    from src.agents import engine

    incomplete = {
        "risks": [{
            "risk_id": "RISK-001",
            "description": "Sensitive information could be exposed.",
        }]
    }

    complete = {
        "risks": [{
            "risk_id": "RISK-001",
            "category": "security_privacy",
            "description": "Sensitive information could be exposed.",
            "likelihood": "medium",
            "impact": "high",
            "mitigation": "Apply and verify appropriate access controls.",
            "evidence_or_assumption":
                "Professional assumption: The RFP does not confirm the controls.",
        }]
    }

    responses = [json.dumps(incomplete), json.dumps(complete)]
    prompts = []

    def fake_generate_response(prompt):
        prompts.append(prompt)
        return responses.pop(0)

    monkeypatch.setattr(engine, "generate_response", fake_generate_response)

    result = engine.run_agent(
        "risk_analyst.txt",
        RiskOutput,
        instructions="Analyze the supplied RFP and solution risks.",
    )

    assert len(result.risks) == 1
    assert result.risks[0].risk_id == "RISK-001"
    assert result.risks[0].category == "security_privacy"
    assert len(prompts) == 2
    assert "all seven required fields" in prompts[1]
    assert "evidence_or_assumption" in prompts[1]
    assert "Do not add empty strings, null values" in prompts[1]

def test_critic_overflow_gets_prioritization_retry_and_recovers(monkeypatch):
    import json
    from src.agents import engine

    oversized = {
        "approved": False,
        "issues": [f"Evidence-supported finding {i}" for i in range(9)],
        "recommendations": [f"Recommendation {i}" for i in range(9)],
        "evidence_coverage": "Partial",
        "score_breakdown": {
            "requirements_coverage": 18,
            "evidence_traceability": 16,
            "architecture_quality": 13,
            "risk_analysis_quality": 10,
            "internal_consistency": 7,
            "assumptions_transparency": 4,
        },
    }

    valid = {
        **oversized,
        "issues": oversized["issues"][:8],
        "recommendations": oversized["recommendations"][:8],
    }

    responses = [json.dumps(oversized), json.dumps(valid)]
    prompts = []

    def fake_generate_response(prompt):
        prompts.append(prompt)
        return responses.pop(0)

    monkeypatch.setattr(engine, "generate_response", fake_generate_response)

    result = engine.run_agent(
        "critic_reviewer.txt",
        ReviewOutput,
        instructions="Evaluate the supplied solution evidence.",
    )

    assert len(result.issues) == 8
    assert len(result.recommendations) == 8
    assert len(prompts) == 2
    assert "exceeded the review output list limit" in prompts[1].lower()
    assert "Prioritize the most consequential findings." in prompts[1]
