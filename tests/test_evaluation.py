from src.evaluation import evaluate_analysis


def test_evaluation_detects_complete_and_consistent_output():
    source = "FR-01 User login. NFR-01 Secure access."

    analysis = {
        "requirements": {
            "requirements": [
                {"id": "FR-01"},
                {"id": "NFR-01"},
            ]
        },
        "architecture": {
            "components": [
                {"name": "Authentication"},
                {"name": "Security"},
            ]
        },
        "risks": {
            "risks": [
                {"description": "Security risk"}
            ]
        },
        "review": {
            "approved": True,
            "score": 90,
        },
        "final_status": "approved",
        "revision_count": 0,
    }

    result = evaluate_analysis(analysis, source)

    assert result["score_percent"] == 100
    assert result["unsupported_requirement_ids"] == []
    assert result["passed_checks"] == result["total_applicable_checks"]


def test_evaluation_detects_inconsistent_review_status():
    source = "FR-01 User login."

    analysis = {
        "requirements": {"requirements": [{"id": "FR-01"}]},
        "architecture": {"components": [{"name": "Login"}]},
        "risks": {"risks": [{"description": "Risk"}]},
        "review": {"approved": False, "score": 70},
        "final_status": "approved",
        "revision_count": 1,
    }

    result = evaluate_analysis(analysis, source)

    consistency = next(
        check for check in result["checks"]
        if check["name"] == "review_status_consistency"
    )

    assert consistency["passed"] is False


def test_evaluation_detects_unsupported_requirement_ids():
    source = "FR-01 User login."

    analysis = {
        "requirements": {
            "requirements": [
                {"id": "FR-01"},
                {"id": "FR-99"},
            ]
        },
        "architecture": {"components": [{"name": "Login"}]},
        "risks": {"risks": [{"description": "Risk"}]},
        "review": {"approved": False, "score": 70},
        "final_status": "needs_revision",
        "revision_count": 1,
    }

    result = evaluate_analysis(analysis, source)

    assert result["unsupported_requirement_ids"] == ["FR-99"]

def test_architecture_only_reference_does_not_count_as_requirement_extraction():
    source = "FR-01 The system must support login."

    analysis = {
        "requirements": {"requirements": []},
        "architecture": {"components": [{"name": "FR-01 Authentication"}]},
        "risks": {"risks": [{"description": "Authentication risk"}]},
        "review": {"approved": False, "score": 60},
        "final_status": "needs_revision",
    }

    result = evaluate_analysis(analysis, source)

    traceability = next(
        check for check in result["checks"]
        if check["name"] == "source_requirement_traceability"
    )

    assert traceability["passed"] is False
    assert result["extracted_requirement_ids"] == []
    assert result["grounded_requirement_ids"] == []


def test_evaluation_supports_technical_and_business_requirement_ids():
    source = (
        "TR-01 The service must expose an API. "
        "BR-01 The solution must support business reporting."
    )

    analysis = {
        "requirements": {
            "requirements": [
                {"requirement_id": "TR-01"},
                {"requirement_id": "BR-01"},
            ]
        },
        "architecture": {"components": [{"name": "API and reporting"}]},
        "risks": {"risks": [{"description": "Integration risk"}]},
        "review": {"approved": True, "score": 90},
        "final_status": "approved",
    }

    result = evaluate_analysis(analysis, source)

    assert result["source_requirement_ids"] == ["BR-01", "TR-01"]
    assert result["extracted_requirement_ids"] == ["BR-01", "TR-01"]
    assert result["grounded_requirement_ids"] == ["BR-01", "TR-01"]
    assert result["unsupported_requirement_ids"] == []
    assert result["score_percent"] == 100


def test_phantom_requirement_id_in_architecture_is_detected():
    source = "FR-01 The system must support login."

    analysis = {
        "requirements": {"requirements": [{"requirement_id": "FR-01"}]},
        "architecture": {
            "components": [
                {"name": "Authentication"},
                {"name": "FR-99 Unsupported capability"},
            ]
        },
        "risks": {"risks": [{"description": "Authentication risk"}]},
        "review": {"approved": False, "score": 60},
        "final_status": "needs_revision",
    }

    result = evaluate_analysis(analysis, source)

    assert result["unsupported_requirement_ids"] == ["FR-99"]
