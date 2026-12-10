import pytest

from src.workflows.rfp_workflow import (
    classify_rfp_document,
    requirements_node,
    risk_node,
    run_rfp_workflow,
)


def test_rfp_document_is_accepted():
    source = """
    Request for Proposal
    Scope of Work
    Evaluation Criteria
    FR-01: The system must support bilingual access.
    """
    assert classify_rfp_document(source) == "accepted"


def test_unrelated_collision_form_is_rejected():
    source = """
    Collision Report Supplementary Statement Form
    Driver details and incident information.
    """
    assert classify_rfp_document(source) == "reject"


def test_ambiguous_document_requires_review():
    assert classify_rfp_document(
        "A general document with no procurement requirements."
    ) == "review"


def test_unrelated_document_cannot_enter_full_workflow():
    with pytest.raises(ValueError, match="Unsupported document type"):
        run_rfp_workflow(
            "Collision Report Supplementary Statement Form"
        )


def test_requirements_node_does_not_pass_reviewer_feedback(monkeypatch):
    import src.workflows.rfp_workflow as wf

    captured = {}
    class FakeResult:
        def model_dump(self):
            return {
                "project_name": "Test",
                "objective": "Test",
                "requirements": [],
                "assumptions": [],
            }

    monkeypatch.setattr(
        wf, "analyze_requirements",
        lambda source, feedback: (
            captured.update(source=source, feedback=feedback) or FakeResult()
        )
    )
    monkeypatch.setattr(
        wf, "validate_requirements_against_source",
        lambda source, result: result
    )

    wf.requirements_node({
        "source_text": "Original RFP",
        "review": {
            "issues": ["Reviewer issue: add FR-99"],
            "recommendations": ["Add FR-99"],
        },
    })
    assert captured["source"] == "Original RFP"
    assert captured["feedback"] == ""


def test_risk_node_does_not_pass_reviewer_feedback(monkeypatch):
    import src.workflows.rfp_workflow as wf

    captured = {}
    class FakeResult:
        def model_dump(self):
            return {"risks": []}

    monkeypatch.setattr(
        wf, "analyze_risks",
        lambda source, requirements, architecture, feedback: (
            captured.update(feedback=feedback) or FakeResult()
        )
    )
    monkeypatch.setattr(
        wf, "validate_risk_evidence",
        lambda source, result: result
    )

    wf.risk_node({
        "source_text": "Original RFP",
        "requirements": {},
        "architecture": {},
        "review": {
            "issues": ["Reviewer issue: add FR-99"],
            "recommendations": ["Add FR-99"],
        },
    })
    assert "Reviewer issue: add FR-99" in captured["feedback"]
    assert "Add FR-99" in captured["feedback"]
