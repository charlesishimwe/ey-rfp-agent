# RFPILOT AI

### Evidence-Grounded Multi-Agent RFP Analysis

**Analyze procurement requirements. Design solution architectures. Identify risks. Validate evidence.**

RFPILOT AI is an AI-powered, multi-agent application for analyzing Requests for Proposal (RFPs), public tenders, solicitations and statements of work.

Built with Python, LangGraph and Streamlit, the application organizes complex procurement documents into a structured analysis workflow. Specialized agents extract requirements, propose solution architectures, identify risks and independently review the resulting analysis.

The project demonstrates practical AI engineering principles, including evidence traceability, structured outputs, workflow orchestration, evaluation guardrails and human oversight.

> **Project type:** AI engineering prototype and decision-support demonstration. AI-generated outputs require human validation and must not be treated as final procurement, legal, security or architectural decisions.

---

## Live Application

**[Launch RFPilot AI](https://ey-rfp-agent-ahgbbsccsh4gktt7tcfsdn.streamlit.app/)**

The application is deployed on Streamlit Community Cloud and can be accessed directly through a web browser.

**[View the source code on GitHub](https://github.com/charlesishimwe/ey-rfp-agent)**

---

## Table of Contents

- [Overview](#overview)
- [Key Capabilities](#key-capabilities)
- [Agent Architecture](#agent-architecture)
- [Technology Stack](#technology-stack)
- [Application Workflow](#application-workflow)
- [Evaluation and Quality Assurance](#evaluation-and-quality-assurance)
- [Latest Verified Assessment](#latest-verified-assessment)
- [Historical Demonstration Results](#historical-demonstration-results)
- [Observability](#observability)
- [Live Application and Local Development](#live-application-and-local-development)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application Locally](#running-the-application-locally)
- [Running Tests](#running-tests)
- [Command-Line Analysis](#command-line-analysis)
- [Supported Documents and Limitations](#supported-documents-and-limitations)
- [Data Privacy and Security](#data-privacy-and-security)
- [Project Structure](#project-structure)
- [Engineering Decisions and Assumptions](#engineering-decisions-and-assumptions)
- [Project Status](#project-status)

---

## Overview

Organizations responding to complex procurement opportunities must interpret extensive documentation, identify mandatory requirements, assess technical feasibility and understand delivery risks.

RFPILOT AI demonstrates how a structured multi-agent workflow can support this process.

Rather than relying on one general-purpose AI response, the application separates the analysis into specialized stages. Each stage has a defined responsibility and produces structured information for subsequent validation and review.

The system is designed around five principles:

1. **Evidence first:** requirements and analysis findings should remain traceable to the supplied source material.
2. **Structured reasoning:** specialized agents perform distinct analytical responsibilities.
3. **Traceability:** architecture components and identified risks are connected to relevant requirements.
4. **Independent review:** a critic/reviewer evaluates the resulting analysis.
5. **Human oversight:** AI-generated recommendations remain subject to expert validation.

## Key Capabilities

| Capability | Description |
|---|---|
| Document ingestion | Upload PDF and TXT procurement documents. |
| Document classification | Perform a preliminary classification before full analysis. |
| Requirements extraction | Identify functional and non-functional requirements from source documents. |
| Evidence validation | Check extracted requirements against the original source. |
| Solution architecture | Propose architecture components and map them to validated requirements. |
| Risk analysis | Identify potential technical, operational and implementation risks. |
| Independent review | Evaluate the analysis and identify quality issues. |
| Bounded revision | Support controlled revision and subsequent review. |
| Structured outputs | Use Pydantic validation for structured agent responses. |
| Multi-document workspace | Organize multiple RFP analyses through a portfolio interface. |
| Evaluation guardrails | Perform deterministic structural and consistency checks. |
| Observability | Record workflow execution and model usage information. |
| Bilingual interface | Provide English and French interface labels. |

## Agent Architecture

The primary analysis workflow is orchestrated using LangGraph.

### Specialized agents

**1. Requirements Analyst**

- Extracts candidate functional and non-functional requirements.
- Identifies requirement identifiers and associated source information.
- Validates extracted requirements against the original procurement document.

**2. Solution Architect**

- Proposes a technical solution architecture.
- Maps architecture components to validated requirements.
- Identifies implementation considerations, assumptions and design dependencies.

**3. Risk Analyst**

- Identifies potential technical and operational risks.
- Evaluates risks using the original RFP and validated analysis artifacts.
- Connects risk findings to relevant requirements and solution decisions.

**4. Critic / Reviewer**

- Independently evaluates the resulting analysis.
- Reviews requirements coverage, evidence traceability, architecture quality, risk analysis and internal consistency.
- Produces structured findings and a reviewer score.
- Determines whether the analysis meets the configured review policy.

### Review and approval policy

The current administrative approval policy uses an 80/100 score threshold:

- Scores of 80/100 or higher are classified as `approved`.
- Scores below 80/100 are classified as `needs_revision`.

Reviewer findings remain visible regardless of the administrative classification.

**An approved classification does not mean every recorded finding has been remediated.** The original reviewer output is preserved as evidence and is not silently rewritten by the administrative policy.

### Preliminary document-classification gate

Before full analysis, a preliminary classification stage helps prevent clearly unrelated documents from entering the complete workflow.

Ambiguous documents may require human review.

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Programming language | Python 3.12 | Application and workflow implementation |
| User interface | Streamlit | Interactive application and dashboard |
| Agent orchestration | LangGraph | Stateful multi-agent workflow |
| LLM integration | LangChain | Model integration and orchestration |
| Local inference | Ollama | Local language-model execution |
| Default chat model | `llama3.2:3b` | Local analysis and generation |
| Data validation | Pydantic | Structured output validation |
| PDF processing | pypdf | PDF text extraction |
| Data processing | pandas | Data organization and reporting |
| Automated testing | pytest | Application and workflow validation |

The default development configuration uses local Ollama inference rather than requiring a paid hosted language-model API.

---

## Application Workflow

The analysis process follows a structured sequence:

1. **Document intake:** Upload a procurement document.
2. **Preliminary classification:** Assess whether the document is suitable for the analysis workflow.
3. **Requirements analysis:** Extract and validate source requirements.
4. **Architecture design:** Propose solution components and requirement mappings.
5. **Risk assessment:** Identify relevant risks and supporting evidence.
6. **Independent review:** Evaluate the completed analysis.
7. **Revision and evaluation:** Apply the bounded review process and evaluate the resulting artifacts.
8. **Reporting:** Present analysis results, evaluation information and observability data.

The workflow is designed to preserve traceability between source requirements and downstream analysis artifacts.

---

## Evaluation and Quality Assurance

RFPILOT AI separates deterministic structural evaluation from AI reviewer assessment.

### Structural evaluation

The evaluation component performs deterministic checks, including:

- Requirements have been extracted.
- Architecture components are present.
- Risks have been identified.
- A reviewer decision and score are available.
- Workflow status is consistent with the applicable reviewer policy.
- Extracted requirement identifiers are traceable to source requirement identifiers.
- Unsupported or phantom requirement identifiers are absent.

A structural evaluation score measures the results of these checks. It does not establish semantic correctness, completeness, regulatory compliance or expert approval.

### AI reviewer assessment

The independent reviewer evaluates the quality of the analysis and produces structured findings.

The reviewer score is distinct from the automated test-suite result and the structural evaluation score.

### Automated testing

The latest verified full test-suite execution recorded:

| Result | Count |
|---|---:|
| Passed | 220 |
| Skipped | 1 |
| Total | 221 |

The skipped test is the optional live Ollama integration test.

These figures describe a verified test execution, not a guarantee that subsequent code changes will pass. Re-run the complete suite after making changes.

---

## Latest Verified Assessment

The latest recorded reviewer assessment and the current administrative policy classification are presented separately to preserve the original evidence.

| Assessment item | Result |
|---|---|
| AI reviewer score | **80/100** |
| Current administrative decision | **APPROVED** |
| Administrative approval threshold | 80/100 |
| Current administrative reviewer status | `approved` |
| Original AI reviewer decision | `needs_revision` |
| Original reviewer approval flag | `reviewer_approved: false` |
| Structural evaluation | 100% (7/7 checks) |
| Latest verified automated tests | 220 passed, 1 skipped |

**Interpretation**

The recorded reviewer score of 80/100 meets the current administrative approval threshold. Consequently, the administrative policy classifies the assessment as approved and does not trigger another revision cycle under that policy.

The original AI reviewer output remains `needs_revision`, with `reviewer_approved: false`. This original result has not been rewritten.

The administrative reclassification does not establish that the eight recorded reviewer findings have been remediated.

---

## Historical Demonstration Results

An earlier recorded local analysis produced the following results:

| Metric | Recorded result |
|---|---:|
| Final workflow status under the updated 80-point policy | `approved` |
| Revision attempts | 2 |
| Original AI reviewer decision | `needs_revision` |
| Original reviewer approval flag | `false` |
| Updated administrative classification | Approved |
| Reviewer score | 80/100 |
| Structural evaluation | 100% |
| Structural checks passed | 7/7 |
| Total LLM calls | 11 |
| Successful LLM calls | 11 |
| Failed LLM calls | 0 |
| Input tokens | 40,908 |
| Output tokens | 9,574 |
| Workflow latency | Approximately 10.37 minutes |
| Local API cost | USD 0.00 |

These measurements come from one recorded local execution. They are demonstration results, not production performance benchmarks or service-level guarantees.

The local API cost of USD 0.00 reflects the use of local Ollama inference without a hosted per-token API charge. It does not include hardware, electricity or other operating costs.

---

## Observability

The application records operational information to support workflow diagnosis and evaluation.

Available observability information includes:

- Total LLM call counts.
- Successful and failed model calls.
- Individual model-call latency.
- Overall workflow execution time.
- Input and output token counts when model metadata is available.
- Local API cost estimates.

These metrics provide prototype-level operational visibility. They are not a substitute for production-grade monitoring, distributed tracing or service-level observability.

---

## Live Application and Local Development

### Hosted application

The public demonstration is available here:

**[Open RFPilot AI — Streamlit Community Cloud](https://ey-rfp-agent-ahgbbsccsh4gktt7tcfsdn.streamlit.app/)**

The hosted application can be opened directly in a browser. Local installation is not required to access the public demonstration.

### Local development

Local execution is available for developers who want to inspect the implementation, run tests or experiment with the local inference configuration.

The default local configuration uses Ollama.

---

## Installation

### Prerequisites

- Python 3.12 recommended.
- Git.
- Ollama installed and running locally.
- The configured Ollama model downloaded.
- A terminal with access to the project directory.

### 1. Clone the repository

```bash
git clone https://github.com/charlesishimwe/ey-rfp-agent.git
cd ey-rfp-agent
```

### 2. Create a virtual environment

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The repository also contains `requirements-lock.txt` as a resolved dependency snapshot. Review and validate it before treating it as a reproducible production dependency lock.

### 4. Download the default model

```bash
ollama pull llama3.2:3b
```

---

## Configuration

The application uses a local Ollama configuration by default.

Create a `.env` file in the project root if you need to override the defaults:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
LLM_TEMPERATURE=0
LLM_MAX_TOKENS=4096
OLLAMA_NUM_CTX=8192
```

Use only environment variable names supported by the current application configuration.

Do not commit `.env` files, credentials or sensitive configuration to GitHub.

---

## Running the Application Locally

### 1. Start Ollama

If Ollama is not already running, open a separate terminal:

```bash
ollama serve
```

### 2. Start Streamlit

From the project root:

```bash
./.venv/bin/python -m streamlit run streamlit_app.py --server.port 8502
```

Open the local address printed by Streamlit, normally:

```text
http://localhost:8502
```

This address is for local development only. The public application is hosted at the Streamlit Community Cloud URL listed above.

---

## Running Tests

Execute the complete test suite from the project root:

```bash
./.venv/bin/python -m pytest -q
```

The latest previously verified full test-suite result was:

```text
220 passed, 1 skipped
```

The skipped test is the optional live Ollama integration test.

Run the suite again after subsequent code changes to establish the current validation result.

---

## Command-Line Analysis

The standalone analysis entry point currently uses:

```text
inputs/sample_rfp.txt
```

Run the analysis from the repository root:

```bash
./.venv/bin/python -m src.run_analysis
```

The workflow writes JSON artifacts under `outputs/`, including analysis, evaluation and observability information.

---

## Supported Documents and Limitations

### Supported input formats

| Format | Support |
|---|---|
| PDF | Supported |
| TXT | Supported |

The Streamlit upload interface currently enforces a 20 MB file-size limit.

### Known limitations

- Encrypted PDFs requiring passwords are not assumed to be supported.
- Scanned PDFs without extractable text require OCR; OCR capability is not established by this documentation.
- Preliminary document classification is heuristic and may require human review.
- Model-generated content can be incomplete, inaccurate or unsupported.
- A bounded workflow may finish without reviewer approval.
- Structural evaluation does not establish the correctness of every AI-generated statement.
- Local inference does not automatically provide production-grade privacy, security or compliance guarantees.

---

## Data Privacy and Security

The default development configuration uses local Ollama inference.

Local execution can reduce reliance on external model APIs, but it does not independently establish that a deployment is secure, private or compliant with applicable regulations.

Uploaded procurement documents, generated reports, application logs and local configuration files may contain sensitive business information.

Before processing confidential material:

- Restrict access to the application and its local files.
- Protect credentials and environment variables.
- Review document storage and retention practices.
- Inspect external integrations and data flows.
- Apply appropriate organizational security and privacy controls.
- Ensure that human reviewers validate sensitive outputs before operational use.

Do not upload confidential procurement information to a demonstration environment unless you have confirmed that its data-handling arrangements meet your organization's requirements.

---

## Project Structure

The principal repository components are organized as follows:

```text
ey-rfp-agent/
│
├── .streamlit/          # Streamlit configuration
├── assets/              # Application assets
├── backups/             # Project backups
├── data/                # Project data and registries
├── inputs/              # Sample RFP inputs
├── logs/                # Application and workflow logs
├── outputs/             # Analysis and evaluation artifacts
├── prompts/             # Agent prompts
├── src/                 # Core analysis and workflow modules
├── tests/               # Automated tests
│
├── streamlit_app.py     # Streamlit application entry point
├── requirements.txt     # Application dependencies
├── requirements-lock.txt
├── .env.example         # Example environment configuration
├── ASSUMPTIONS.md       # Assumptions and constraints
├── DECISIONS.md         # Engineering decisions
├── README.md            # Project documentation
└── pytest.ini            # Pytest configuration
```

---

## Engineering Decisions and Assumptions

The project emphasizes explicit engineering decisions and transparent assumptions.

Supporting documentation:

- **[DECISIONS.md](DECISIONS.md)** — documents key technical and architectural decisions.
- **[ASSUMPTIONS.md](ASSUMPTIONS.md)** — records assumptions, constraints and known limitations.

These documents complement the implementation and help reviewers understand the reasoning behind the system design.

---

## Project Status

**RFPILOT AI is an actively developed AI engineering prototype and demonstration project.**

The implementation demonstrates:

- Multi-agent orchestration with LangGraph.
- Structured AI outputs and validation.
- Evidence-oriented requirements analysis.
- Requirement-to-architecture traceability.
- Risk identification and independent review.
- Bounded revision and evaluation workflows.
- Bilingual Streamlit interface.
- Multi-RFP dashboard capabilities.
- Automated testing and workflow observability.

The application is not a certified procurement decision system or a production-ready enterprise platform.

Human review remains essential for:

- Requirements interpretation.
- Legal and regulatory obligations.
- Security decisions.
- Architecture approval.
- Risk acceptance.
- Final bid/no-bid decisions.
- Approval of any response submitted to a procurement authority.

---

**RFPILOT AI**  
*Evidence-grounded analysis. Structured intelligence. Human-led decisions.*

[Live Application](https://ey-rfp-agent-ahgbbsccsh4gktt7tcfsdn.streamlit.app/) · [GitHub Repository](https://github.com/charlesishimwe/ey-rfp-agent)
