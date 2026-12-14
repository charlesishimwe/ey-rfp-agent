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

    if not isinstance(review.findings, list) or len(review.findings) > 14:
        raise ValueError(
            "Reviewer findings must be a list containing at most 14 items."
        )

    # Retain validation for legacy records during migration.
    if not isinstance(review.issues, list) or len(review.issues) > 8:
        raise ValueError("Legacy reviewer issues must contain at most 8 items.")

    if (
        not isinstance(review.recommendations, list)
        or len(review.recommendations) > 8
    ):
        raise ValueError(
            "Legacy reviewer recommendations must contain at most 8 items."
        )

    for index, finding in enumerate(review.findings, start=1):
        approaches = finding.correction_approaches
        normalized = {
            " ".join(item.casefold().split())
            for item in approaches
        }
        if len(approaches) != 2 or len(normalized) != 2:
            raise ValueError(
                f"Finding {index} must contain exactly two distinct "
                "correction approaches."
            )

    total_score = calculate_review_score(review)

    # Score-based approval policy: 80/100 or higher is approved.
    # Existing findings remain recorded; approval does not claim remediation.
    approved = total_score >= 80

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
7. Assess assumptions transparency across all supplied sections:
   REQUIREMENTS.assumptions, ARCHITECTURE.components[].assumptions,
   each component's decision_status, and RISKS.risks[].evidence_or_assumption.
8. Distinguish an empty client-assumptions list from an absence of solution
   assumptions. The RFP may state no assumptions while the proposed design
   still contains material unresolved decisions.
9. Check whether material unresolved decisions are explicit, specific,
   and distinguishable from RFP facts and provider proposals. Check for
   rationale, accountable owner, impact if unresolved or false, and a
   validation approach. Do not demand these details for immaterial choices.
10. Check consistency: a material unresolved decision should not be presented
    elsewhere as a confirmed requirement, approved client decision, or
    implemented control. A proposed design choice is not automatically a
    client assumption; assess its unresolved dependencies.
11. Check that risk evidence_or_assumption distinguishes RFP facts from
    professional assessments and proposed-design dependencies.
12. Do not penalize the solution merely because the RFP contains no
    client-stated assumptions. Penalize material uncertainties that are
    hidden, mislabeled, unsupported, contradictory, or lack meaningful
    validation.
13. Every issue must identify the actual gap and supporting evidence.
14. Do not create generic issues such as "provide sufficient evidence"
    without explaining precisely what is missing.
15. Do not repeat the same gap under multiple categories.
16. If a category is adequately addressed, award appropriate points.
17. Do not give every category zero unless the entire solution has
    no usable evidence. Do not invent positive scores either.

SIX-CATEGORY EVIDENCE CALIBRATION — APPLY INDEPENDENTLY:

Before assigning each score, identify the actual supplied evidence relevant
to that category. Assess the evidence quality, not merely the presence of
section headings, IDs, component names, or lists.

CATEGORY 1 — REQUIREMENTS COVERAGE (0–25):
Assess whether each actual client requirement in REQUIREMENTS.requirements
is addressed by the behavior and responsibility of an actual architecture
component. Consider complete, partial, absent, and insufficiently evidenced
coverage separately. Reward technically meaningful proposed behavior.
Do not award full coverage for an ID mapping or technology name alone.
Do not penalize the design for capabilities the RFP does not request.

CATEGORY 2 — EVIDENCE TRACEABILITY (0–25):
Assess whether requirement-to-design relationships can be verified from
specific source requirements and actual component responsibilities.
Distinguish a correct coverage index from implementation evidence.
Assess whether claims can be traced to supplied source records.
Do not confuse a traceability register with an implementation component.
Do not demand deployment evidence when evaluating a proposed design.
Do not award points merely for the number of IDs or references.

CATEGORY 3 — ARCHITECTURE QUALITY (0–20):
Assess the technical substance of the proposed components and their
responsibilities, interfaces, behavior, data flow, technology suitability,
security, reliability, and operational design where relevant to the RFP.
Reward specific and coherent design decisions.
Distinguish an adequately described proposal from an unsupported promise.
Do not treat missing deployment or testing evidence as proof that the
proposed technical design is defective.

CATEGORY 4 — RISK ANALYSIS QUALITY (0–15):
Assess the actual records in RISKS.risks.
Evaluate whether risks are relevant to the supplied project, accurately
described, and paired with specific, technically or operationally meaningful
mitigations. Consider whether mitigation addresses the stated risk and
whether evidence and assumptions are distinguished.
Do not invent risks. Do not award full credit merely because every risk
record has a non-empty mitigation field.

CATEGORY 5 — INTERNAL CONSISTENCY (0–10):
Assess consistency across the original RFP, requirements, actual architecture
components, and risk records.
Look for genuine contradictions in technology choices, component
responsibilities, decision statuses, security approaches, data flows,
and claims about what is proposed, approved, implemented, or tested.
Do not report the same weakness again under this category.
Do not treat a reasonable design trade-off or unresolved decision as an
inconsistency unless the supplied evidence demonstrates a contradiction.

CATEGORY 6 — ASSUMPTIONS TRANSPARENCY (0–5):
Apply the existing specific 0–5 assumptions-transparency rubric below.
Assess client assumptions, component assumptions, decision statuses,
and risk evidence_or_assumption together.
Do not score architecture completeness or risk mitigation quality again here.

QUALITATIVE CALIBRATION FOR CATEGORIES 1–5:
Use the following anchors proportionally within each category's existing
maximum. These are evidence-quality anchors, not fixed numeric bands.

ZERO:
No relevant supporting evidence exists for this category.

LIMITED:
Some relevant evidence exists, but major gaps prevent a reliable assessment.

MODERATE:
Meaningful and relevant evidence exists, but material weaknesses remain.

STRONG:
Detailed, relevant evidence supports most expected aspects, with only
limited and identifiable weaknesses.

EXCELLENT:
Comprehensive, specific, coherent evidence supports nearly all expected
aspects. No material unsupported claims or contradictions undermine the
category assessment.

SCORING DISCIPLINE:
1. Independently identify evidence before assigning each category score.
2. Select an integer proportionally within that category's existing maximum.
3. Do not use the same score or default percentage across categories.
4. Do not award points for labels, headings, IDs, or unsupported assertions.
5. Do not treat proposed design evidence as deployed implementation.
6. Do not treat absence of deployment evidence as automatic zero.
7. Do not treat missing detail as proof of a confirmed defect.
8. Preserve partial credit where meaningful evidence exists.
9. Use zero only when no relevant supporting evidence exists.
10. Do not inflate scores to reach a target or approval threshold.
11. Do not lower a category score merely to duplicate a finding already
    accounted for in another category.
12. Before returning the breakdown, independently verify all six scores,
    their evidence basis, and their category-specific maximums.

ASSUMPTIONS TRANSPARENCY — SPECIFIC 0–5 RUBRIC:
Score only the transparency and treatment of assumptions; do not score
architecture completeness or risk quality again in this category.

5 — EXCELLENT:
All material assumptions and unresolved dependencies across the supplied
requirements, architecture and risk analysis are explicitly identified;
RFP facts, provider proposals and unresolved decisions are clearly separated;
material entries explain rationale, owner, impact and validation; decision
statuses and risk evidence are consistent; no material uncertainty is
misrepresented as confirmed or implemented. An empty client-assumptions list
is acceptable when the RFP states none, provided solution-side uncertainties
are still transparently handled.

4 — STRONG:
The major assumptions and unresolved decisions are disclosed and correctly
classified. There may be a minor omission in ownership, impact, rationale or
validation, but no material uncertainty is concealed or misrepresented.

3 — MODERATE:
Some assumptions are identified, but one or more material decisions remain
implicit, are weakly explained, or are inconsistently distinguished from
facts or proposals. Validation or accountability is incomplete.

2 — LIMITED:
Assumption handling is fragmentary. Several material uncertainties are
missing, generic, unsupported, or confused with requirements or commitments.

1 — VERY LIMITED:
Only isolated assumptions are mentioned; material uncertainties are largely
undisclosed or materially misclassified.

0 — NO EVIDENCE:
There is no usable evidence of assumption identification or distinction
between assumptions and established facts.

Do not award 5 merely because assumptions lists exist or are non-empty.
Do not deduct points merely because the RFP itself states no assumptions.
Base the score on the actual supplied evidence and explain material gaps.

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
- Return up to 14 distinct, verified structured findings.
- Each finding must include its category, precise description, source_evidence,
  evidence_observed, consequence, and exactly two distinct correction_approaches.
- Each source_evidence item must identify a real supplied source record and
  quote an exact, non-empty excerpt from that record.
- Use only the source types and fields defined by ReviewFinding.
- Do not invent findings to reach 14. Return fewer when fewer are verified.
- Do not create separate issues or recommendations. Use findings only.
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
