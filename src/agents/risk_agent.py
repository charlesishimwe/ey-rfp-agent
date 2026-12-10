import json
from src.agents.engine import run_agent
from src.agents.schemas import RiskOutput


def analyze_risks(
    source_text: str,
    requirements: dict,
    architecture: dict,
    feedback: str = "",
) -> RiskOutput:
    return run_agent(
        "risk_analyst.txt",
        RiskOutput,
        instructions=f"""
Analyze risks for this specific procurement. Do not reuse assumptions
or risks from another project or sample RFP.

ORIGINAL RFP:
{source_text}

VALIDATED REQUIREMENTS:
{json.dumps(requirements, ensure_ascii=False, separators=(',', ':'), default=str)}

PROPOSED ARCHITECTURE:
{json.dumps(architecture, ensure_ascii=False, separators=(',', ':'), default=str)}

REVIEWER FEEDBACK:
{feedback}

Use reviewer feedback only as guidance for re-examining the risk analysis.
Verify each finding against the actual RFP and proposed architecture.
Do not treat reviewer wording as source evidence.

Identify distinct, material risks arising from:
- Explicit concerns and constraints in this RFP.
- Actual functional and non-functional requirements.
- The proposed architecture, dependencies and delivery approach.
- Reasonable professional assessments clearly labelled as assumptions.

Do not assume the project is an AI, RAG, customer-support, healthcare,
retail, forecasting or web application unless the supplied RFP establishes it.

For each risk:
- Explain the event, plausible cause and business consequence.
- Separate facts stated by the RFP from professional assumptions.
- Use an accurate category and high, medium or low likelihood and impact.
- Provide specific preventive, detective and/or corrective mitigation.
- Ensure mitigation is relevant to the actual risk and proposed architecture.
- Identify residual risk where material.
- Reference exact requirement IDs or source sections only when present.
- Do not invent systems, incidents, vulnerabilities, quotations or IDs.
- Do not claim proposed controls are already implemented.

Do not append generic controls merely to make the mitigation longer.
Do not add RAG, hallucination, vector database, human-support or LLM controls
unless they are relevant to this particular RFP and proposed architecture.

Return approximately 5-7 distinct risks when the source supports that number.
Do not manufacture risks to meet a numerical target.

Return valid JSON matching RiskOutput. Every risk must contain:
risk_id, category, description, likelihood, impact, mitigation,
evidence_or_assumption.

Use unique sequential risk IDs and lowercase likelihood and impact values.
Return JSON only.
""",
    )
