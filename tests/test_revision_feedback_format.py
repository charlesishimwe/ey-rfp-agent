from src.workflows.rfp_workflow import get_review_feedback


def test_review_feedback_preserves_structured_findings_and_two_corrections():
    state = {
        "review": {
            "findings": [{
                "finding_id": "F-005",
                "category": "requirements_coverage",
                "description": "The FR-05 human escalation design is incomplete.",
                "source_evidence": [{
                    "source_type": "requirement",
                    "source_reference": "FR-05",
                    "evidence_excerpt": "identify questions requiring human escalation",
                }],
                "evidence_observed": (
                    "The architecture does not describe the escalation decision "
                    "or handoff behavior."
                ),
                "consequence": (
                    "Questions requiring human assistance may not reach a human."
                ),
                "correction_approaches": [
                    "Define explicit escalation criteria and routing behavior.",
                    "Specify a human handoff interface and its operational workflow.",
                ],
            }],
            "issues": [],
            "recommendations": [],
        }
    }

    feedback = get_review_feedback(state)

    assert "Structured reviewer findings and linked correction approaches:" in feedback
    assert "F-005" in feedback
    assert "FR-05" in feedback
    assert "human escalation design is incomplete" in feedback
    assert "Define explicit escalation criteria and routing behavior" in feedback
    assert "Specify a human handoff interface" in feedback
    assert "source_evidence" in feedback
    assert "evidence_observed" in feedback
    assert "consequence" in feedback


def test_empty_review_returns_empty_feedback():
    assert get_review_feedback({"review": {}}) == ""
