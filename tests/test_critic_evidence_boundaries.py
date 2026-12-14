from src.agents import critic_agent
from src.agents.schemas import ReviewOutput, ReviewScoreBreakdown


def test_review_instructions_define_authoritative_evidence_boundaries(monkeypatch):
    captured = {}

    def fake_run_agent(prompt_filename, schema, instructions):
        captured["prompt_filename"] = prompt_filename
        captured["schema"] = schema
        captured["instructions"] = instructions
        return ReviewOutput(
            approved=False,
            issues=[],
            recommendations=[],
            evidence_coverage="Partial",
            score_breakdown=ReviewScoreBreakdown(
                requirements_coverage=1,
                evidence_traceability=0,
                architecture_quality=0,
                risk_analysis_quality=0,
                internal_consistency=0,
                assumptions_transparency=0,
            ),
        )

    monkeypatch.setattr(critic_agent, "run_agent", fake_run_agent)

    critic_agent.review_solution(
        source_text="Original RFP source",
        requirements={
            "requirements": [
                {"requirement_id": "FR-01", "description": "Bilingual interface"}
            ],
            "assumptions": [],
        },
        architecture={
            "components": [{
                "name": "Chat Service",
                "decision_status": "pending_confirmation",
                "assumptions": [
                    "Client must confirm the identity provider; "
                    "client-owned; validate during discovery."
                ],
            }],
            "implementation_phases": ["Design"],
            "design_tradeoffs": ["Speed versus accuracy"],
        },
        risks={
            "risks": [{
                "risk_id": "RISK-001",
                "description": "Data quality",
                "evidence_or_assumption": (
                    "Professional assessment: source data quality "
                    "must be validated with the client."
                ),
            }]
        },
    )

    instructions = captured["instructions"]

    assert captured["prompt_filename"] == "critic_reviewer.txt"
    assert captured["schema"] is ReviewOutput
    assert "AUTHORITATIVE DATA BOUNDARIES" in instructions
    assert "only client requirements" in instructions
    assert "only implementation components" in instructions
    assert "risk_id such as RISK-001" in instructions
    assert "traceability register" in instructions
    assert "implementation_phases" in instructions
    assert "design_tradeoffs" in instructions
    assert "up to 14 distinct, verified structured findings" in instructions
    assert "exactly two distinct correction_approaches" in instructions
    assert "Do not invent findings to reach 14" in instructions
    assert "Do not create separate issues or recommendations. Use findings only." in instructions
    assert "Python independently determines approval" in instructions
    assert "Do not invent findings, evidence, or positive scores" in instructions

    # Assumptions transparency must be evaluated from all three evidence sources.
    assert "REQUIREMENTS.assumptions" in instructions
    assert "ARCHITECTURE.components[].assumptions" in instructions
    assert "decision_status" in instructions
    assert "RISKS.risks[].evidence_or_assumption" in instructions

    # The actual supplied evidence must reach the reviewer, not just the labels.
    assert '"assumptions":[]' in instructions
    assert '"decision_status":"pending_confirmation"' in instructions
    assert "Client must confirm the identity provider" in instructions
    assert "Professional assessment: source data quality" in instructions

    # The category-specific calibration must be present and evidence-based.
    assert "ASSUMPTIONS TRANSPARENCY — SPECIFIC 0–5 RUBRIC" in instructions
    assert "5 — EXCELLENT" in instructions
    assert "4 — STRONG" in instructions
    assert "3 — MODERATE" in instructions
    assert "2 — LIMITED" in instructions
    assert "1 — VERY LIMITED" in instructions
    assert "0 — NO EVIDENCE" in instructions
    assert "Do not deduct points merely because the RFP itself states no assumptions" in instructions
    assert "Do not award 5 merely because assumptions lists exist or are non-empty" in instructions


def test_all_six_categories_have_independent_evidence_calibration(monkeypatch):
    captured = {}

    def fake_run_agent(prompt_filename, schema, instructions):
        captured["instructions"] = instructions
        return ReviewOutput(
            approved=False,
            issues=[],
            recommendations=[],
            evidence_coverage="Partial",
            score_breakdown=ReviewScoreBreakdown(
                requirements_coverage=18,
                evidence_traceability=17,
                architecture_quality=14,
                risk_analysis_quality=11,
                internal_consistency=7,
                assumptions_transparency=4,
            ),
        )

    monkeypatch.setattr(critic_agent, "run_agent", fake_run_agent)

    critic_agent.review_solution(
        source_text="Original RFP source",
        requirements={
            "requirements": [
                {"requirement_id": "FR-01", "description": "Bilingual interface"}
            ],
            "assumptions": [],
        },
        architecture={
            "components": [{
                "name": "Chat Service",
                "responsibility": "Provides bilingual customer support.",
                "decision_status": "proposed",
                "assumptions": [],
            }],
            "implementation_phases": [],
            "design_tradeoffs": [],
        },
        risks={
            "risks": [{
                "risk_id": "RISK-001",
                "description": "Data quality",
                "mitigation": "Validate source documents.",
                "evidence_or_assumption": "Professional assessment.",
            }]
        },
    )

    instructions = captured["instructions"]

    categories = [
        "CATEGORY 1 — REQUIREMENTS COVERAGE (0–25)",
        "CATEGORY 2 — EVIDENCE TRACEABILITY (0–25)",
        "CATEGORY 3 — ARCHITECTURE QUALITY (0–20)",
        "CATEGORY 4 — RISK ANALYSIS QUALITY (0–15)",
        "CATEGORY 5 — INTERNAL CONSISTENCY (0–10)",
        "CATEGORY 6 — ASSUMPTIONS TRANSPARENCY (0–5)",
    ]

    for category in categories:
        assert category in instructions

    assert "QUALITATIVE CALIBRATION FOR CATEGORIES 1–5" in instructions
    assert "Do not inflate scores to reach a target" in instructions
    assert "Do not treat missing detail as proof of a confirmed defect" in instructions
    assert "ASSUMPTIONS TRANSPARENCY — SPECIFIC 0–5 RUBRIC:" in instructions
    assert "5 — EXCELLENT:" in instructions
    assert "0 — NO EVIDENCE:" in instructions


def test_six_category_calibration_preserves_existing_score_limits():
    from src.agents.critic_agent import calculate_review_score

    scores = {
        "requirements_coverage": 25,
        "evidence_traceability": 25,
        "architecture_quality": 20,
        "risk_analysis_quality": 15,
        "internal_consistency": 10,
        "assumptions_transparency": 5,
    }

    review = ReviewOutput(
        approved=False,
        issues=[],
        recommendations=[],
        evidence_coverage="Complete",
        score_breakdown=ReviewScoreBreakdown(**scores),
    )

    assert calculate_review_score(review) == 100
