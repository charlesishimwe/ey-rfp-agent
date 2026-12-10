from src.workflows.rfp_workflow import (
    ensure_architecture_traceability,
    validate_risk_evidence,
    reconcile_verified_review_findings,
)



def test_architecture_does_not_invent_rag_and_is_idempotent():
    requirements = {
        "requirements": [
            {"requirement_id": f"FR-{i:02d}"} for i in range(1, 6)
        ]
    }

    first = ensure_architecture_traceability(
        {"components": []}, requirements
    )
    second = ensure_architecture_traceability(first, requirements)

    assert first["components"] == second["components"]
    assert not any(
        "retrieval-augmented generation" in c.get("name", "").lower()
        for c in second["components"]
    )
    assert all(
        c.get("name") == "RFP Requirement Traceability Register"
        for c in second["components"]
    )


def test_risk_normalization_preserves_model_text_without_hardcoded_causes():
    source = (
        "Potential concerns include inaccurate AI responses "
        "and integration complexity."
    )
    risks = {
        "risks": [
            {
                "risk_id": "RISK-001",
                "category": "ai_quality",
                "description": "Inaccurate AI responses.",
                "likelihood": "medium",
                "impact": "high",
                "mitigation": "Evaluate response quality.",
                "evidence_or_assumption": "Source mentions inaccurate AI responses.",
            },
            {
                "risk_id": "RISK-002",
                "category": "integration",
                "description": "Integration complexity.",
                "likelihood": "medium",
                "impact": "medium",
                "mitigation": "Validate integration requirements.",
                "evidence_or_assumption": "Source mentions integration complexity.",
            },
        ]
    }

    result = validate_risk_evidence(source, risks)

    assert result["risks"][0]["description"] == "Inaccurate AI responses."
    assert result["risks"][1]["description"] == "Integration complexity."

def test_reviewer_findings_and_decision_are_not_overridden():
    review = {
        "approved": False,
        "score": 80,
        "issues": ["RAG is not explicitly named."],
        "recommendations": ["Name the RAG architecture explicitly."],
        "evidence_coverage": "Partial",
    }

    result = reconcile_verified_review_findings(
        review,
        "RFP source text",
        {"components": []},
        {"risks": []},
    )

    assert result["approved"] is False
    assert result["score"] == 80
    assert result["issues"] == review["issues"]
    assert result["recommendations"] == review["recommendations"]
    assert result["evidence_coverage"] == "Partial"



def test_architecture_does_not_invent_requirement_mappings_and_keeps_schema():
    requirement_ids = [
        "FR-01", "FR-02", "FR-03", "FR-04", "FR-05",
        "NFR-01", "NFR-02", "NFR-03", "NFR-04", "NFR-05",
    ]
    requirements = {
        "requirements": [
            {
                "requirement_id": rid,
                "description": f"Original RFP statement for {rid}.",
                "evidence": f"Source evidence for {rid}.",
            }
            for rid in requirement_ids
        ]
    }

    architecture = {
        "components": [
            {
                "name": "Reporting",
                "responsibility": "Provides reporting capabilities.",
                "technology": "Proposed reporting service.",
                "rationale": "Supports the proposed reporting capability.",
                "requirement_ids": ["FR-99"],
            }
        ]
    }

    first = ensure_architecture_traceability(architecture, requirements)
    second = ensure_architecture_traceability(first, requirements)

    required_fields = {
        "name", "responsibility", "technology", "rationale",
        "requirement_ids", "decision_status",
        "implementation_evidence", "assumptions",
    }

    implementation_components = [
        c for c in second["components"]
        if c.get("name") != "RFP Requirement Traceability Register"
    ]
    registers = [
        c for c in second["components"]
        if c.get("name") == "RFP Requirement Traceability Register"
    ]

    assert len(implementation_components) == 1
    assert len(registers) == 1

    component = implementation_components[0]
    assert required_fields.issubset(component)
    assert component["requirement_ids"] == []
    assert component["implementation_evidence"] == ""
    assert second["components"] == first["components"]


# SLOT5_EVIDENCE_RECONCILIATION_REGRESSION_TESTS

def test_reconciliation_preserves_source_grounded_requirement_findings():
    review = {
        "approved": False,
        "issues": [
            "FR-01 lacks a sufficiently detailed implementation explanation.",
            "NFR-01 has no explicit security-control description.",
        ],
        "recommendations": [
            "Clarify the implementation for FR-01.",
        ],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: The system shall provide a customer assistant. "
        "NFR-01: The system shall protect customer information.",
        {},
        {},
    )

    assert len(result["issues"]) == 2
    assert "FR-01" in result["issues"][0]
    assert "NFR-01" in result["issues"][1]
    assert result["recommendations"] == review["recommendations"]


def test_reconciliation_removes_findings_with_invented_requirement_ids():
    review = {
        "approved": False,
        "issues": [
            "FR-99 is missing from the proposed architecture.",
            "The architecture needs a clearer explanation of data flow.",
        ],
        "recommendations": [
            "Add a component for FR-99.",
            "Clarify the actual data-flow design.",
        ],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: The system shall provide a customer assistant.",
        {},
        {},
    )

    assert result["issues"] == [
        "The architecture needs a clearer explanation of data flow."
    ]
    assert result["recommendations"] == [
        "Clarify the actual data-flow design."
    ]


def test_reconciliation_preserves_findings_without_requirement_ids():
    review = {
        "approved": False,
        "issues": [
            "The proposed architecture does not explain service recovery behavior."
        ],
        "recommendations": [
            "Document the recovery and restoration behavior."
        ],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: The system shall provide a customer assistant.",
        {},
        {},
    )

    assert result["issues"] == review["issues"]
    assert result["recommendations"] == review["recommendations"]


def test_reconciliation_checks_requirement_ids_inside_structured_findings():
    review = {
        "approved": False,
        "issues": [
            {
                "requirement": "FR-01",
                "finding": "The supplied design needs more implementation detail.",
            },
            {
                "requirement": "FR-77",
                "finding": "This requirement is not present in the RFP.",
            },
        ],
        "recommendations": [],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: The system shall provide a customer assistant.",
        {},
        {},
    )

    assert len(result["issues"]) == 1
    assert result["issues"][0]["requirement"] == "FR-01"
