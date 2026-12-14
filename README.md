# RFPILOT AI

### Evidence-Grounded, Multi-Agent RFP Analysis

RFPILOT AI is a local-first prototype that analyzes Requests for Proposal (RFPs), tenders, solicitations, and statements of work through a structured multi-agent workflow.

The application helps organize source requirements, propose a solution architecture, identify risks, and review the resulting analysis. It is designed as an AI engineering demonstration and decision-support tool. Its outputs require human validation.

## Core capabilities

- PDF and TXT document ingestion.
- Page-aware PDF text extraction and document chunking.
- Preliminary document classification before full analysis.
- Requirements extraction and source-evidence validation.
- Proposed solution architecture with requirement traceability.
- Risk analysis with evidence validation.
- Independent critic/reviewer stage.
- Bounded revision workflow.
- Structured agent outputs with Pydantic validation.
- Multi-document workspace and portfolio interface.
- Deterministic structural evaluation.
- LLM-call and workflow observability.
- English and French interface labels.

## Architecture

The main analysis workflow is orchestrated with LangGraph.

1. **Requirements Analyst** — extracts candidate requirements and validates them against the original source.
2. **Solution Architect** — proposes architecture components and maps them to validated requirements.
3. **Risk Analyst** — identifies risks using the original RFP and validated solution artifacts.
4. **Critic / Reviewer** — evaluates the analysis, identifies issues, and determines whether it meets the review criteria.

The reviewer approval policy is score-based: a score of **80/100 or higher** is marked `approved` and does not trigger a revision cycle. Scores below 80 remain `needs_revision`. Reviewer findings remain visible; approval does not mean every finding has been remediated.

A preliminary document-classification gate is used to prevent clearly unrelated documents from entering the full analysis workflow. Ambiguous documents may require further review.

## Technology

- Python 3.12
- Streamlit
- LangGraph
- LangChain
- Ollama
- Pydantic
- pypdf
- pandas
- pytest

## Prerequisites

1. Python 3.12 recommended.
2. Ollama installed and running locally.
3. The configured Ollama model downloaded.
4. A terminal with access to the project directory.

Default model configuration:

| Setting | Default |
|---|---|
| LLM provider | Local Ollama |
| Ollama endpoint | `http://localhost:11434` |
| Chat model | `llama3.2:3b` |
| Temperature | `0` |
| Maximum generated tokens | `4096` |
| Context window | `8192` |

Download the default model:

```bash
ollama pull llama3.2:3b
```

## Installation

Clone the repository and enter the project directory:

```bash
git clone <YOUR_REPOSITORY_URL>
cd ey-rfp-agent
```

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The repository also contains `requirements-lock.txt` as a resolved dependency snapshot. Review and validate it before treating it as a reproducible production dependency lock.

## Configuration

Create a local `.env` file in the project root if you need to override defaults:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
LLM_TEMPERATURE=0
LLM_MAX_TOKENS=4096
OLLAMA_NUM_CTX=8192
```

Use the variable names supported by the current application configuration. Never commit `.env` files or credentials.

## Run the application

Start Ollama in a separate terminal if it is not already running:

```bash
ollama serve
```

Start the Streamlit application from the project root:

```bash
./.venv/bin/python -m streamlit run streamlit_app.py --server.port 8502
```

Open the local URL printed by Streamlit, normally:

`http://localhost:8502`

The interface provides workspace, portfolio, agent, reporting, and system views.

## Run tests

Run the complete test suite with:

```bash
./.venv/bin/python -m pytest -q
```

The latest verified full test-suite run recorded **220 passed, 1 skipped**. This was the full collected suite result following the 80-point approval-policy update. Re-run the complete suite after subsequent changes before relying on this count.

## Command-line analysis

The standalone analysis entry point currently reads:

`inputs/sample_rfp.txt`

Run it from the repository root:

```bash
./.venv/bin/python -m src.run_analysis
```

The analysis workflow writes JSON artifacts under `outputs/`, including analysis, evaluation, and observability information.

## Evaluation methodology

The evaluation component performs deterministic structural and consistency checks. The current checks include:

- Requirements were extracted.
- Architecture components are present.
- Risks were identified.
- A reviewer decision and score are present.
- Workflow status agrees with the reviewer decision.
- Extracted requirement IDs are traceable to source requirement IDs.
- Unsupported or phantom requirement IDs are absent.

The structural evaluation is distinct from the critic/reviewer score. Passing structural checks does not establish semantic correctness, completeness, regulatory compliance, or reviewer approval.

## Historical demonstration result (superseded)

An earlier analysis artifact inspected during the documentation audit recorded the following historical result:

| Metric | Recorded result |
|---|---:|
| Final workflow status under the updated 80-point policy | `approved` |
| Revision attempts | 2 |
| Original AI reviewer decision | `needs_revision` (`reviewer_approved: false`) |
| Updated administrative policy classification | Approved (80/100 threshold) |
| Reviewer score | 80/100 |
| Structural evaluation | 100% |
| Structural checks passed | 7 of 7 |
| LLM calls | 11 |
| Successful LLM calls | 11 |
| Failed LLM calls | 0 |
| Input tokens | 40,908 |
| Output tokens | 9,574 |
| Workflow latency | Approximately 10.37 minutes |
| Local API cost | USD 0.00 |

These are results from one recorded local run, not guaranteed performance benchmarks.

The 100% structural score is separate from the reviewer score. The original AI reviewer decision remains `needs_revision` with `reviewer_approved: false`. The updated administrative policy classifies the unchanged score of **80/100** as **Approved** because it meets the 80-point threshold. This policy reclassification does not rewrite the original reviewer decision or mean that its eight recorded findings have been remediated.

## Observability

The application records operational information such as:

- LLM call counts and success/failure outcomes.
- Individual LLM-call latency.
- Total workflow latency.
- Input and output token counts when model metadata is available.
- A local API cost estimate.

The recorded local Ollama API cost is USD 0.00 because no hosted per-token API charge is incurred by that local inference path. This excludes hardware, electricity, and other operating costs.

These metrics are useful for prototype-level diagnosis. They are not a substitute for production monitoring or distributed tracing.

## Document support and limitations

- Supported input formats: PDF and TXT.
- The Streamlit upload interface currently enforces a 20 MB file-size limit.
- Encrypted PDFs requiring a password are not assumed to be supported.
- Scanned PDFs without extractable text require OCR; OCR capability is not established by this documentation.
- Preliminary document classification is heuristic and may require human review.
- Model-generated content may be incomplete, inaccurate, or unsupported.
- The bounded workflow may finish without reviewer approval.

## Data and privacy

The default configuration uses local Ollama inference. Local execution does not, by itself, establish security, privacy, or regulatory compliance.

Uploaded documents, generated reports, logs, and local configuration may contain sensitive information. Restrict filesystem access, protect credentials, review data-retention practices, and inspect external integrations before processing confidential procurement material.

## Project status

RFPILOT AI is a prototype and demonstration project, not a certified procurement decision system.

Human review remains necessary for requirements interpretation, legal obligations, security decisions, architecture approval, risk acceptance, and final bid/no-bid decisions.

See [DECISIONS.md](DECISIONS.md) for engineering decisions and [ASSUMPTIONS.md](ASSUMPTIONS.md) for assumptions, constraints, and known limitations.


---

## Latest Project Updates

<!-- RFPILOT-LATEST-UPDATES -->

### AI Review and Evaluation

RFPilot includes a structured AI review workflow designed to assess
solution proposals against the requirements and evidence supplied in an RFP.

- Structured review findings with source references and evidence excerpts.
- Finding categories covering requirements coverage, evidence traceability,
  architecture quality, risk analysis, internal consistency, and assumptions.
- Two distinct corrective approaches for each structured finding.
- Evidence reconciliation against supplied requirements, architecture
  components, and risks.
- Review scoring and approval decisions calculated by Python guardrails.
- Reviewer feedback incorporated into subsequent review iterations.
- Protection against unsupported findings and unverified evidence.

### Architecture and Risk Analysis

The workflow separates requirements analysis, solution architecture,
risk analysis, and independent review.

The reviewer evaluates the supplied source material rather than treating
proposed capabilities as completed implementation evidence.

### Bilingual Dashboard

The Streamlit dashboard supports:

- English interface.
- French interface.
- RFP document upload and assessment workflows.
- Multi-RFP processing and review.
- Assessment status and evaluation results.

### Latest AI Reviewer Result

The latest recorded AI reviewer assessment (December 13, 2026) is:

- **AI reviewer score: 80/100**
- **Administrative policy classification: Approved** (80/100 threshold met)
- **Original AI reviewer decision: `needs_revision`** (`reviewer_approved: false`)
- **Approval threshold: 80/100**

This is the solution review score, not the automated test-suite result. Reviewer issues remain visible and must not be mistaken for completed remediation.

### Quality Assurance

The latest verified full test-suite result before this documentation-only update was:

- **220 passed**
- **1 skipped** (optional live Ollama integration test)

These results describe that validation run, not a guarantee about future changes. Re-run the suite after subsequent code changes.

### Project Repository

Source code, tests, prompts, and project documentation are maintained in
the GitHub repository:

https://github.com/charlesishimwe/ey-rfp-agent

## Current verified assessment status

- AI reviewer score: **80/100**.
- Original AI reviewer decision: **Needs Revision** (`needs_revision`).
- Original reviewer approval flag: **false** (`reviewer_approved: false`).
- Updated administrative policy classification: **Approved**, because the score meets the 80/100 threshold.
- Structural evaluation: **100% (7/7 checks)**. This measures structural checks and does not establish semantic correctness or override the original reviewer decision.
- Latest verified automated test suite: **220 passed, 1 skipped**. The skipped test is the optional live Ollama integration test.
- The administrative policy classification does not change the original reviewer fields or establish that the eight recorded findings have been remediated.
