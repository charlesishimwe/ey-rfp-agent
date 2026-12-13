import pytest
from pydantic import ValidationError

from src.agents.schemas import Requirement, RequirementsOutput


VALID_REQUIREMENT = {
    "requirement_id": "FR-01",
    "category": "functional",
    "description": "The system must support English and French.",
    "priority": "high",
    "evidence": "The system must support English and French.",
    "source_page": 1,
}


@pytest.mark.parametrize(
    "field",
    ["requirement_id", "description", "evidence"],
)
@pytest.mark.parametrize("value", ["", "   ", "\n\t"])
def test_requirement_rejects_blank_text_fields(field, value):
    candidate = dict(VALID_REQUIREMENT)
    candidate[field] = value

    with pytest.raises(ValidationError):
        Requirement.model_validate(candidate)


@pytest.mark.parametrize("page", [0, -1])
def test_requirement_rejects_nonpositive_source_page(page):
    candidate = dict(VALID_REQUIREMENT, source_page=page)

    with pytest.raises(ValidationError):
        Requirement.model_validate(candidate)


@pytest.mark.parametrize("page", [True, 1.5, "1"])
def test_requirement_rejects_non_integer_source_page(page):
    candidate = dict(VALID_REQUIREMENT, source_page=page)

    with pytest.raises(ValidationError):
        Requirement.model_validate(candidate)


def test_requirement_accepts_custom_nonblank_identifier():
    candidate = dict(VALID_REQUIREMENT, requirement_id="CUSTOM-01")

    parsed = Requirement.model_validate(candidate)

    assert parsed.requirement_id == "CUSTOM-01"


def test_requirement_trims_surrounding_text_whitespace():
    candidate = dict(
        VALID_REQUIREMENT,
        requirement_id=" FR-01 ",
        description=" The system must support English and French. ",
        evidence=" The system must support English and French. ",
    )

    parsed = Requirement.model_validate(candidate)

    assert parsed.requirement_id == "FR-01"
    assert parsed.description == "The system must support English and French."
    assert parsed.evidence == "The system must support English and French."


def test_requirements_output_can_represent_no_numbered_requirements():
    parsed = RequirementsOutput.model_validate({
        "project_name": "Unnumbered source document",
        "objective": "Assess the supplied source.",
        "requirements": [],
        "assumptions": [],
    })

    assert parsed.requirements == []
