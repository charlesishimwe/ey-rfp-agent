import json
import pytest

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
                "responsibility": "Retrieves approved business documents from the approved document collection.",
                "technology": "Hybrid keyword and vector retrieval service",
                "rationale": "Retrieval supplies relevant approved source passages for grounded responses."
            },
            {
                "name": "Web Interface",
                "responsibility": "Accepts customer questions and displays assistant responses.",
                "technology": "Responsive bilingual web application",
                "rationale": "A browser-based interface provides the requested web question-submission channel."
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
    assert result.components[1].technology == "Hybrid keyword and vector retrieval service"
    assert result.components[2].name == "Web Interface"
    assert result.components[2].technology == "Responsive bilingual web application"
    assert all(component.responsibility for component in result.components)
    assert all(component.rationale for component in result.components)
    assert len(result.implementation_phases) == 3
    assert result.design_tradeoffs


def test_architecture_component_string_is_rejected_as_incomplete():
    model_response = {
        "solution_overview": "A modular solution.",
        "components": ["API Gateway"],
        "implementation_phases": [],
        "design_tradeoffs": []
    }

    with pytest.raises(ValueError, match="responsibility"):
        parse_json_response(
            json.dumps(model_response),
            ArchitectureOutput
        )


def test_architecture_missing_required_component_fields_are_rejected():
    model_response = {
        "solution_overview": "A modular solution.",
        "components": [{
            "name": "Knowledge Retrieval",
            "responsibility": "Retrieves approved business documents."
        }],
        "implementation_phases": [],
        "design_tradeoffs": []
    }

    with pytest.raises(ValueError, match="technology"):
        parse_json_response(
            json.dumps(model_response),
            ArchitectureOutput
        )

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
