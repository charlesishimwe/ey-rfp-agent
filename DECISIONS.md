# RFPILOT AI — Architecture and Engineering Decisions

This document records the principal engineering decisions behind RFPILOT AI, including their rationale, trade-offs, and implementation boundaries.

The project is a local-first AI engineering prototype. These decisions describe the current implementation and its intended behavior; they do not imply production certification.

## 1. Local-first LLM inference

**Decision:** Use Ollama as the default model runtime.

**Rationale:**
- Supports local development and demonstration.
- Avoids requiring a hosted, per-token LLM API for the default workflow.
- Gives the developer control over the locally configured model.

**Current configuration:**
- Runtime: Ollama.
- Default chat model: `llama3.2:3b`.
- Default endpoint: `http://localhost:11434`.
- Temperature: `0`.
- Configured maximum generated tokens: `4096`.
- Configured context window: `8192`.

**Trade-offs and limitations:**
- Model quality and response consistency depend on the selected model.
- Inference speed depends on local hardware and system resources.
- Context and generation limits constrain the amount of information processed.
- Local inference does not automatically provide security, privacy, or regulatory compliance.

## 2. LangGraph workflow orchestration

**Decision:** Represent the analysis process as an explicit LangGraph workflow.

**Rationale:**
- Makes agent stages and state transitions easier to inspect.
- Supports controlled progression through analysis stages.
- Allows reviewer feedback to trigger a bounded revision cycle.
- Provides a workflow structure that can be tested.

**Current stages:**
1. Requirements Analyst.
2. Solution Architect.
3. Risk Analyst.
4. Critic / Reviewer.

**Trade-offs and limitations:**
- Multi-stage execution increases total latency and model calls.
- Errors in an earlier stage can affect downstream results.
- A bounded revision process cannot guarantee approval.
- The workflow can terminate with `needs_revision`.

## 3. Structured output contracts with Pydantic

**Decision:** Use Pydantic schemas to validate structured agent outputs.

**Rationale:**
- Detects missing fields and malformed data.
- Establishes consistent contracts between workflow stages.
- Makes validation errors easier to diagnose.
- Reduces downstream failures caused by unexpected output structures.

**Trade-offs and limitations:**
- Schema validity does not prove factual correctness.
- A structurally valid response can still contain unsupported claims.
- Model outputs may require normalization or correction before validation succeeds.

## 4. Source-grounded requirement validation

**Decision:** Validate extracted requirements against the original RFP text.

**Rationale:**
- Reduces unsupported requirement IDs.
- Helps prevent invented procurement obligations.
- Preserves a connection between extracted requirements and source evidence.

**Trade-offs and limitations:**
- Text matching and normalization may not recognize every paraphrase.
- Poorly formatted source documents can reduce evidence quality.
- Human review may still be necessary to resolve ambiguous or incomplete evidence.

## 5. Architecture-to-requirement traceability

**Decision:** Validate architecture references against extracted requirements.

**Rationale:**
- Encourages explicit relationships between business needs and proposed technical components.
- Makes architecture coverage easier to inspect.
- Helps identify unsupported requirement references.

**Trade-offs and limitations:**
- A valid reference does not prove that the proposed component is technically appropriate.
- Traceability does not establish feasibility, cost-effectiveness, or implementation completeness.
- Architecture decisions still require qualified technical review.

## 6. Evidence-aware risk analysis

**Decision:** Validate risk evidence against the original source and available validated solution artifacts.

**Rationale:**
- Encourages risks to be connected to actual project information.
- Reduces unsupported risk assertions.
- Separates original source evidence from generated reviewer commentary.

**Trade-offs and limitations:**
- The model may overlook risks that are implicit or outside the supplied documents.
- Evidence validation cannot establish that the risk assessment is exhaustive.
- Risk severity and mitigation suitability require human judgment.

## 7. Independent critic / reviewer stage

**Approval policy (updated 2026-12-13):**
- Reviewer scores of **80/100 or higher** are classified as `approved`.
- Reviewer scores **below 80/100** are classified as `needs_revision`.
- Approval is determined by this score threshold. Findings and recommendations remain visible and are not considered resolved merely because the threshold is met.
- A historical run may be reclassified under a changed approval policy without changing its original score or recorded findings.
- This is a workflow policy decision; it is not a claim of remediation, independent expert validation, or production certification.


**Decision:** Keep a distinct critic/reviewer stage after requirements, architecture, and risk analysis.

**Rationale:**
- Provides an additional quality-control stage.
- Produces a review decision and score.
- Identifies issues and recommendations.
- Supports bounded revision based on review feedback.

**Current behavior:**
- The workflow supports up to two revision attempts.
- The reviewer can reject the current analysis.
- The workflow may finish with `needs_revision`.
- Approval is not forced.

**Trade-offs and limitations:**
- The reviewer is itself model-driven and may make mistakes.
- A reviewer score is not an independent certification of quality.
- Review feedback must not be confused with original RFP evidence.

## 8. Conservative preliminary document classification

**Decision:** Apply a preliminary document-classification gate before full agent analysis.

**Rationale:**
- Helps prevent clearly unrelated documents from entering the RFP workflow.
- Provides an initial safeguard against inappropriate document processing.
- Allows ambiguous inputs to be treated cautiously.

**Trade-offs and limitations:**
- Classification relies on heuristic signals.
- Unusual RFPs may be misclassified.
- The gate is not a definitive legal or procurement classification.
- Human review may be required for ambiguous documents.

## 9. Page-aware PDF ingestion

**Decision:** Preserve page associations when extracting PDF text and creating document chunks.

**Rationale:**
- Helps retain source context.
- Supports evidence traceability.
- Makes it easier to investigate where extracted information originated.

**Current document support:**
- PDF.
- TXT.
- Streamlit upload interface limit: 20 MB.

**Trade-offs and limitations:**
- Extraction quality depends on document structure and text availability.
- Scanned documents may require OCR.
- OCR capability is not assumed to be implemented.
- Password-protected or malformed documents may require separate handling.

## 10. Streamlit demonstration interface

**Decision:** Use Streamlit as the primary demonstration interface.

**Rationale:**
- Provides a Python-native application interface.
- Supports document upload and analysis.
- Provides workspace, portfolio, agent, reporting, and system views.
- Reduces the infrastructure needed for a prototype demonstration.

**Trade-offs and limitations:**
- A production multi-user application may require a separate frontend and API architecture.
- Authentication, authorization, background processing, and concurrency require additional engineering.
- The current interface should not be treated as a production security boundary.

## 11. Operational observability

**Decision:** Record LLM-call outcomes and workflow-level operational metrics.

**Rationale:**
- Helps diagnose model and workflow failures.
- Makes execution duration measurable.
- Supports inspection of token usage when metadata is available.
- Provides a local API cost estimate.

**Current metrics include:**
- LLM call count.
- Successful and failed LLM calls.
- Individual and workflow latency.
- Input and output token counts when available.
- Local API cost estimate.

**Trade-offs and limitations:**
- Token metadata may not be available for every call.
- Local API cost of USD 0.00 does not include hardware or electricity.
- Prototype-level metrics are not a complete distributed tracing or production monitoring platform.
- Logs and observability artifacts may contain sensitive information.

## 12. Separate structural evaluation from reviewer scoring

**Decision:** Keep deterministic structural evaluation separate from the model-driven reviewer score.

**Rationale:**
- Structural checks can verify defined conditions consistently.
- Reviewer scoring provides a separate assessment of the generated analysis.
- The two results communicate different aspects of quality.

**Current structural checks include:**
- Requirements extraction.
- Architecture presence.
- Risk identification.
- Reviewer decision presence.
- Workflow status and reviewer decision consistency.
- Source requirement traceability.
- Absence of unsupported requirement IDs.

**Trade-offs and limitations:**
- Passing structural checks does not prove semantic correctness.
- A 100% structural score does not mean the reviewer approved the analysis.
- Evaluation coverage is limited to the implemented checks.
- Expert review remains necessary.

## 13. Local artifact and configuration hygiene

**Decision:** Keep local configuration, sensitive documents, generated artifacts, logs, and backups under controlled handling rather than treating them as ordinary source files.

**Rationale:**
- Reduces the risk of accidentally publishing sensitive procurement data.
- Separates application source code from machine-specific artifacts.
- Encourages deliberate review of files before repository publication.

**Trade-offs and limitations:**
- Git ignore rules alone are not a complete data-protection strategy.
- Previously tracked files may remain tracked even after ignore rules change.
- Backups and generated reports need a separate retention and access-control strategy.
- Repository status must be reviewed before committing or sharing the project.

## 14. Human oversight and prototype scope

**Decision:** Treat RFPILOT AI as a decision-support prototype, not an autonomous procurement decision system.

**Rationale:**
- Procurement interpretation can have legal and commercial consequences.
- Model-generated requirements, architecture, risks, and recommendations require validation.
- Accountable people must retain responsibility for approval and final decisions.

**Human review remains necessary for:**
- Requirements interpretation and completeness.
- Legal and contractual obligations.
- Security and privacy decisions.
- Architecture feasibility and approval.
- Risk acceptance and mitigation.
- Final bid/no-bid decisions.

**Production boundary:**

A production deployment would require additional validation and engineering, including appropriate identity and access management, security controls, data-retention policies, monitoring, deployment automation, and independent quality assessment.
