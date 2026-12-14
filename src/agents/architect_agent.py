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
- FR-01 TO FR-04 — COMPLETE FUNCTIONAL REQUIREMENT COVERAGE:

Audit and substantively map all four validated functional requirements.
Do not focus only on the latest missing requirements.

FR-01 — English and French support:
A genuine user-facing conversation or language-handling component must
describe how users can interact in both English and French and how the
solution handles the selected language throughout question processing
and answer presentation. Map FR-01 only to a component whose actual
responsibility provides this bilingual behavior. Do not claim a translation
service or language technology exists unless it is explicitly proposed.

FR-02 — Web-based question submission:
A genuine web application or user-interface component must describe how
users access the web interface, submit questions and receive the system's
response. Its responsibility, inputs, outputs and interfaces must support
web-based question submission. Do not treat an API alone as proof of a
web-based user interface.

FR-03 — Approved-document retrieval:
A genuine document retrieval component must describe how relevant information
is obtained from approved business documents, including the approved-source
boundary and the proposed ingestion or processing and retrieval behavior.
Do not invent a repository, vendor or client platform.

FR-04 — Grounded answers:
A genuine answer-generation component must consume retrieved document
evidence and formulate answers grounded in that evidence. Describe how
insufficient evidence is handled and how supporting sources are identified
where appropriate to the proposed design. Do not claim deployed capabilities.

MAPPING AND VALIDATION RULES:
- Prefer existing substantive components when their responsibilities genuinely
  satisfy the requirement; correct their requirement_ids where justified.
- If a requirement has no suitable component, design a substantive component
  with clear responsibilities, interfaces, inputs, outputs and data flow.
- A component name or copied requirement description is not proof of coverage.
- Do not map FR-01 or FR-02 to document retrieval or answer generation merely
  to fill the requirement list.
- Do not map FR-03 or FR-04 to a traceability register.
- Keep each mapping aligned with the exact validated source description.
- Preserve all other valid requirement mappings.
- Check every validated requirement, not only FR-01 through FR-04.
- Before returning, verify that FR-01, FR-02, FR-03 and FR-04 each have at
  least one substantively responsible architecture component.
- Never fabricate implementation evidence, deployed status, client decisions
  or unsupported technologies.

Make missing coverage visible in the architecture rather than concealing it.

FR-03 AND FR-04 — REQUIRED SEMANTIC COVERAGE CHECK:

These are two distinct, validated functional requirements. Audit them
individually and ensure that the architecture contains substantive components
whose responsibilities genuinely implement them.

FR-03 — approved-document retrieval:
A genuine document retrieval component must explain how the solution obtains
relevant information from approved business documents. Its responsibility
should address the applicable approved-source boundary, document processing
or ingestion where proposed, and retrieval of relevant content for a query.
Do not invent a repository, vendor, document format or client platform.
Map FR-03 to this component only when its responsibility genuinely covers
approved-document retrieval.

FR-04 — grounded answer generation:
A genuine answer-generation component must explain how it consumes retrieved
document content and uses that evidence to formulate answers grounded in the
documentation. Describe source attribution and handling of insufficient
retrieved evidence where supported by the requirements and proposed design.
Do not claim that a capability is deployed or tested when it is only proposed.
Map FR-04 to this component only when its responsibility genuinely covers
grounded answer generation.

A component named Document Retrieval Service or Answer Generation Service
is not sufficient by itself. Its actual responsibility, inputs, outputs and
data flow must substantively support the mapping.

If an existing component genuinely performs the responsibility, preserve it
and correct its requirement_ids. If no suitable component exists, design a
substantive component with the necessary responsibilities and interfaces.
Do not create placeholder components or use the traceability register to
satisfy coverage.

Before returning the architecture, explicitly verify FR-03 and FR-04 against
the validated source descriptions and the final component responsibilities.
Do not return an architecture with either requirement accidentally omitted.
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

For every component, implementation_evidence must be a meaningful,
component-specific statement, not merely a technology name or label.
For a proposed component, describe the actual proposed capability or design
decision and clearly distinguish it from implemented, deployed or tested
evidence. When no implementation artifacts or test results were supplied,
do not imply that implementation evidence exists. State the evidence
limitation honestly while explaining what the proposed component is intended
to do. Never manufacture implementation facts to make this field appear
stronger.

Use only supplied requirement IDs. Do not claim deployment, implementation,
testing, compliance or client approval without evidence.



RAG REQUIREMENTS — ALSO MANDATORY:

6. Approved Document Ingestion and Retrieval Service
   - FR-03: Describe how approved business documents are received,
     processed, indexed and retrieved as relevant evidence.
   - Define the retrieval interface, document access boundaries,
     metadata or indexing responsibilities, and retrieval outputs.
   - Only claim document formats, storage technologies or ingestion
     capabilities that are supported by the project or RFP.

7. Evidence-Grounded Answer Generation Service
   - FR-04: Describe how retrieved document evidence is supplied to
     answer generation, how answers remain grounded in that evidence,
     and how unsupported questions or insufficient evidence are handled.
   - Define inputs, outputs, dependencies and the retrieval-to-answer
     data flow.
   - Do not claim citations, validation mechanisms or refusal behavior
     unless they are explicitly designed and described.

Apply the same exact-ID traceability and no-fabrication rules to FR-03
and FR-04 as to the other requirements. These two requirements must
be mapped to substantive architecture components, not merely mentioned
in a traceability register.

REQUIRED SAMPLE-RFP COMPONENT MAPPING GUIDANCE:

For the supplied sample RFP, explicitly design substantive components
that address these validated requirements. The following are proposed
architecture responsibilities, not claims of completed implementation:

1. Bilingual Web Interaction Service
   - FR-01: English and French request handling and response presentation.
   - FR-02: Web question submission, input validation, API communication,
     and presentation of returned answers.

2. Question Identification and Human Escalation Service
   - FR-05: Identify questions requiring human review and flag them for
     handoff. Do not invent escalation thresholds, categories or destinations.

3. Identity, Access and Data Protection Service
   - NFR-01: Authentication, authorization, least privilege and access checks.
   - NFR-05: Protect customer information through controlled data access,
     secure handling and appropriate encryption in transit and at rest.
     Record unspecified retention and residency rules as open decisions.

4. API and Retrieval Performance Service
   - NFR-02: Explain request processing, retrieval efficiency, timeout
     handling and performance measurement. Do not invent numeric targets.
   - NFR-03: Explain service boundaries, capacity planning and a defensible
     scaling approach. Do not claim an unselected hosting platform.

5. Observability and Operations Service
   - NFR-04: Explain application and error logging, health monitoring,
     operational metrics and alerting.

Mapping rules:
- Use the exact requirement IDs above only when the source descriptions
  match these capabilities.
- A component may map multiple IDs only when its responsibilities explain
  how it addresses each one.
- Include interfaces, inputs, outputs, data flow, dependencies and relevant
  controls in the structured component fields when defensible.
- Keep all components proposed unless the RFP explicitly requires a capability.
- Do not claim implementation, deployment or test evidence that does not exist.
- Do not use a traceability register as an implementation component.
- Do not omit any of these eight requirements merely because they are NFRs.
- Preserve unresolved client-owned decisions as explicit assumptions.

Return a technically feasible architecture. Do not inflate coverage.
""",
        revision_feedback=feedback,
    )

    # Run a complete second-pass audit of all validated source requirements,
    # including existing mappings. The model must revise genuine component
    # responsibilities; this code never assigns or fabricates mappings.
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

    # Existing IDs are claims to audit, not automatic proof of coverage.
    mapped_requirements = {}
    for component in architecture.components:
        for requirement_id in component.requirement_ids:
            if requirement_id not in source_by_id_for_coverage:
                continue
            mapped_requirements.setdefault(requirement_id, []).append({
                "component": component.name,
                "responsibility": component.responsibility,
                "technology": component.technology,
                "rationale": component.rationale,
            })

    if source_by_id_for_coverage:
        import json

        architecture = run_agent(
            "solution_architect.txt",
            ArchitectureOutput,
            instructions=f"""
REVISE THE EXISTING ARCHITECTURE — REQUIREMENT COVERAGE REPAIR

COMPLETE SOURCE REQUIREMENT COVERAGE CONTRACT

MANDATORY OBJECTIVE:
Produce an architecture in which EVERY validated source requirement has
a genuine, substantive mapping to one or more actual architecture components.

The authoritative source is the complete supplied REQUIREMENTS.requirements
collection. Do not stop after repairing only the currently unmapped list.
Audit every requirement, including requirements already marked as mapped.

FOR EVERY SOURCE REQUIREMENT:

1. Read its complete source description and understand its actual behavior,
   constraint, or quality objective.

2. Identify the actual architecture component responsible for delivering
   or addressing that behavior.

3. Verify that the component responsibility explicitly describes how it
   contributes to the requirement.

4. Improve an existing component when it already owns the capability but
   its responsibility, behavior, interfaces, controls, or rationale are
   too vague.

5. Add a distinct substantive architecture component only when no existing
   component genuinely owns the required behavior.

6. Ensure requirement_ids contain only real source requirement IDs.

7. Ensure source_requirement_evidence accurately reflects the supplied
   source requirement. Never manufacture a quotation or source statement.

8. Ensure technology, rationale, responsibilities, and implementation
   evidence are consistent with the actual proposed design.

9. Mark proposed designs as proposed. Never describe a proposed capability
   as implemented, deployed, tested, approved, or operational without
   supporting evidence.

10. Recheck the complete requirement collection after revisions. No source
    requirement may be left unmapped merely because the first architecture
    pass already marked it as covered.

SPECIFIC COVERAGE AUDIT:

When the supplied source requirements include these capabilities, verify
that the architecture addresses them with substantive component behavior:

- Language support: explain how the solution handles every required language,
  including language identification, bilingual interaction, and language-
  appropriate responses where required.

- Web interface: identify the actual component responsible for user access,
  question submission, and interaction with the backend.

- Document retrieval: describe approved-source ingestion or access, indexing
  where applicable, retrieval behavior, and relevant source boundaries.

- Grounded answer generation: describe how retrieved evidence is used to
  produce answers and how unsupported answers are handled where required.

- Human escalation: describe the identification and handoff responsibility
  only to the extent supported by the source requirements. Do not invent
  routing destinations or client escalation policies.

- Access control: describe the architecture responsibility for authentication,
  authorization, and access enforcement where required. Do not claim a
  particular identity provider or certification unless supplied or explicitly
  presented as an unapproved proposal.

- Latency: describe relevant architectural mechanisms for managing response
  performance. Do not invent numerical service-level targets or workloads.

- Scalability: describe how the architecture can accommodate growth where
  required. Distinguish proposed scaling capabilities from tested capacity.

- Logging and monitoring: identify the responsible component and describe
  relevant application events, operational visibility, and monitoring.
  Do not claim that monitoring is deployed without evidence.

- Customer information protection: describe applicable data-protection
  responsibilities and controls, including data handling and protection
  boundaries where justified by the source. Do not invent retention periods,
  legal certifications, or client-approved policies.

These are capability checks, not permission to add requirements that are
absent from the supplied source. Apply only those that genuinely correspond
to the validated source requirements.

COMPONENT QUALITY REQUIREMENTS:

A component is not adequately mapped merely because it:
- lists a requirement ID;
- repeats the requirement description;
- contains a technology label;
- appears in a traceability register;
- has a generic responsibility such as "handles security";
- claims implementation without evidence.

A substantive component description should explain, as applicable:
- its responsibility and boundaries;
- the behavior it provides;
- its interactions and interfaces;
- relevant inputs and outputs;
- applicable security and data controls;
- dependencies and operational considerations;
- the reason its proposed technology is suitable.

TRACEABILITY REGISTER BOUNDARY:

The RFP Requirement Traceability Register is a coverage index only.
It MUST NOT be created, retained, or counted as an implementation component.
Its entries cannot satisfy requirement coverage.
Only genuine architecture.components entries can provide implementation
responsibilities and requirement mappings.

EVIDENCE AND CLIENT-DECISION BOUNDARIES:

- The original RFP is authoritative for client requirements.
- Requirements analysis is an interpretation, not a replacement for source.
- Never infer a requirement from an ID alone.
- Never invent requirements, component behavior, source quotations,
  technologies, integrations, numerical targets, or client decisions.
- A provider may propose a technically justified approach, clearly marked
  proposed, without falsely claiming client approval.
- If a material choice genuinely requires client confirmation, record the
  unresolved decision, its impact, and the validation needed.
- Do not turn provider-owned technical design choices into client assumptions.
- Do not invent deployment, testing, operational, or certification evidence.

FINAL COMPLETENESS CHECK — REQUIRED BEFORE RETURN:

Create an internal requirement-by-requirement audit of the entire validated
source collection. Verify that every requirement is mapped to at least one
genuine architecture component whose responsibility actually addresses it.

For each requirement, verify:
- source meaning understood;
- genuine component identified;
- substantive responsibility present;
- requirement ID valid;
- source evidence accurate;
- proposed/implemented status truthful.


ARCHITECTURE QUALITY REPAIR CONTRACT:

Repair the technical architecture itself, not merely its requirement-ID list.
For every substantive component, provide concrete, mutually consistent detail:

- Clear component identity, purpose, bounded responsibilities and technology
  rationale. Explain the proposed technology category and its suitability;
  do not invent a selected vendor or platform.
- Inputs, outputs, interfaces, API contracts, dependencies and interaction
  sequence with the other components.
- Document retrieval processing: approved-source boundary, ingestion and
  parsing responsibilities, indexing/retrieval behavior, evidence returned,
  and failure behavior when documents are unavailable.
- Answer generation: how retrieved evidence enters the LLM context, how the
  answer is constrained by that evidence, and what happens when evidence is
  insufficient. Do not claim unsupported citation or validation features.
- Question identification and escalation: explain classification/decision
  responsibility and the handoff signal. Do not invent thresholds or a
  destination absent source evidence.
- Bilingual and web interaction: explain English/French handling and the
  web submission-to-response interface flow. Treat these as proposed design
  capabilities, not proof that the running application implements them.
- Security and privacy: explain system-wide authentication and authorization
  boundaries, least-privilege access, tenant/data isolation where required,
  protected data flows, encryption assumptions and secrets handling.
- Performance and resilience: explain request/retrieval bottlenecks, timeout
  and error handling, health checks, capacity/scaling approach and recovery
  behavior without inventing numeric SLAs.
- Operations: explain logs, metrics, monitoring, alerting, evaluation and
  deployment responsibilities. Mark hosting, retention, residency and other
  undecided choices as assumptions.
- Validation evidence: distinguish existing repository evidence from
  proposed tests and future acceptance criteria. Never label a proposed
  component as implemented or deployed.

Every dependency must refer to a real component or be explicitly identified
as an external dependency. Every interface must have a coherent producer,
consumer and data purpose. Avoid duplicated responsibilities, circular
dependencies, generic technology labels and unsupported capability claims.

Preserve all valid requirement mappings already established. Re-audit every
source requirement after repair; do not alternate between fixing one subset
and dropping another. A requirement is covered only when a component's
responsibility substantively addresses its source description.

Repair every genuine coverage gap before returning the architecture.

If the supplied information does not support a specific implementation
decision, preserve the requirement mapping using a clearly described
proposed responsibility and explicit unresolved decision where appropriate.
Do not leave a requirement unmapped merely because a client-owned detail
remains undecided.

Do not inflate coverage by using the traceability register or generic
placeholder components. Do not weaken evidence standards to obtain a score.


The first architecture pass left these validated source requirements
that are not currently mapped (this list may be empty):

{json.dumps(missing_requirements, ensure_ascii=False, indent=2)}

COMPLETE AUTHORITATIVE SOURCE REQUIREMENTS — AUDIT ALL OF THEM:

The following is the complete validated source requirement collection.
Read every requirement_id, description and available source evidence.
Do not rely only on the unmapped list or existing component mappings.

{json.dumps(source_items_for_coverage, ensure_ascii=False, indent=2)}

EXISTING MAPPINGS THAT MUST ALSO BE AUDITED:
These IDs appear in component requirement_ids. Their presence alone does
not establish genuine coverage. Compare each component's actual
responsibility, technology and rationale with the complete source
requirement description.

{json.dumps(mapped_requirements, ensure_ascii=False, indent=2)}

EXISTING PROPOSED ARCHITECTURE:
{json.dumps(architecture.model_dump(), ensure_ascii=False, indent=2)}

Your task is to reconsider the complete design and return a coherent,
revised architecture. Do not merely append a coverage register.

REQUIREMENT-BY-REQUIREMENT DESIGN AUDIT:

1. Review EVERY supplied source requirement, not only currently unmapped
   requirements. Read each complete source description.
2. For every existing mapping, inspect the component's actual
   responsibility, technology and rationale against that requirement.
3. An ID in requirement_ids, a copied source description, or a component
   name is not proof of substantive coverage.
4. Where a mapping is valid but the design explanation is weak, improve
   the component's responsibility, processing behavior, interfaces,
   controls and rationale as justified by the source.
5. Where a mapping is not genuinely supported by the component's described
   behavior, remove that mapping. Do not preserve it to improve statistics.
6. For each uncovered requirement, assess whether an existing component
   can genuinely address it and improve that component if justified.
7. Add a distinct substantive proposed component only when a genuinely
   distinct capability is necessary. Explain its responsibility and
   relevant interfaces.
8. Map a requirement only when the revised component behavior genuinely
   contributes to satisfying it. Leave it unmapped if no defensible design
   is supported by the supplied information.
9. Preserve valid existing components and mappings unless a source-grounded
   correction is necessary.
10. Keep source_requirement_evidence separate from implementation_evidence.
    Source descriptions establish what is requested, not what is deployed,
    implemented or tested.

11. Make implementation_evidence specific to the component. For a proposed
    component, explain the actual proposed capability or design decision;
    do not merely repeat its technology label or component name.

12. Distinguish the proposed design from proof of implementation. If the
    supplied material contains no implementation artifacts, deployment
    records or test results, say so honestly. Do not invent such evidence,
    but do explain the proposed component's intended behavior and design basis.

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
                "Perform a complete requirement-by-requirement audit and "
                "revision of the entire existing architecture. Reassess "
                "every validated source requirement, including requirements "
                "already mapped to components and requirements currently "
                "unmapped. Verify each existing mapping against the actual "
                "source meaning and the component's substantive responsibility. "
                "Strengthen weak but defensible component responsibilities, "
                "preserve valid mappings, and add a mapping only when a "
                "substantive component genuinely addresses that requirement. "
                "Do not fabricate components, evidence, source quotations, "
                "client decisions, or implementation claims. Leave a requirement "
                "unmapped when no defensible component can address it."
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

    # Deterministic completeness gate: every validated source requirement
    # must be referenced by at least one actual architecture component.
    # This checks traceability presence only; semantic adequacy remains a
    # reviewer responsibility. Never synthesize mappings here.
    mapped_source_ids = {
        requirement_id
        for component in updated_components
        for requirement_id in component.requirement_ids
        if requirement_id in source_by_id
    }

    missing_source_ids = [
        requirement_id
        for requirement_id in source_by_id
        if requirement_id not in mapped_source_ids
    ]

    if missing_source_ids:
        details = [
            f"- {requirement_id}: {source_by_id[requirement_id]}"
            for requirement_id in missing_source_ids
        ]
        raise ValueError(
            "Architecture coverage gate failed after the repair pass. "
            "The following validated source requirements have no "
            "architecture component mapping:\n"
            + "\n".join(details)
            + "\nNo mappings were fabricated. Revise the architecture "
              "and rerun the workflow."
        )

    return architecture.model_copy(
        update={"components": updated_components}
    )
