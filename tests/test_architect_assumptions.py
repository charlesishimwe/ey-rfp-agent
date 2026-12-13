from pathlib import Path

from src.agents import architect_agent
from src.agents.schemas import ArchitectureComponent


def test_escalation_policy_is_conditional_in_live_architect_instructions(
    monkeypatch,
):
    captured = {}

    def fake_run_agent(prompt_file, schema, **kwargs):
        captured["prompt_file"] = prompt_file
        captured["schema"] = schema
        captured.update(kwargs)
        return architect_agent.ArchitectureOutput(
            solution_overview="Test architecture",
            components=[
                ArchitectureComponent(
                    name="Escalation Service",
                    responsibility=(
                        "Identifies questions requiring human escalation."
                    ),
                    technology="Proposed classification service",
                    rationale="Addresses the supplied escalation requirement.",
                    requirement_ids=["CUSTOM-ESC-01"],
                    decision_status="proposed",
                    implementation_evidence=(
                        "Proposed design; not deployed or tested."
                    ),
                    assumptions=[
                        "Client-owned escalation criteria require confirmation."
                    ],
                    source_requirement_evidence=[],
                )
            ],
            implementation_phases=[],
            design_tradeoffs=[],
        )

    monkeypatch.setattr(architect_agent, "run_agent", fake_run_agent)

    requirements = {
        "requirements": [{
            "requirement_id": "CUSTOM-ESC-01",
            "description": (
                "The system must identify questions that require "
                "human escalation."
            ),
        }]
    }

    architect_agent.design_solution(requirements)

    instructions = captured["instructions"]

    assert captured["prompt_file"] == "solution_architect.txt"
    assert "CUSTOM-ESC-01" in instructions
    assert "If the source does not define escalation criteria" in instructions
    assert "categories" in instructions
    assert "representative examples" in instructions
    assert "client-owned policy decision" in instructions
    assert "classification" in instructions.lower()
    assert "validation" in instructions.lower()
    assert "client-approved" in instructions
    assert 'Keep the component "proposed"' in instructions
    assert "provider" in instructions.lower()


def test_architect_prompt_uses_source_driven_escalation_policy():
    prompt = Path("prompts/solution_architect.txt").read_text()

    assert "CUSTOM-ESC-01" not in prompt
    assert "Requirement IDs are identifiers only" in prompt
    assert "never infer meaning from numbering" in prompt
    assert "client-owned decision" in prompt
    assert "business criteria" in prompt
    assert "representative examples" in prompt
    assert "Do not invent" in prompt
    assert "Do not invent criteria" in prompt
    assert "Do not invent" in prompt
    assert "external support-system integration" in prompt
    assert "is required" not in prompt.split(
        "Do not invent criteria", 1
    )[1].split("\n", 1)[0]
