# RFPILOT AI — Assumptions and Constraints

This document records the assumptions, operating conditions, and limitations relevant to RFPILOT AI.

It distinguishes current implementation behavior from capabilities that require additional validation. An assumption is not a guarantee that a capability is complete, accurate, secure, or production-ready.

## 1. Runtime assumptions

1. Python 3.12 is the recommended runtime for the current project environment.
2. Ollama is installed and reachable at `http://localhost:11434`, unless the endpoint is overridden through configuration.
3. The default configured chat model is `llama3.2:3b`.
4. The current default model settings include temperature `0`, maximum generated tokens `4096`, and context window `8192`.
5. The application is primarily designed for local development and demonstration.
6. Streamlit is launched from the repository root.
7. The local machine has sufficient memory, processing capacity, and disk space for the selected model and documents.
8. Dependency versions and runtime behavior may differ across machines and environments.

## 2. Document input assumptions

1. The primary input is an RFP, tender, solicitation, procurement request, or statement of work.
2. PDF and TXT are the currently documented supported input formats.
3. The Streamlit upload interface enforces a 20 MB file-size limit.
4. PDFs are expected to contain machine-readable text for reliable text extraction.
5. Scanned-image PDFs may require OCR; OCR support is not assumed to be implemented.
6. Original PDF page associations are preserved during page-aware text extraction.
7. Encrypted, password-protected, malformed, or unusually structured PDFs may fail or require separate handling.
8. The preliminary document-classification mechanism is heuristic. It is a safeguard, not a definitive legal or procurement classification.
9. Ambiguous documents may require human inspection before analysis.
10. Text extraction quality depends on the source document's layout, encoding, and structure.

## 3. AI analysis assumptions

1. Model-generated requirements, architecture proposals, risks, recommendations, and review findings can be incomplete, inaccurate, or unsupported.
2. Extracted requirements must be checked against the original RFP source.
3. Requirement identifiers should correspond to evidence in the source document.
4. Architecture traceability should reference validated requirements.
5. Risk evidence should be grounded in the original source and available validated solution artifacts.
6. Reviewer feedback is not treated as original RFP evidence.
7. Pydantic validation checks output structure and field constraints; it does not prove factual correctness.
8. The model may misunderstand ambiguous language, technical terminology, contractual obligations, or implicit requirements.
9. The quality of results depends on source-document quality, model capability, prompt design, and available context.
10. Human review remains necessary before relying on generated analysis.

## 4. Workflow and review assumptions

1. The analysis follows the configured multi-agent workflow: Requirements Analyst, Solution Architect, Risk Analyst, and Critic / Reviewer.
2. Downstream agents depend on information produced by earlier stages.
3. Reviewer feedback can trigger a bounded revision process.
4. The workflow supports up to two revision attempts.
5. The workflow may finish with `needs_revision`.
6. Reviewer approval is an automated model-driven outcome, not a guarantee of proposal quality or procurement compliance.
7. A reviewer score should be interpreted in the context of its scoring criteria and supplied evidence.
8. A rejected analysis must not be presented as approved merely because structural checks passed.

## 5. Evaluation assumptions

1. Automated evaluation checks defined structural and consistency conditions.
2. Evaluation results depend on the implemented evaluation contract and current application version.
3. Structural checks may verify requirement extraction, architecture presence, risk identification, reviewer decision presence, status consistency, source traceability, and unsupported requirement identifiers.
4. Structural evaluation is separate from the model-driven reviewer score.
5. A 100% structural score means that all applicable implemented checks passed; it does not establish semantic correctness.
6. Passing automated checks does not prove that all RFP requirements have been understood or satisfied.
7. Evaluation coverage is limited to the checks that are explicitly implemented.
8. Missing or unsupported evidence should remain visible rather than being silently invented.
9. Independent expert review is required to assess actual procurement suitability.

## 6. Observability and cost assumptions

1. The default inference path uses local Ollama.
2. LLM call counts and success/failure outcomes are recorded by the observability implementation.
3. Latency metrics describe observed execution time and may vary with hardware and workload.
4. Input and output token counts are recorded when the model runtime provides usable metadata.
5. Token counts may be unavailable or incomplete for some calls.
6. A local API cost estimate of USD 0.00 represents the absence of a hosted per-token API charge for the local inference path.
7. The estimate excludes hardware, electricity, maintenance, storage, and other operating expenses.
8. Prototype observability does not constitute a complete production monitoring or distributed tracing system.
9. Logs and observability artifacts may contain sensitive operational or document-related information.

## 7. Security and privacy assumptions

1. Local inference is the default configuration.
2. Local execution does not automatically ensure confidentiality, regulatory compliance, or protection against unauthorized access.
3. Uploaded documents, generated reports, logs, and environment files may contain sensitive information.
4. Users are responsible for protecting local files and restricting access to sensitive artifacts.
5. Secrets and credentials must not be committed to version control.
6. Git ignore rules reduce accidental inclusion of files but do not replace a security review.
7. External integrations and data flows must be reviewed before confidential documents are processed.
8. Production use requires appropriate authentication, authorization, encryption, retention controls, monitoring, and security assessment.

## 8. Known limitations and production validation

The following capabilities should be treated as requiring additional validation or engineering before production use:

- OCR and reliable processing of scanned documents.
- Additional document formats, including DOCX.
- Robust semantic document classification beyond heuristic signals.
- Large-document performance, context management, and memory limits.
- Authentication and role-based access control.
- Multi-user concurrency and durable background job orchestration.
- Formal security, privacy, and regulatory assessment.
- Independent expert validation of requirements, architecture, and risk analysis.
- Production-grade monitoring, alerting, and audit trails.
- Reproducible dependency locking and deployment automation.
- Backup, recovery, and data-retention procedures.
- Operational controls for handling confidential procurement information.

## 9. Demonstration result interpretation

**Historical-result clarification (updated 2026-12-13):** The 53/100 result listed below is an earlier execution and is distinct from the later recorded 80/100 run. For the 80/100 run, the original AI reviewer decision remains `needs_revision` with `reviewer_approved: false`. A separate administrative policy classifies scores of 80/100 or higher as `approved`. That policy classification does not rewrite the original reviewer decision or mean that the eight recorded findings have been remediated. It is not independent expert validation or production certification.

A recorded analysis result is an observation from one execution, not a permanent performance guarantee.

The documented run inspected during the submission audit recorded:

- Workflow status: `needs_revision`.
- Reviewer approval: `false`.
- Reviewer score: `53`.
- Revision attempts: `2`.
- Structural evaluation: `100%`, with 7 of 7 applicable checks passed.

These results must be interpreted separately. The structural evaluation passing does not override the reviewer decision. The recorded workflow was not approved.

## 10. Final responsibility boundary

RFPILOT AI is an AI engineering prototype and decision-support tool.

Users remain responsible for validating generated requirements, architecture proposals, risks, assumptions, legal interpretations, security implications, and final procurement decisions.

The application must not be treated as an autonomous authority for bid/no-bid decisions, contractual commitments, compliance certification, or production architecture approval.

## Current verified assessment status

- AI reviewer score: **80/100**.
- Original AI reviewer decision: **Needs Revision** (`needs_revision`).
- Original reviewer approval flag: **false** (`reviewer_approved: false`).
- Updated administrative policy classification: **Approved**, because the score meets the 80/100 threshold.
- Structural evaluation: **100% (7/7 checks)**. This measures structural checks and does not establish semantic correctness or override the original reviewer decision.
- Latest verified automated test suite: **220 passed, 1 skipped**. The skipped test is the optional live Ollama integration test.
- The administrative policy classification does not change the original reviewer fields or establish that the eight recorded findings have been remediated.
