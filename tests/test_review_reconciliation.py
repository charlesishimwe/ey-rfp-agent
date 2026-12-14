from src.workflows.rfp_workflow import reconcile_verified_review_findings


def test_reconciliation_removes_traceability_register_as_component():
    review = {
        "approved": False,
        "score": 53,
        "issues": [
            {
                "description": (
                    "The component 'RFP Requirement Traceability Register' "
                    "does not implement FR-01."
                ),
                "gap": "Missing implementation",
            },
            {
                "description": "The Chat Interface does not address FR-02.",
                "gap": "Missing mobile browser behavior",
            },
        ],
        "recommendations": [
            {
                "description": (
                    "Modify the RFP Requirement Traceability Register "
                    "to implement FR-01."
                )
            }
        ],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: Bilingual user experience. FR-02: Responsive web chat.",
        {
            "components": [
                {
                    "name": "Chat Interface",
                    "requirement_ids": ["FR-02"],
                }
            ]
        },
        {"risks": []},
    )

    assert len(result["issues"]) == 1
    assert "FR-02" in result["issues"][0]["description"]
    assert result["recommendations"] == []


def test_reconciliation_removes_explicitly_contradictory_finding():
    review = {
        "approved": False,
        "score": 53,
        "issues": [
            {
                "description": "FR-02 is fully addressed by the Chat Interface.",
                "consequence": "The requirement is fully addressed.",
                "gap": "None",
            }
        ],
        "recommendations": [],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-02: Provide a web-based chat interface.",
        {"components": [{"name": "Chat Interface", "requirement_ids": ["FR-02"]}]},
        {"risks": []},
    )

    assert result["issues"] == []


def test_reconciliation_removes_phantom_requirement_and_unknown_risk_ids():
    review = {
        "issues": [
            {"description": "Requirement FR-99 is missing.", "gap": "Missing"},
            {"description": "Risk RISK-999 has no mitigation.", "gap": "Missing"},
            {"description": "Requirement FR-01 has a specific gap.", "gap": "Missing"},
        ],
        "recommendations": [],
    }

    result = reconcile_verified_review_findings(
        review,
        "FR-01: The platform must support English and French.",
        {"components": []},
        {"risks": [{"risk_id": "RISK-001"}]},
    )

    assert len(result["issues"]) == 1
    assert "FR-01" in result["issues"][0]["description"]


def test_reconciliation_deduplicates_identical_requirement_findings():
    finding = {
        "description": "The Chat Interface does not fully address FR-02.",
        "gap": "Mobile behavior is not specified.",
    }

    result = reconcile_verified_review_findings(
        {"issues": [finding, dict(finding)], "recommendations": []},
        "FR-02: Provide a responsive web chat interface.",
        {"components": [{"name": "Chat Interface", "requirement_ids": ["FR-02"]}]},
        {"risks": []},
    )

    assert result["issues"] == [finding]


def test_reconciliation_preserves_distinct_gaps_and_does_not_change_score():
    first = {
        "description": "The Chat Interface does not address FR-02.",
        "gap": "Mobile behavior is not specified.",
    }
    second = {
        "description": "The Chat Interface does not address FR-02.",
        "gap": "Accessibility behavior is not specified.",
    }

    result = reconcile_verified_review_findings(
        {
            "approved": False,
            "score": 53,
            "issues": [first, second],
            "recommendations": [],
        },
        "FR-02: Provide a responsive and accessible web chat interface.",
        {"components": [{"name": "Chat Interface", "requirement_ids": ["FR-02"]}]},
        {"risks": []},
    )

    assert len(result["issues"]) == 2
    assert result["score"] == 53
    assert result["approved"] is False


def test_structured_finding_requires_real_requirement_reference_and_excerpt():
    finding = {
        "finding_id": "F-001",
        "category": "requirements_coverage",
        "description": "The requirement evidence is not adequately addressed.",
        "source_evidence": [
            {
                "source_type": "requirement",
                "source_reference": "FR-02",
                "evidence_excerpt": "The system must allow users to submit questions through a web-based interface.",
            }
        ],
        "evidence_observed": "The source requirement is identified.",
        "consequence": "Coverage cannot be reliably assessed.",
        "correction_approaches": [
            "Specify the interface behavior in the architecture.",
            "Document the relevant interface contract and verification.",
        ],
    }

    result = reconcile_verified_review_findings(
        {"findings": [finding], "issues": [], "recommendations": [],
         "score": 53, "approved": False},
        "FR-02: The system must allow users to submit questions through a web-based interface.",
        {"components": []},
        {"risks": []},
        requirements={
            "requirements": [{
                "requirement_id": "FR-02",
                "description": "Web question submission.",
                "evidence": "The system must allow users to submit questions through a web-based interface.",
            }]
        },
    )

    assert result["findings"] == [finding]
    assert result["score"] == 53
    assert result["approved"] is False


def test_structured_finding_rejects_unknown_requirement_reference():
    finding = {
        "finding_id": "F-002",
        "category": "requirements_coverage",
        "description": "An unsupported requirement is referenced.",
        "source_evidence": [{
            "source_type": "requirement",
            "source_reference": "FR-99",
            "evidence_excerpt": "A source excerpt that is not validated.",
        }],
        "evidence_observed": "Unverified source.",
        "consequence": "The finding cannot be substantiated.",
        "correction_approaches": [
            "Use an actual source requirement.",
            "Remove the unsupported reference.",
        ],
    }

    result = reconcile_verified_review_findings(
        {"findings": [finding]},
        "FR-02: Web question submission.",
        {"components": []},
        {"risks": []},
        requirements={"requirements": [{
            "requirement_id": "FR-02",
            "description": "Web question submission.",
            "evidence": "FR-02: Web question submission.",
        }]},
    )

    assert result["findings"] == []


def test_structured_finding_rejects_invented_architecture_component():
    finding = {
        "finding_id": "F-003",
        "category": "architecture_quality",
        "description": "An invented component is referenced.",
        "source_evidence": [{
            "source_type": "architecture_component",
            "source_reference": "Imaginary Service",
            "evidence_excerpt": "Imaginary Service handles all requests.",
        }],
        "evidence_observed": "No such component is supplied.",
        "consequence": "The evidence reference is invalid.",
        "correction_approaches": [
            "Reference an actual supplied component.",
            "Describe the architecture gap without inventing a component.",
        ],
    }

    result = reconcile_verified_review_findings(
        {"findings": [finding]},
        "FR-02: Web question submission.",
        {"components": [{
            "name": "Web Interface",
            "responsibility": "Accepts user questions.",
        }]},
        {"risks": []},
        requirements={"requirements": []},
    )

    assert result["findings"] == []


def test_structured_finding_validates_risk_excerpt_against_risk_record():
    finding = {
        "finding_id": "F-004",
        "category": "risk_analysis_quality",
        "description": "Risk evidence needs review.",
        "source_evidence": [{
            "source_type": "risk",
            "source_reference": "RISK-001",
            "evidence_excerpt": "Inaccurate AI responses may affect answer reliability.",
        }],
        "evidence_observed": "The risk is recorded.",
        "consequence": "Mitigation adequacy must be assessed.",
        "correction_approaches": [
            "Specify a validation control for generated answers.",
            "Define a review and escalation process for uncertain answers.",
        ],
    }

    result = reconcile_verified_review_findings(
        {"findings": [finding]},
        "Potential concerns include inaccurate AI responses.",
        {"components": []},
        {"risks": [{
            "risk_id": "RISK-001",
            "description": "Inaccurate AI responses may affect answer reliability.",
        }]},
        requirements={"requirements": []},
    )

    assert result["findings"] == [finding]


def test_reconciliation_records_rejected_structured_findings():
    invalid_finding = {
        "finding_id": "F-INVALID",
        "category": "requirements_coverage",
        "description": "An unsupported requirement is referenced.",
        "source_evidence": [{
            "source_type": "requirement",
            "source_reference": "FR-99",
            "evidence_excerpt": "Unsupported source excerpt.",
        }],
        "evidence_observed": "The source cannot be verified.",
        "consequence": "The finding is not substantiated.",
        "correction_approaches": [
            "Use an actual source requirement.",
            "Remove the unsupported reference.",
        ],
    }

    result = reconcile_verified_review_findings(
        {"findings": [invalid_finding]},
        "FR-01: English and French support.",
        {"components": []},
        {"risks": []},
        requirements={"requirements": [{
            "requirement_id": "FR-01",
            "description": "English and French support.",
        }]},
    )

    assert result["findings"] == []
    assert result["rejected_findings_count"] == 1


def test_critic_node_approves_by_score_while_recording_rejected_finding(monkeypatch):
    from src.workflows import rfp_workflow

    invalid_finding = {
        "finding_id": "F-INVALID",
        "category": "requirements_coverage",
        "description": "An unsupported requirement is referenced.",
        "source_evidence": [{
            "source_type": "requirement",
            "source_reference": "FR-99",
            "evidence_excerpt": "Unsupported source excerpt.",
        }],
        "evidence_observed": "The source cannot be verified.",
        "consequence": "The finding is not substantiated.",
        "correction_approaches": [
            "Use an actual source requirement.",
            "Remove the unsupported reference.",
        ],
    }

    review_data = {
        "approved": False,
        "score": 100,
        "findings": [invalid_finding],
        "issues": [],
        "recommendations": [],
        "evidence_coverage": "Complete",
        "score_breakdown": {
            "requirements_coverage": 25,
            "evidence_traceability": 25,
            "architecture_quality": 20,
            "risk_analysis_quality": 15,
            "internal_consistency": 10,
            "assumptions_transparency": 5,
        },
    }

    class FakeReview:
        def model_dump(self):
            return dict(review_data)

    monkeypatch.setattr(
        rfp_workflow,
        "review_solution",
        lambda *args, **kwargs: FakeReview(),
    )

    state = {
        "source_text": "FR-01: English and French support.",
        "requirements": {"requirements": [{
            "requirement_id": "FR-01",
            "description": "English and French support.",
        }]},
        "architecture": {"components": []},
        "risks": {"risks": []},
        "revision_count": 0,
        "review_history": [],
    }

    result = rfp_workflow.critic_node(state)

    assert result["review"]["findings"] == []
    assert result["review"]["rejected_findings_count"] == 1
    assert result["review"]["approved"] is True
    assert result["review"]["score"] == 100
    assert result["final_status"] == "approved"
    assert result["review_history"][0]["approved"] is True
    assert result["review_history"][0]["rejected_findings_count"] == 1
