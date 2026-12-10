from src.agents.engine import run_agent
from src.agents.schemas import ArchitectureOutput


def design_solution(requirements: dict, feedback: str = "") -> ArchitectureOutput:
    return run_agent(
        "solution_architect.txt",
        ArchitectureOutput,
        instructions=f"""
Prepare a client-ready architecture based only on the supplied RFP
requirements and their actual descriptions.

VALIDATED REQUIREMENTS:
{requirements}

REVIEWER FEEDBACK:
{feedback}

Treat reviewer feedback as issues to investigate and correct. Verify each
finding against the original requirement analysis and the proposed design.
Do not treat reviewer statements as new RFP requirements or source evidence.

REQUIREMENT-DRIVEN DESIGN:
- Derive the architecture from the actual requirement descriptions.
- Requirement IDs are identifiers only. Never infer their meaning from
  prefixes, numbering or assumed FR/NFR conventions.
- Map a requirement only to components that genuinely address it.
- One component may address multiple requirements where justified.
- A requirement may be addressed by multiple components where necessary.
- Do not invent components, requirement mappings, quotations or evidence.
- Do not create placeholder components merely to make every ID appear mapped.
- Make missing coverage visible in the architecture rather than concealing it.

TECHNICAL DESIGN:
- Select a coherent, proportionate technology stack.
- Explain component responsibilities, interfaces and data flow.
- Recommend technologies only where appropriate; distinguish proposals
  from technologies explicitly mandated by the RFP.
- Do not assume that the solution uses AI, LLMs, RAG, a web interface,
  a mobile application, bilingual processing or human escalation unless
  the actual requirements justify those capabilities.
- Do not introduce unnecessary infrastructure or complexity.

SECURITY AND OPERATIONS:
- Where applicable, describe provider-owned implementation responsibilities
  for authentication, authorization, least privilege, data isolation,
  encryption, secrets, audit logging and monitoring.
- Do not transfer provider implementation responsibilities to the client.
- Distinguish genuine client decisions from proposed technical controls.
- Record only material unresolved assumptions. State their rationale,
  owner, impact and validation approach.
- Address performance, availability, scalability, privacy and recovery
  only to the extent relevant to the actual requirements and architecture.

EVIDENCE:
Every component must include all eight schema fields:
name, responsibility, technology, rationale, requirement_ids,
decision_status, implementation_evidence and assumptions.

Implementation evidence must accurately summarize the source requirement
or identify a proposed design decision. Source requirements prove what
is requested; they do not prove that the proposed implementation exists.

Use only supplied requirement IDs. Do not claim deployment, implementation,
testing, compliance or client approval without evidence.

Return a technically feasible architecture. Do not inflate coverage.
""",
        revision_feedback=feedback,
    )
