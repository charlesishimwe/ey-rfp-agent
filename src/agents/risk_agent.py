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
- In evidence_or_assumption, explicitly identify the basis as one of:
  an RFP-stated fact or constraint; a professional assessment not stated
  by the RFP; or a dependency on a proposed design decision.
- Explain briefly why a professional assumption is reasonable and what
  evidence or confirmation could validate it. Identify the responsible
  owner when material and supported by the context.
- Do not present a professional assessment as an RFP fact, a client
  commitment, or an implemented control.
- Keep the assumption basis specific to the risk; do not use generic
  labels such as "professional assumption" without explaining the basis.
- Use an accurate category and high, medium or low likelihood and impact.
- Provide specific preventive, detective and/or corrective mitigation.
- Ensure mitigation is relevant to the actual risk and proposed architecture.
- Identify residual risk where material.
- Reference exact requirement IDs or source sections only when present.
- Do not invent systems, incidents, vulnerabilities, quotations or IDs.
- Do not claim proposed controls are already implemented.

For this RFP, distinguish its stated project concerns from unresolved
solution dependencies. The RFP mentions integration complexity, operational
costs and system availability as potential concerns, and expects API integration.
It does not identify an existing customer-support platform, its API, an
integration endpoint, an escalation team or a routing channel.
Do not describe any such system or integration as an established fact.
FR-05 establishes the need to identify questions requiring human escalation;
it does not establish that an external support-system integration is required.
If the proposed design depends on an escalation destination or external system,
record that as an unresolved dependency, identify its owner and validation
approach, and explain the resulting delivery risk. Keep RFP-stated concerns,
professional assessments and proposed-design dependencies clearly distinct.

Do not append generic controls merely to make the mitigation longer.
Do not add RAG, hallucination, vector database, human-support or LLM controls
unless they are relevant to this particular RFP and proposed architecture.


RISK QUALITY AND MITIGATION CONTRACT:

For every material risk, write a complete risk-control analysis:
1. State the concrete risk event, its cause and its business consequence.
2. Explain why the likelihood and impact ratings are proportionate.
3. Give preventive, detective and corrective actions where relevant.
4. Identify the responsible owner and the evidence or milestone used to
   verify the mitigation, when supported by the design.
5. State material residual risk after mitigation.
6. Ensure the mitigation addresses the described cause, not merely the
   general topic or a requirement ID.
7. Keep every proposed control clearly labelled as proposed, not deployed.

SPECIFIC REVIEW OF THE RFP'S STATED CONCERNS:

RISK-001 — API integration and integration complexity:
The RFP identifies API integration and integration complexity, but does not
identify an existing external support platform, endpoint or vendor. A
defensible proposed mitigation may define an API contract and adapter
boundary, request/response schemas, authentication and transport protection,
input validation, version compatibility, timeout and retry policies,
idempotency where applicable, error handling, and contract/integration tests.
Treat the target system, credentials, API specifications and access approval
as dependencies requiring confirmation by the appropriate owner. Do not
claim an integration already exists.

RISK-002 — operational cost and scalability:
The RFP identifies operational costs and future scalability. Explain the
cost drivers relevant to the proposed design, such as compute, model
inference where applicable, document processing, storage, monitoring and
maintenance. Propose proportionate controls such as workload sizing,
capacity testing, usage and budget monitoring, resource limits, incremental
processing, and scaling based on measured demand. Where an AI model or
hosting option remains undecided, describe comparison and selection as a
design decision, not an established fact. Do not invent prices, savings,
traffic volumes, service tiers or numerical targets.

OTHER MATERIAL RISK AREAS:
Assess security and customer-information protection, availability and
recovery, source-document quality and freshness, grounded answer accuracy,
and escalation workflow dependencies only where they are supported by the
RFP or proposed architecture. Each mitigation must be specific to its risk.
Do not duplicate the same generic monitoring statement across risks.

CONSISTENCY:
Risk IDs must be unique. Requirement references must exist in the validated
RFP requirements. Risk descriptions, ratings, mitigations and assumptions
must agree with the proposed architecture. A mitigation must not depend on
an unconfirmed external system without recording that dependency.

Return approximately 5-7 distinct risks when the source supports that number.
Do not manufacture risks to meet a numerical target.

Return valid JSON matching RiskOutput. Every risk must contain:
risk_id, category, description, likelihood, impact, mitigation,
evidence_or_assumption.

Use unique sequential risk IDs and lowercase likelihood and impact values.
Return JSON only.
""",
    )
