import pytest
from src.workflows.rfp_workflow import ensure_architecture_traceability


def test_custom_requirement_preserves_matching_model_component():
    requirements = {
        "requirements": [
            {
                "requirement_id": "CUSTOM-01",
                "description": "The solution must export monthly reports.",
                "evidence": "The solution must export monthly reports.",
                "source_page": 3,
            }
        ]
    }

    architecture = {
        "components": [
            {
                "name": "Reporting",
                "responsibility": "Export monthly reports.",
                "technology": "Proposed reporting service.",
                "rationale": "Supports reporting.",
                "requirements_addressed": ["CUSTOM-01", "FR-99"],
            }
        ]
    }

    result = ensure_architecture_traceability(architecture, requirements)
    components = result["components"]

    reporting = [
        item for item in components
        if item.get("name") == "Reporting"
    ]

    assert len(reporting) == 1
    assert reporting[0]["requirement_ids"] == ["CUSTOM-01"]
    assert reporting[0]["implementation_evidence"] == ""
    assert reporting[0].get("source_requirement_evidence")
    assert any(
        "monthly reports" in str(item).lower()
        for item in reporting[0]["source_requirement_evidence"]
    )
    assert "FR-99" not in str(reporting[0])



def test_custom_requirement_without_model_component_does_not_get_placeholder():
    requirements = {
        "requirements": [{
            "requirement_id": "CUSTOM-02",
            "description": "The platform must support scheduled exports.",
            "evidence": "The platform must support scheduled exports.",
            "source_page": 4,
        }]
    }

    result = ensure_architecture_traceability(
        {"components": []},
        requirements,
    )

    assert all(
        component.get("name") != "Implementation mapping for CUSTOM-02"
        for component in result["components"]
    )
    assert result["components"] == []
    assert not any(
        component.get("name") == "RFP Requirement Traceability Register"
        for component in result["components"]
    )

def test_multiple_custom_requirements_preserve_one_component_mapping():
    requirements = {
        "requirements": [
            {
                "requirement_id": "CUSTOM-10",
                "description": "The system must export reports.",
                "evidence": "The system must export reports.",
                "source_page": 2,
            },
            {
                "requirement_id": "CUSTOM-11",
                "description": "The system must schedule reports.",
                "evidence": "The system must schedule reports.",
                "source_page": 2,
            },
        ]
    }

    architecture = {
        "components": [
            {
                "name": "Reporting Service",
                "responsibility": "Generates and schedules reports.",
                "technology": "Proposed reporting service.",
                "rationale": "Supports reporting requirements.",
                "requirements_addressed": ["CUSTOM-10", "CUSTOM-11", "FR-99"],
            }
        ]
    }

    result = ensure_architecture_traceability(architecture, requirements)

    reporting = [
        item for item in result["components"]
        if item.get("name") == "Reporting Service"
    ]

    assert len(reporting) == 1
    assert reporting[0]["requirement_ids"] == ["CUSTOM-10", "CUSTOM-11"]
    assert "FR-99" not in str(reporting[0])

def test_duplicate_source_requirement_ids_are_rejected():
    requirements = {
        "requirements": [
            {"requirement_id": "CUSTOM-01", "description": "First."},
            {"requirement_id": "CUSTOM-01", "description": "Duplicate."},
        ]
    }

    with pytest.raises(ValueError, match="Duplicate source requirement ID"):
        ensure_architecture_traceability({"components": []}, requirements)


def test_case_variant_duplicate_source_requirement_ids_are_rejected():
    requirements = {
        "requirements": [
            {"requirement_id": "custom-01", "description": "First."},
            {"requirement_id": "CUSTOM-01", "description": "Duplicate."},
        ]
    }

    with pytest.raises(ValueError, match="CUSTOM-01"):
        ensure_architecture_traceability({"components": []}, requirements)


@pytest.mark.parametrize(
    "requirements, message",
    [
        (None, "must be an object"),
        ({}, "must contain a list"),
        ({"requirements": "CUSTOM-01"}, "must contain a list"),
        ({"requirements": [None]}, "must be an object"),
        ({"requirements": [{}]}, "no valid ID"),
        ({"requirements": [{"requirement_id": "   "}]}, "no valid ID"),
    ],
)
def test_malformed_source_requirement_collections_are_rejected(
    requirements, message
):
    with pytest.raises(ValueError, match=message):
        ensure_architecture_traceability({"components": []}, requirements)
