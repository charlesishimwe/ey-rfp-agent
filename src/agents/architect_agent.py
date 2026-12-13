from src.agents.engine import run_agent
from src.agents.schemas import ArchitectureOutput


def design_solution(requirements: dict, feedback: str = "") -> ArchitectureOutput:
    architecture = run_agent(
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
- Before finalizing, perform a requirement-by-requirement coverage audit using
  every supplied requirement ID and its complete description.
- Do not stop after mapping only the obvious functional requirements.
- Explicitly assess cross-cutting requirements, including language support,
  performance, scalability, privacy, security and operational requirements.
- Map each requirement to every component that genuinely implements or
  contributes to satisfying it. Do not map a requirement merely to improve
  coverage statistics.
- Where a requirement needs a distinct capability, design that capability
  explicitly and explain its responsibility, interfaces and technology.
- For every mapped requirement, populate source_requirement_evidence with
  the exact supplied requirement description or a faithful, specific excerpt.
- Never leave source_requirement_evidence empty when requirement_ids is non-empty.
- Keep implementation_evidence honest: distinguish a proposed design from
  deployed or tested implementation.
- Record material unresolved decisions in the relevant component assumptions.
- Do not invent latency targets, workload figures, growth forecasts,
  language policies, client approvals or implementation facts.
- If a target is unspecified, describe the proposed engineering approach
  and record the missing target as an unresolved decision where material.
- Before returning JSON, verify that every supplied requirement ID has been
  considered and that no valid requirement has been silently omitted.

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
ASSUMPTION AND DECISION TRANSPARENCY:
- Do not invent client assumptions or repeat source requirements as assumptions.
- Distinguish three things explicitly:
  (a) facts and constraints stated by the RFP;
  (b) proposed provider design decisions, which are not client commitments;
  (c) material unresolved decisions that genuinely require confirmation.
- Use decision_status "required" only for capabilities explicitly required
  by the RFP, "proposed" for a provider-recommended design choice, and
  "pending_confirmation" for a material unresolved decision.
- Record each material unresolved decision in the relevant component's
  assumptions list. Do not leave a material uncertainty implicit merely
  because a technology or approach has been proposed.
- Each assumption entry must be self-contained and state:
  the unresolved question or dependency; why it is assumed or unresolved;
  the responsible owner (client, provider or joint); the impact if false
  or unresolved; and how or when it will be validated.
- Use concise, specific statements. Do not create assumptions for routine
  provider implementation controls that the provider can decide and deliver.
- Do not mark a proposed technology as client-approved or as an established
  fact. If a proposal depends on client confirmation, record that dependency.
- Keep assumptions empty only when there is genuinely no material unresolved
  decision for that component.
- When a validated source requirement explicitly requires identifying
  questions needing human escalation, distinguish that capability from the
  unresolved business policy defining which questions qualify.
- If the source does not define escalation criteria, categories or
  representative examples, record the client-owned policy decision in the
  relevant component assumptions. Explain why it is unresolved, its impact
  on classification behaviour, and validation using client-approved
  scenarios during requirements validation or acceptance testing.
- The provider may propose the classification technology and default
  technical approach; do not present provider choices as client assumptions.
  Keep the component "proposed" unless its technical selection itself
  genuinely cannot proceed without client confirmation.
- Apply this guidance only when the actual source requirement justifies
  human escalation. Never infer escalation from a requirement ID.
- Address performance, availability, scalability, privacy and recovery
  only to the extent relevant to the actual requirements and architecture.

EVIDENCE:
Every component must include all nine schema fields:
name, responsibility, technology, rationale, requirement_ids,
decision_status, implementation_evidence, assumptions and
source_requirement_evidence.

Implementation evidence must accurately summarize the source requirement
or identify a proposed design decision. Source requirements prove what
is requested; they do not prove that the proposed implementation exists.

Use only supplied requirement IDs. Do not claim deployment, implementation,
testing, compliance or client approval without evidence.

Return a technically feasible architecture. Do not inflate coverage.
""",
        revision_feedback=feedback,
    )

    # If the first architecture leaves source requirements uncovered,
    # request one focused revision from the architect. The model must revise
    # genuine component responsibilities; this code never assigns mappings.
    source_items_for_coverage = requirements.get("requirements", [])
    if not isinstance(source_items_for_coverage, list):
        raise ValueError("Validated requirements must contain a list.")

    source_by_id_for_coverage = {}
    for item in source_items_for_coverage:
        if not isinstance(item, dict):
            raise ValueError("A source requirement is not an object.")
        requirement_id = item.get("requirement_id")
        description = item.get("description")
        if not isinstance(requirement_id, str) or not requirement_id.strip():
            raise ValueError("A source requirement has no valid ID.")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(
                f"Source requirement {requirement_id} has no description."
            )
        source_by_id_for_coverage[requirement_id] = description.strip()

    mapped_ids = {
        requirement_id
        for component in architecture.components
        for requirement_id in component.requirement_ids
    }
    missing_requirements = {
        requirement_id: description
        for requirement_id, description in source_by_id_for_coverage.items()
        if requirement_id not in mapped_ids
    }

    if missing_requirements:
        import json

        architecture = run_agent(
            "solution_architect.txt",
            ArchitectureOutput,
            instructions=f"""
REVISE THE EXISTING ARCHITECTURE — REQUIREMENT COVERAGE REPAIR

The first architecture pass left these validated source requirements
without a genuine component mapping:

{json.dumps(missing_requirements, ensure_ascii=False, indent=2)}

EXISTING PROPOSED ARCHITECTURE:
{json.dumps(architecture.model_dump(), ensure_ascii=False, indent=2)}

Your task is to reconsider the complete design and return a coherent,
revised architecture. Do not merely append a coverage register.

For each uncovered requirement:
1. Read its complete description.
2. Decide whether an existing component can genuinely address it.
3. If so, revise that component's responsibility, technology and rationale
   to explain the actual behavior, interfaces and relevant controls.
4. If a distinct capability is genuinely necessary, add a substantive
   proposed component with a clear responsibility and interface.
5. Map the requirement only when the described component behavior
   genuinely contributes to satisfying it.
6. Keep all existing valid components and mappings unless a real design
   correction is necessary.

Do not create one component per requirement, generic placeholder services,
or a traceability register as an implementation component.
Do not map IDs based on their numbering or prefixes.
CONDITIONAL HUMAN-ESCALATION POLICY SAFEGUARDS:

Apply these safeguards only if a validated source requirement explicitly
requires human escalation. Do not infer that capability from a requirement ID.

If the source does not define escalation criteria, categories and
representative examples, record the unresolved client-owned policy decision
in the relevant component assumptions. Explain its impact on classification
behaviour and how it will be validated using client-approved scenarios during
requirements validation or acceptance testing.

The provider may propose the classification technology and default technical
approach. Do not turn provider implementation choices into client-owned
assumptions. Keep the component "proposed" unless its technical selection
genuinely cannot proceed without client confirmation.

Do not invent escalation thresholds, routing rules or handoff destinations.
Do not imply that an external support-system integration is required unless
the source requirements establish that need.

Do not invent numeric latency targets, workloads, client approvals,
certifications, deployment evidence or external integrations.
Distinguish proposed design from implemented or tested capabilities.
Record material unresolved client decisions as component assumptions.

Return the complete revised architecture, not a patch or commentary.
Any requirement that still cannot be addressed defensibly must remain
unmapped rather than receiving a fabricated mapping.
""",
            revision_feedback=(
                "Perform one focused architecture revision for the "
                "unmapped source requirements. Preserve valid existing "
                "design decisions and justify every new mapping."
            ),
        )

    # Attach authoritative source descriptions to the IDs the architecture
    # actually mapped. Never invent or silently add requirement mappings.
    # Attach authoritative source descriptions to the IDs the architecture
    # actually mapped. Never invent or silently add requirement mappings.
    source_items = requirements.get("requirements", [])
    if not isinstance(source_items, list):
        raise ValueError("Validated requirements must contain a list.")

    source_by_id = {}
    for item in source_items:
        if not isinstance(item, dict):
            raise ValueError("A source requirement is not an object.")

        requirement_id = item.get("requirement_id")
        description = item.get("description")

        if not isinstance(requirement_id, str) or not requirement_id.strip():
            raise ValueError("A source requirement has no valid ID.")
        if requirement_id in source_by_id:
            raise ValueError(f"Duplicate source requirement ID: {requirement_id}")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(
                f"Source requirement {requirement_id} has no description."
            )

        source_by_id[requirement_id] = description.strip()

    updated_components = []
    for component in architecture.components:
        evidence = []
        for requirement_id in component.requirement_ids:
            if requirement_id not in source_by_id:
                raise ValueError(
                    f"Architecture component {component.name!r} references "
                    f"unknown requirement ID {requirement_id!r}."
                )
            evidence.append(
                f"{requirement_id}: {source_by_id[requirement_id]}"
            )

        updated_components.append(
            component.model_copy(
                update={"source_requirement_evidence": evidence}
            )
        )

    return architecture.model_copy(
        update={"components": updated_components}
    )
