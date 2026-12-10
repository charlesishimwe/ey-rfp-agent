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
            ]
        },
        architecture={
            "components": [{"name": "Chat Service"}],
            "implementation_phases": ["Design"],
            "design_tradeoffs": ["Speed versus accuracy"],
        },
        risks={
            "risks": [{"risk_id": "RISK-001", "description": "Data quality"}]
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
    assert "prioritize the 8 most material" in instructions
    assert "no more than 8 distinct issues" in instructions
    assert "Python independently determines approval" in instructions
    assert "Do not invent findings, evidence, or positive scores" in instructions
