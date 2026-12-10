from src.workflows.rfp_workflow import validate_requirements_against_source


def test_only_requirement_ids_present_in_source_are_returned():
    source = """[SOURCE PAGE 1]
FR-01: The system must support English and French.

FR-02: The system must provide a web interface.
"""

    generated = {
        "project_name": "Test",
        "objective": "Test objective",
        "requirements": [
            {
                "requirement_id": "FR-01",
                "category": "functional",
                "description": "Incorrect",
                "priority": "medium",
                "evidence": "Incorrect",
                "source_page": 9,
            },
            {
                "requirement_id": "FR-06",
                "category": "functional",
                "description": "Invented requirement",
                "priority": "high",
                "evidence": "Invented evidence",
                "source_page": 1,
            },
        ],
        "assumptions": ["FR-06 is unclear."],
    }

    result = validate_requirements_against_source(source, generated)

    assert [r["requirement_id"] for r in result["requirements"]] == [
        "FR-01",
        "FR-02",
    ]
    assert result["requirements"][0]["evidence"] == (
        "The system must support English and French."
    )
    assert result["requirements"][0]["source_page"] == 1
    assert result["assumptions"] == []


def test_multiline_requirement_and_page_number_are_preserved():
    source = """[SOURCE PAGE 1]
FR-01: The system must provide a service that supports
English and French.

[SOURCE PAGE 2]
NFR-01: Customer information must be protected.
"""

    result = validate_requirements_against_source(
        source,
        {
            "project_name": "Test",
            "objective": "Test",
            "requirements": [],
            "assumptions": [],
        },
    )

    requirements = {
        item["requirement_id"]: item
        for item in result["requirements"]
    }

    assert len(requirements) == 2
    assert requirements["FR-01"]["source_page"] == 1
    assert requirements["NFR-01"]["source_page"] == 2
    assert requirements["FR-01"]["evidence"] == (
        "The system must provide a service that supports English and French."
    )


def test_documents_without_numbered_requirements_are_not_modified():
    generated = {
        "project_name": "Test",
        "objective": "Test",
        "requirements": [],
        "assumptions": ["A genuine assumption."],
    }

    result = validate_requirements_against_source(
        "This document contains no numbered requirements.",
        generated,
    )

    assert result == generated


def test_tabular_pdf_requirement_rows_are_authoritative():
    source = """[SOURCE PAGE 3]
FR-01 Must The platform must support English and French.
FR-02 Should The platform should support mobile browsers.

[SOURCE PAGE 9]
FR-01 To be completed
FR-02 To be completed
"""
    generated = {
        "requirements": [
            {
                "requirement_id": "FR-01",
                "description": "Incorrect generated description",
                "evidence": "Incorrect generated evidence",
                "priority": "high",
            },
            {
                "requirement_id": "FR-99",
                "description": "Invented requirement",
                "evidence": "Invented evidence",
            },
        ],
        "assumptions": ["A genuine implementation assumption."],
    }

    result = validate_requirements_against_source(source, generated)
    requirements = result["requirements"]

    assert [r["requirement_id"] for r in requirements] == ["FR-01", "FR-02"]
    assert requirements[0]["description"] == (
        "The platform must support English and French."
    )
    assert requirements[0]["evidence"] == requirements[0]["description"]
    assert requirements[0]["source_page"] == 3
    assert requirements[1]["source_page"] == 3
    assert result["assumptions"] == ["A genuine implementation assumption."]


def test_tabular_wrapped_requirement_is_joined_and_appendix_is_ignored():
    source = """[SOURCE PAGE 3]
FR-03 Must Authorized administrators must upload and manage PDF and Word
documents.

[SOURCE PAGE 9]
FR-03 To be completed
"""
    result = validate_requirements_against_source(
        source, {"requirements": [], "assumptions": []}
    )

    assert len(result["requirements"]) == 1
    item = result["requirements"][0]
    assert item["requirement_id"] == "FR-03"
    assert item["description"] == (
        "Authorized administrators must upload and manage PDF and Word documents."
    )
    assert item["source_page"] == 3
