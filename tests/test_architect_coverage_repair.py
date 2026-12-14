import inspect
import pytest
import src.agents.architect_agent as architect_agent
from src.agents.schemas import ArchitectureComponent, ArchitectureOutput


def test_coverage_repair_audits_existing_mappings(monkeypatch):
    component = ArchitectureComponent.model_construct(
        name="Chat Interface",
        responsibility="Provides the customer-facing chat interface.",
        technology="React",
        rationale="Provides the user interaction layer.",
        requirement_ids=["FR-01"],
        decision_status="proposed",
        implementation_evidence="Proposed design; not deployed.",
        assumptions=[],
        source_requirement_evidence=[],
    )
    architecture = ArchitectureOutput.model_construct(
        components=[component]
    )

    captured = []

    def fake_run_agent(*args, **kwargs):
        captured.append(kwargs.get("instructions", ""))
        return architecture

    monkeypatch.setattr(architect_agent, "run_agent", fake_run_agent)

    requirements = {
        "requirements": [
            {
                "requirement_id": "FR-01",
                "description": "The application must provide a bilingual interface.",
            },
            {
                "requirement_id": "FR-02",
                "description": "The application must provide a secure web API.",
            },
        ]
    }

    with pytest.raises(ValueError, match="FR-02") as exc_info:
        architect_agent.design_solution(requirements)

    assert len(captured) == 2

    # Identify the repair prompt by its content, not by call-list position.
    repair_prompt = next(
        prompt for prompt in captured
        if "REVISE THE EXISTING ARCHITECTURE" in prompt
    )

    # Verify the first-pass evidence contract directly in the architect source.
    initial_source = inspect.getsource(architect_agent.design_solution)
    assert "component-specific statement" in initial_source
    assert "not merely a technology name or label" in initial_source
    assert "do not imply that implementation evidence exists" in initial_source
    assert "Never manufacture implementation facts" in initial_source

    # Verify the second-pass evidence contract in the captured repair prompt.
    assert "Make implementation_evidence specific to the component" in repair_prompt
    assert "Distinguish the proposed design from proof of implementation" in repair_prompt

    assert "EXISTING MAPPINGS THAT MUST ALSO BE AUDITED" in repair_prompt
    assert "COMPLETE AUTHORITATIVE SOURCE REQUIREMENTS" in repair_prompt
    assert "The application must provide a bilingual interface." in repair_prompt
    assert "The application must provide a secure web API." in repair_prompt
    assert '"FR-01"' in repair_prompt
    assert "Chat Interface" in repair_prompt
    assert "responsibility" in repair_prompt
    assert "An ID in requirement_ids" in repair_prompt
    assert "remove that mapping" in repair_prompt
    assert "Source descriptions establish what is requested" in repair_prompt

    # The gate reports the uncovered source requirement; it does not
    # silently fabricate a mapping or let an incomplete architecture pass.
    assert "FR-02" in str(exc_info.value)
    assert "secure web API" in str(exc_info.value)
    assert "No mappings were fabricated" in str(exc_info.value)


def test_coverage_audit_runs_when_all_requirements_are_mapped(monkeypatch):
    component = ArchitectureComponent.model_construct(
        name="Generic Application Component",
        responsibility="Provides general application functionality.",
        technology="Python",
        rationale="Supports the application.",
        requirement_ids=["FR-01"],
        decision_status="proposed",
        implementation_evidence="Proposed design; not deployed.",
        assumptions=[],
        source_requirement_evidence=[],
    )
    architecture = ArchitectureOutput.model_construct(
        components=[component]
    )

    captured = []

    def fake_run_agent(*args, **kwargs):
        captured.append(kwargs.get("instructions", ""))
        return architecture

    monkeypatch.setattr(architect_agent, "run_agent", fake_run_agent)

    requirements = {
        "requirements": [
            {
                "requirement_id": "FR-01",
                "description": "The application must provide a bilingual interface.",
            },
        ]
    }

    result = architect_agent.design_solution(requirements)

    # The audit must run even though FR-01 already has a component ID mapping.
    assert len(captured) == 2
    repair_prompt = captured[1]

    assert "EXISTING MAPPINGS THAT MUST ALSO BE AUDITED" in repair_prompt
    assert "COMPLETE AUTHORITATIVE SOURCE REQUIREMENTS" in repair_prompt
    assert "The application must provide a bilingual interface." in repair_prompt
    assert "Generic Application Component" in repair_prompt
    assert '"FR-01"' in repair_prompt
    assert "REQUIREMENT-BY-REQUIREMENT DESIGN AUDIT" in repair_prompt
    assert "this list may be empty" in repair_prompt
    assert "Make implementation_evidence specific to the component" in repair_prompt
    assert "Distinguish the proposed design from proof of implementation" in repair_prompt

    # This test verifies the audit is invoked; it does not claim that
    # the model's semantic judgement is deterministic.
    assert result.components[0].requirement_ids == ["FR-01"]
