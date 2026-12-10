import json

from src.agents.engine import run_agent
from src.agents.schemas import ReviewOutput, ReviewScoreBreakdown


def _compact_json(value) -> str:
    """Serialize evidence consistently without Python dict representations."""
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )


def calculate_review_score(review: ReviewOutput) -> int:
    """Calculate the authoritative weighted reviewer score."""

    breakdown = review.score_breakdown

    if breakdown is None:
        raise ValueError("Reviewer output is missing its score breakdown.")

    limits = {
        "requirements_coverage": 25,
        "evidence_traceability": 25,
        "architecture_quality": 20,
        "risk_analysis_quality": 15,
        "internal_consistency": 10,
        "assumptions_transparency": 5,
    }

    scores = breakdown.model_dump()

    if set(scores) != set(limits):
        raise ValueError(
            "Reviewer score breakdown must contain exactly the six "
            "approved scoring categories."
        )

    for category, maximum in limits.items():
        value = scores[category]

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{category} must be an integer.")

        if not 0 <= value <= maximum:
            raise ValueError(
                f"{category} must be between 0 and {maximum}."
            )

    total = sum(scores.values())

    if not 0 <= total <= 100:
        raise ValueError("Calculated reviewer score must be between 0 and 100.")

    return total


def finalize_review(review: ReviewOutput) -> ReviewOutput:
    """Apply deterministic approval rules independently of the LLM."""

    allowed_coverage = {"Complete", "Partial", "Insufficient"}

    if review.evidence_coverage not in allowed_coverage:
        raise ValueError(
            "Invalid evidence_coverage. Expected Complete, Partial, "
            "or Insufficient."
        )

    if not isinstance(review.issues, list) or len(review.issues) > 8:
        raise ValueError("Reviewer issues must be a list containing at most 8 items.")

    if not isinstance(review.recommendations, list) or len(review.recommendations) > 8:
        raise ValueError(
            "Reviewer recommendations must be a list containing at most 8 items."
        )

    total_score = calculate_review_score(review)

    approved = (
        total_score >= 85
        and not review.issues
        and review.evidence_coverage == "Complete"
    )

    return review.model_copy(
        update={
            "score": total_score,
            "approved": approved,
        }
    )


def review_solution(
    source_text: str,
    requirements: dict,
    architecture: dict,
    risks: dict,
) -> ReviewOutput:
    instructions = f"""
Evaluate this RFP solution using only the evidence below.

ORIGINAL RFP:
{source_text}

REQUIREMENTS:
{_compact_json(requirements)}

ARCHITECTURE:
{_compact_json(architecture)}

RISKS:
{_compact_json(risks)}

AUTHORITATIVE DATA BOUNDARIES — FOLLOW STRICTLY:
1. The only client requirements are the records in REQUIREMENTS.requirements.
   Do not treat assumptions, architecture headings, risks, phases, or trade-offs
   as client requirements.
2. The only implementation components are the records in
   ARCHITECTURE.components. Do not treat the traceability register,
   implementation_phases, design_tradeoffs, assumptions, or other explanatory
   sections as implementation components.
3. The traceability register is a coverage index only. Its mapped/unmapped
   labels may help locate requirements, but it is never implementation evidence.
4. The only risks are the records in RISKS.risks. A risk_id such as RISK-001
   identifies a risk, not a client requirement or architecture component.
5. Do not invent component names, requirement IDs, or requirements from
   section headings. If a section is not an implementation component, do not
   review it as one.
6. Evaluate each actual component against the meaning of its linked source
   requirement. A technology name alone is not proof of complete behavior.
7. Identify unmapped requirements from the actual requirements list and
   traceability evidence. Do not manufacture findings from metadata sections.
8. If evidence is insufficient to assess a requirement, state precisely what
   is absent. Do not claim the requirement itself asks for an unrelated feature.

REVIEW METHOD:
1. Compare each RFP requirement with the actual architecture.
2. Identify the exact component and responsibility that addresses it.
3. Do not call a component missing if it exists in the architecture.
4. Distinguish present-but-incomplete from completely absent.
5. Check whether each listed risk has a specific mitigation.
6. Check technology consistency across components.
7. Identify assumptions that are not confirmed by the RFP.
8. Every issue must identify the actual gap and supporting evidence.
9. Do not create generic issues such as "provide sufficient evidence"
   without explaining precisely what is missing.
10. Do not repeat the same gap under multiple categories.
11. If a category is adequately addressed, award appropriate points.
12. Do not give every category zero unless the entire solution has
    no usable evidence. Do not invent positive scores either.

SCORING LIMITS:
requirements_coverage: 0-25
evidence_traceability: 0-25
architecture_quality: 0-20
risk_analysis_quality: 0-15
internal_consistency: 0-10
assumptions_transparency: 0-5

OUTPUT CONTRACT — FOLLOW ONCE, WITHOUT DUPLICATING FIELDS:
- Return exactly one complete JSON data object matching ReviewOutput.
- Include all six score_breakdown categories as evidence-based integers
  within their defined limits.
- Return no more than 8 distinct issues. If more than 8 possible findings
  exist, prioritize the 8 most material, specific, evidence-supported gaps.
- Return no more than 8 recommendations. Each recommendation must address
  an actual issue or a clearly evidenced improvement opportunity.
- Do not repeat the same finding under different wording or categories.
- Do not invent findings, evidence, or positive scores.
- Do not return a total score; Python calculates it.
- Set approved to false; Python independently determines approval.
- evidence_coverage must be exactly Complete, Partial, or Insufficient.
- Return JSON only, with no Markdown or explanatory text.
"""

    review = run_agent(
        "critic_reviewer.txt",
        ReviewOutput,
        instructions=instructions,
    )
    return finalize_review(review)
