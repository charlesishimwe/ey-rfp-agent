from copy import deepcopy
from types import SimpleNamespace

import pytest

import src.workflows.rfp_workflow as workflow


SOURCE = """Request for Proposal
Scope of Work
Evaluation Criteria
FR-01: The system must support the stated requirements.
"""


def model_result(data):
    return SimpleNamespace(model_dump=lambda: deepcopy(data))


def requirements_result():
    return model_result({
        "project_name": "Orchestration Test",
        "objective": "Verify reliable agent execution",
        "requirements": [],
        "assumptions": [],
    })


def architecture_result():
    return model_result({
        "solution_overview": "Test architecture",
        "components": [],
        "implementation_phases": [],
        "design_tradeoffs": [],
    })


def risks_result():
    return model_result({"risks": []})


def review_result(approved):
    return model_result({
        "approved": approved,
        "score": 90 if approved else 60,
        "issues": [] if approved else ["Missing evidence"],
        "recommendations": [] if approved else ["Improve traceability"],
        "evidence_coverage": "Complete" if approved else "Partial",
    })


def patch_validation(monkeypatch):
    monkeypatch.setattr(
        workflow,
        "validate_requirements_against_source",
        lambda source, data: data,
    )
    monkeypatch.setattr(
        workflow,
        "ensure_architecture_traceability",
        lambda data, requirements: data,
    )
    monkeypatch.setattr(
        workflow,
        "validate_risk_evidence",
        lambda source, data: data,
    )
    monkeypatch.setattr(
        workflow,
        "reconcile_verified_review_findings",
        lambda review, source, architecture, risks, requirements=None: review,
    )


def test_compiled_graph_contains_all_required_nodes_and_edges():
    graph = workflow.build_rfp_graph()
    view = graph.get_graph()

    assert {
        "__start__",
        "__end__",
        "requirements",
        "architecture",
        "risk",
        "critic",
    }.issubset(set(view.nodes))

    edges = {(edge.source, edge.target) for edge in view.edges}

    assert ("__start__", "requirements") in edges
    assert ("requirements", "architecture") in edges
    assert ("architecture", "risk") in edges
    assert ("risk", "critic") in edges
    assert ("critic", "__end__") in edges
    assert ("critic", "architecture") in edges


def test_rejected_review_repeats_agents_in_order_and_then_approves(
    monkeypatch,
):
    patch_validation(monkeypatch)

    calls = []
    reviews = iter([False, True])

    def requirements_agent(source, feedback=""):
        calls.append(("requirements", feedback))
        return requirements_result()

    def architecture_agent(requirements, feedback=""):
        calls.append(("architecture", feedback))
        return architecture_result()

    def risk_agent(source, requirements, architecture, feedback=""):
        calls.append(("risk", feedback))
        return risks_result()

    def critic_agent(source, requirements, architecture, risks):
        calls.append(("critic", None))
        return review_result(next(reviews))

    monkeypatch.setattr(workflow, "analyze_requirements", requirements_agent)
    monkeypatch.setattr(workflow, "design_solution", architecture_agent)
    monkeypatch.setattr(workflow, "analyze_risks", risk_agent)
    monkeypatch.setattr(workflow, "review_solution", critic_agent)

    result = workflow.run_rfp_workflow(SOURCE)

    assert [name for name, _ in calls] == [
        "requirements", "architecture", "risk", "critic",
        "architecture", "risk", "critic",
    ]
    assert calls[0][1] == ""
    assert calls[1][1] == ""
    assert "Structured reviewer findings and linked correction approaches:" in calls[4][1]
    assert "legacy_issues" in calls[4][1]
    assert "Missing evidence" in calls[4][1]
    assert "legacy_recommendations" in calls[4][1]
    assert "Improve traceability" in calls[4][1]
    assert "Missing evidence" in calls[5][1]
    assert calls[2][1] == ""
    assert calls[6][1] is None

    assert result["final_status"] == "approved"
    assert result["review"]["approved"] is True
    assert result["revision_count"] == 1


def test_requirements_node_does_not_mutate_input_state(monkeypatch):
    monkeypatch.setattr(
        workflow,
        "analyze_requirements",
        lambda source, feedback="": requirements_result(),
    )
    monkeypatch.setattr(
        workflow,
        "validate_requirements_against_source",
        lambda source, data: data,
    )

    state = {
        "source_text": SOURCE,
        "requirements": {"existing": "value"},
        "architecture": {},
        "risks": {},
        "review": {},
        "revision_count": 0,
        "final_status": "processing",
    }
    original = deepcopy(state)

    update = workflow.requirements_node(state)

    assert state == original
    assert "requirements" in update
    assert update["requirements"]["project_name"] == "Orchestration Test"


def test_agent_exception_propagates_without_being_swallowed(monkeypatch):
    def failing_agent(*args, **kwargs):
        raise RuntimeError("controlled-agent-failure")

    monkeypatch.setattr(workflow, "analyze_requirements", failing_agent)

    with pytest.raises(RuntimeError, match="controlled-agent-failure"):
        workflow.run_rfp_workflow(SOURCE)
