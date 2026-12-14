from types import SimpleNamespace

import pytest

import src.workflows.rfp_workflow as workflow


def fake_result(data):
    return SimpleNamespace(model_dump=lambda: data)


def fake_requirements():
    return fake_result({
        "project_name": "Test Project",
        "objective": "Test objective",
        "requirements": [],
        "assumptions": [],
    })


def fake_architecture():
    return fake_result({
        "solution_overview": "Test architecture",
        "components": [],
        "implementation_phases": [],
        "design_tradeoffs": [],
    })


def fake_risks():
    return fake_result({"risks": []})


def fake_review(approved):
    return fake_result({
        "approved": approved,
        "score": 90 if approved else 60,
        "issues": [] if approved else ["Missing evidence"],
        "recommendations": [] if approved else ["Improve traceability"],
        "evidence_coverage": "Complete" if approved else "Partial",
    })


def install_fake_agents(monkeypatch, review_results):
    calls = {"requirements": 0, "architecture": 0, "risks": 0, "reviews": 0}

    def requirements_agent(source_text, feedback=""):
        calls["requirements"] += 1
        return fake_requirements()

    def architecture_agent(requirements, feedback=""):
        calls["architecture"] += 1
        return fake_architecture()

    def risk_agent(source_text, requirements, architecture, feedback=""):
        calls["risks"] += 1
        return fake_risks()

    def critic_agent(source_text, requirements, architecture, risks):
        calls["reviews"] += 1
        index = min(calls["reviews"] - 1, len(review_results) - 1)
        return fake_review(review_results[index])

    monkeypatch.setattr(workflow, "analyze_requirements", requirements_agent)
    monkeypatch.setattr(workflow, "design_solution", architecture_agent)
    monkeypatch.setattr(workflow, "analyze_risks", risk_agent)
    monkeypatch.setattr(workflow, "review_solution", critic_agent)

    return calls


def test_empty_source_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        workflow.run_rfp_workflow("   ")


def test_approved_review_finishes_without_revision(monkeypatch):
    calls = install_fake_agents(monkeypatch, [True])

    result = workflow.run_rfp_workflow("""Request for Proposal
Scope of Work
Evaluation Criteria
FR-01: The solution must meet the stated project requirements.""")

    assert result["final_status"] == "approved"
    assert result["revision_count"] == 0
    assert result["review"]["approved"] is True
    assert calls == {
        "requirements": 1,
        "architecture": 1,
        "risks": 1,
        "reviews": 1,
    }


def test_score_of_80_is_approved_without_revision_despite_findings(monkeypatch):
    install_fake_agents(monkeypatch, [True])

    def score_80_review(source_text, requirements, architecture, risks):
        return fake_result({
            "approved": False,
            "score": 80,
            "issues": ["A verified architecture gap remains."],
            "findings": [],
            "rejected_findings_count": 0,
            "recommendations": ["Retain the documented gap."],
            "evidence_coverage": "Complete",
        })

    monkeypatch.setattr(workflow, "review_solution", score_80_review)
    result = workflow.run_rfp_workflow("""Request for Proposal
Scope of Work
Evaluation Criteria
FR-01: The solution must meet the stated project requirements.""")

    assert result["review"]["score"] == 80
    assert result["review"]["approved"] is True
    assert result["review"]["issues"] == ["A verified architecture gap remains."]
    assert result["final_status"] == "approved"
    assert result["revision_count"] == 0


def test_rejected_review_triggers_one_revision(monkeypatch):
    calls = install_fake_agents(monkeypatch, [False, True])

    result = workflow.run_rfp_workflow("""Request for Proposal
Scope of Work
Evaluation Criteria
FR-01: The solution must meet the stated project requirements.""")

    assert result["final_status"] == "approved"
    assert result["revision_count"] == 1
    assert len(result["review_history"]) == 2
    assert result["review_history"][0]["approved"] is False
    assert result["review_history"][1]["approved"] is True
    assert result["review_history"][1]["revision_count"] == 1
    assert calls == {
        "requirements": 1,
        "architecture": 2,
        "risks": 2,
        "reviews": 2,
    }


def test_workflow_stops_after_two_actual_revision_cycles(monkeypatch):
    calls = install_fake_agents(monkeypatch, [False, False, False])

    result = workflow.run_rfp_workflow("""Request for Proposal
Scope of Work
Evaluation Criteria
FR-01: The solution must meet the stated project requirements.""")

    assert result["final_status"] == "needs_revision"
    assert result["revision_count"] == 2
    assert result["review"]["approved"] is False
    assert calls == {
        "requirements": 1,
        "architecture": 3,
        "risks": 3,
        "reviews": 3,
    }
    assert len(result["review_history"]) == 3
    assert [item["review_number"] for item in result["review_history"]] == [1, 2, 3]
    assert [item["revision_count"] for item in result["review_history"]] == [0, 1, 2]
    assert all(item["approved"] is False for item in result["review_history"])


def test_critic_feedback_is_formatted():
    state = {
        "review": {
            "issues": ["Missing evidence"],
            "recommendations": ["Add source citations"],
        }
    }

    feedback = workflow.get_review_feedback(state)

    assert "Missing evidence" in feedback
    assert "Add source citations" in feedback


def test_no_feedback_when_no_previous_review():
    assert workflow.get_review_feedback({"review": {}}) == ""


# SLOT5_FEEDBACK_ROUTING_REGRESSION_TESTS

def test_structured_reviewer_feedback_preserves_finding_details():
    from src.workflows.rfp_workflow import get_review_feedback

    state = {
        "review": {
            "issues": [
                {
                    "requirement": "FR-01",
                    "finding": "Implementation detail is incomplete.",
                    "consequence": "The behavior cannot be verified.",
                }
            ],
            "recommendations": [
                {
                    "action": "Document the implementation behavior.",
                    "requirement": "FR-01",
                }
            ],
        }
    }

    feedback = get_review_feedback(state)

    assert "FR-01" in feedback
    assert "Implementation detail is incomplete." in feedback
    assert "The behavior cannot be verified." in feedback
    assert "Document the implementation behavior." in feedback


def test_feedback_handles_empty_review():
    from src.workflows.rfp_workflow import get_review_feedback

    assert get_review_feedback({"review": {}}) == ""
    assert get_review_feedback({}) == ""


def test_feedback_handles_non_list_findings_without_crashing():
    from src.workflows.rfp_workflow import get_review_feedback

    feedback = get_review_feedback({
        "review": {
            "issues": "A specific architecture gap.",
            "recommendations": "Document the missing behavior.",
        }
    })

    assert "A specific architecture gap." in feedback
    assert "Document the missing behavior." in feedback


def test_approved_review_routes_directly_to_finish():
    from src.workflows.rfp_workflow import route_after_critic

    assert route_after_critic({
        "review": {"approved": True},
        "revision_count": 0,
    }) == "finish"


def test_unapproved_review_routes_to_revision_before_limit():
    from src.workflows.rfp_workflow import route_after_critic

    assert route_after_critic({
        "review": {"approved": False},
        "revision_count": 0,
    }) == "revise"

    assert route_after_critic({
        "review": {"approved": False},
        "revision_count": 1,
    }) == "revise"


def test_unapproved_review_finishes_at_revision_limit():
    from src.workflows.rfp_workflow import route_after_critic

    assert route_after_critic({
        "review": {"approved": False},
        "revision_count": 2,
    }) == "finish"
