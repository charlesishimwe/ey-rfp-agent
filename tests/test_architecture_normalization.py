import json

from src.agents.engine import parse_json_response
from src.agents.schemas import ArchitectureComponent, ArchitectureOutput


def test_architecture_aliases_and_missing_fields_are_normalized():
    model_response = {
        "overview": "A modular bilingual AI customer support solution.",
        "components": [
            {
                "component_id": "NLU",
                "description": "Interprets customer requests.",
                "technology": "LLM",
                "reason": "Supports natural language understanding."
            },
            {
                "name": "Knowledge Retrieval",
                "responsibility": "Retrieves approved business documents."
            },
            {
                "technology": "Web Interface",
                "responsibility": "Provides the customer interface."
            }
        ],
        "phases": [
            {"phase": "Discovery"},
            "Implementation",
            "Testing"
        ],
        "tradeoffs": ["Local model privacy versus model capability."]
    }

    result = parse_json_response(
        json.dumps(model_response),
        ArchitectureOutput
    )

    assert result.solution_overview
    assert len(result.components) == 3
    assert result.components[0].name == "NLU"
    assert result.components[0].technology == "LLM"
    assert result.components[1].name == "Knowledge Retrieval"
    assert result.components[1].technology
    assert result.components[2].name == "Web Interface"
    assert all(component.responsibility for component in result.components)
    assert all(component.rationale for component in result.components)
    assert len(result.implementation_phases) == 3
    assert result.design_tradeoffs


def test_architecture_component_string_is_supported():
    model_response = {
        "solution_overview": "A modular solution.",
        "components": ["API Gateway"],
        "implementation_phases": [],
        "design_tradeoffs": []
    }

    result = parse_json_response(
        json.dumps(model_response),
        ArchitectureOutput
    )

    assert result.components[0].name == "API Gateway"
    assert result.components[0].responsibility
    assert result.components[0].technology
    assert result.components[0].rationale

def test_architecture_component_preserves_source_requirement_evidence():
    source_evidence = ["FR-01: The source RFP requires approved document retrieval."]

    component = ArchitectureComponent.model_validate({
        "name": "Knowledge Retrieval",
        "responsibility": "Retrieves approved business documents.",
        "technology": "Proposed retrieval service",
        "rationale": "Supports the stated source requirement.",
        "requirement_ids": ["FR-01"],
        "decision_status": "proposed",
        "implementation_evidence": "",
        "assumptions": [],
        "source_requirement_evidence": source_evidence,
    })

    assert component.model_dump()["source_requirement_evidence"] == source_evidence


def test_nested_architecture_validation_preserves_source_requirement_evidence():
    source_evidence = ["CUSTOM-01: The platform must export monthly reports."]

    architecture = ArchitectureOutput.model_validate({
        "solution_overview": "A modular proposed solution.",
        "components": [{
            "name": "Reporting Service",
            "responsibility": "Exports monthly reports.",
            "technology": "Proposed reporting service",
            "rationale": "Supports the source requirement.",
            "requirement_ids": ["CUSTOM-01"],
            "decision_status": "proposed",
            "implementation_evidence": "",
            "assumptions": [],
            "source_requirement_evidence": source_evidence,
        }],
        "implementation_phases": ["Discovery", "Implementation"],
        "design_tradeoffs": ["Local control versus managed services."],
    })

    dumped = architecture.model_dump()
    assert (
        dumped["components"][0]["source_requirement_evidence"]
        == source_evidence
    )
