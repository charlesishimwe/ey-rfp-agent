import json
import re
from pathlib import Path
from datetime import datetime
from typing import TypeVar, get_args, get_origin

from pydantic import BaseModel, ValidationError

from src.llm_service import generate_response

T = TypeVar("T", bound=BaseModel)
PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"


def _write_agent_trace(trace_dir: Path | None, filename: str, content: str) -> None:
    """Write local critic diagnostics without interrupting agent execution."""
    if trace_dir is None:
        return
    try:
        trace_dir.mkdir(parents=True, exist_ok=True)
        (trace_dir / filename).write_text(content, encoding="utf-8")
    except OSError as exc:
        print(f"  Warning: could not write critic diagnostic {filename}: {exc}")


def load_prompt(filename: str) -> str:
    path = PROMPT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def _extract_json(response: str) -> dict:
    if not response or not response.strip():
        raise ValueError("The LLM returned an empty response.")

    cleaned = response.strip()
    cleaned = re.sub(
        r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE
    )
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("The LLM did not return a JSON object.")
        try:
            data = json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"The LLM returned incomplete or malformed JSON: {exc}"
            ) from exc

    if not isinstance(data, dict):
        raise ValueError("The LLM response must be a JSON object.")

    return data


def _first(data: dict, *keys, default=None):
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return default


def _normalise_requirements(data: dict) -> dict:
    """Normalize common local-model variations to RequirementsOutput."""

    result = dict(data)

    result["project_name"] = _first(
        result, "project_name", "project", "project_title",
        "title", default="RFP project"
    )

    result["objective"] = _first(
        result, "objective", "project_objective", "goal",
        "purpose", default="Objective not explicitly stated in the extracted response."
    )

    raw_requirements = _first(
        result, "requirements", "extracted_requirements",
        "items", default=[]
    )

    if not isinstance(raw_requirements, list):
        raw_requirements = []

    normalized = []

    category_map = {
        "functional": "functional",
        "function": "functional",
        "non-functional": "non_functional",
        "non functional": "non_functional",
        "non_functional": "non_functional",
        "nonfunctional": "non_functional",
        "technical": "technical",
        "technology": "technical",
        "business": "business",
        "deliverables": "business",
        "business requirement": "business",
    }

    priority_map = {
        "high": "high",
        "critical": "high",
        "mandatory": "high",
        "must": "high",
        "medium": "medium",
        "moderate": "medium",
        "should": "medium",
        "low": "low",
        "optional": "low",
        "could": "low",
    }

    for index, item in enumerate(raw_requirements, start=1):
        if not isinstance(item, dict):
            continue

        item = dict(item)

        evidence_value = _first(
            item, "evidence", "source_evidence", "citation", default=""
        )

        evidence_page = None

        if isinstance(evidence_value, dict):
            evidence_page = _first(
                evidence_value, "page", "source_page", "page_number"
            )
            evidence_text = _first(
                evidence_value, "text", "quote", "content", default=""
            )
        else:
            evidence_text = str(evidence_value or "")

        page_value = _first(
            item, "source_page", "page", "page_number",
            default=evidence_page if evidence_page is not None else 1
        )

        try:
            page_number = int(page_value)
        except (TypeError, ValueError):
            page_number = 1

        raw_category = str(
            _first(item, "category", "type", default="technical")
        ).strip().lower().replace("_", " ")

        category = category_map.get(
            raw_category,
            "business" if "deliver" in raw_category else "technical"
        )

        raw_priority = str(
            _first(item, "priority", "importance", "urgency", default="medium")
        ).strip().lower()

        priority = priority_map.get(raw_priority, "medium")

        requirement_id = _first(
            item, "requirement_id", "id", "req_id",
            default=f"REQ-{index:03d}"
        )

        description = _first(
            item, "description", "requirement", "statement",
            "text", default=""
        )

        normalized.append({
            "requirement_id": str(requirement_id),
            "category": category,
            "description": str(description),
            "priority": priority,
            "evidence": str(evidence_text),
            "source_page": page_number,
        })

    result["requirements"] = normalized

    assumptions = _first(
        result, "assumptions", "assumption", default=[]
    )

    if not isinstance(assumptions, list):
        assumptions = [assumptions] if assumptions is not None else []

    def assumption_to_text(value):
        if value is None:
            return ""

        if isinstance(value, str):
            return value.strip()

        if isinstance(value, (int, float, bool)):
            return str(value)

        if isinstance(value, list):
            parts = [assumption_to_text(item) for item in value]
            return "; ".join(part for part in parts if part)

        if isinstance(value, dict):
            # Extract the actual assumption wording first.
            for key in (
                "description", "text", "statement",
                "assumption", "content", "rationale", "value"
            ):
                if key in value:
                    extracted = assumption_to_text(value[key])
                    if extracted:
                        return extracted

            # Fallback: preserve meaningful information, excluding metadata.
            ignored = {
                "id", "assumption_id", "type",
                "source_page", "page", "page_number"
            }

            parts = []
            for key, item in value.items():
                if key.lower() not in ignored and not isinstance(item, (dict, list)):
                    if item is not None:
                        parts.append(f"{key}: {item}")

            return "; ".join(parts)

        return str(value)

    result["assumptions"] = [
        text for item in assumptions
        if (text := assumption_to_text(item))
    ]

    return result


def _normalise_architecture(data: dict) -> dict:
    """Normalize variable local-model architecture output to the strict schema."""
    result = dict(data)

    result["solution_overview"] = str(_first(
        result,
        "solution_overview", "overview", "architecture_overview",
        "solution_summary", "description",
        default=""
    ))

    raw_components = _first(
        result,
        "components", "architecture_components",
        "solution_components", "modules", "services",
        default=[]
    )

    if isinstance(raw_components, dict):
        raw_components = [
            {"name": key, "responsibility": value}
            for key, value in raw_components.items()
        ]
    elif not isinstance(raw_components, list):
        raw_components = []

    components = []

    for index, item in enumerate(raw_components, start=1):
        if isinstance(item, str):
            item = {"name": item}
        if not isinstance(item, dict):
            continue

        name = _first(
            item, "name", "component_name", "component",
            "component_id", "id", "title", "technology", "tool",
            default=""
        )

        responsibility = _first(
            item, "responsibility", "purpose", "function",
            "description", "role", "capability",
            default=""
        )

        technology = _first(
            item, "technology", "tech", "tool", "platform",
            "implementation", "technology_stack",
            default=""
        )

        rationale = _first(
            item, "rationale", "reason", "justification",
            "design_rationale", "value",
            default=""
        )

        def to_string_list(value):
            if value is None:
                return []
            if isinstance(value, str):
                return [value.strip()] if value.strip() else []
            if isinstance(value, dict):
                value = list(value.values())
            if not isinstance(value, list):
                value = [value]

            output = []
            for entry in value:
                if isinstance(entry, dict):
                    entry = _first(
                        entry, "requirement_id", "id", "description",
                        "assumption", "text", default=""
                    )
                if entry is not None and str(entry).strip():
                    output.append(str(entry).strip())
            return output

        requirement_ids = to_string_list(_first(
            item, "requirement_ids", "requirements",
            "linked_requirements", "related_requirement_ids",
            default=[]
        ))

        decision_status = str(_first(
            item, "decision_status", "status",
            "implementation_status", default="proposed"
        )).strip().lower()

        if decision_status not in {
            "required", "proposed", "pending_confirmation"
        }:
            decision_status = "proposed"

        implementation_evidence = _first(
            item, "implementation_evidence", "evidence",
            "source_evidence", "evidence_basis",
            default=""
        )

        assumptions = to_string_list(_first(
            item, "assumptions", "open_questions",
            "items_to_confirm", default=[]
        ))

        source_requirement_evidence = to_string_list(_first(
            item,
            "source_requirement_evidence",
            "requirement_evidence",
            "source_requirement_quotes",
            default=[]
        ))

        components.append({
            "name": str(name),
            "responsibility": str(responsibility),
            "technology": str(technology),
            "rationale": str(rationale),
            "requirement_ids": requirement_ids,
            "decision_status": decision_status,
            "implementation_evidence": str(implementation_evidence),
            "assumptions": assumptions,
            "source_requirement_evidence": source_requirement_evidence,
            "boundaries": to_string_list(_first(item, "boundaries", "scope_boundaries", default=[])),
            "interfaces": to_string_list(_first(item, "interfaces", "interface_contracts", default=[])),
            "inputs": to_string_list(_first(item, "inputs", "data_inputs", default=[])),
            "outputs": to_string_list(_first(item, "outputs", "data_outputs", default=[])),
            "dependencies": to_string_list(_first(item, "dependencies", "component_dependencies", default=[])),
            "data_flow": to_string_list(_first(item, "data_flow", "processing_flow", default=[])),
            "security_controls": to_string_list(_first(item, "security_controls", "privacy_controls", default=[])),
            "reliability_and_failure_handling": to_string_list(_first(item, "reliability_and_failure_handling", "failure_handling", "resilience", default=[])),
            "operational_considerations": to_string_list(_first(item, "operational_considerations", "operations", "monitoring", default=[])),
        })

    result["components"] = components

    phases = _first(
        result, "implementation_phases", "phases",
        "delivery_phases", "project_phases", default=[]
    )
    tradeoffs = _first(
        result, "design_tradeoffs", "tradeoffs",
        "trade_offs", "considerations", default=[]
    )

    def to_string_list(value):
        if value is None:
            return []
        if isinstance(value, list):
            output = []
            for item in value:
                if isinstance(item, dict):
                    item = _first(
                        item, "description", "name", "phase",
                        "tradeoff", "text", default=""
                    )
                if item is not None and str(item).strip():
                    output.append(str(item).strip())
            return output
        if isinstance(value, dict):
            return [
                f"{key}: {item}"
                for key, item in value.items()
                if item is not None
            ]
        return [str(value).strip()] if str(value).strip() else []

    result["implementation_phases"] = to_string_list(phases)
    result["design_tradeoffs"] = to_string_list(tradeoffs)

    return result



def _describe_schema_fields(schema: type[BaseModel]) -> str:
    """Describe required fields recursively, including nested Pydantic models."""
    lines = []

    def describe(model, prefix="", depth=0):
        for name, field in model.model_fields.items():
            annotation = field.annotation
            field_path = f"{prefix}.{name}" if prefix else name
            required = "required" if field.is_required() else "optional"
            origin = get_origin(annotation)
            args = get_args(annotation)

            if origin is list and args:
                nested = args[0]
                lines.append(
                    f"{'  ' * depth}{field_path}: array ({required})"
                )
                if isinstance(nested, type) and issubclass(nested, BaseModel):
                    describe(nested, f"{field_path}[]", depth + 1)
            elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
                lines.append(
                    f"{'  ' * depth}{field_path}: object ({required})"
                )
                describe(annotation, field_path, depth + 1)
            else:
                lines.append(
                    f"{'  ' * depth}{field_path}: {annotation} ({required})"
                )

    describe(schema)
    return "\n".join(lines)



def _normalize_for_schema(data: dict, schema: type[T]) -> dict:
    if schema.__name__ == "RequirementsOutput":
        return _normalise_requirements(data)

    if schema.__name__ == "ArchitectureOutput":
        return _normalise_architecture(data)

    if schema.__name__ == "ReviewOutput":
        result = dict(data)
        candidate = result.get("score")

        # Some local-model responses incorrectly place the breakdown in "score".
        if isinstance(candidate, dict):
            if "score_breakdown" not in result:
                result["score_breakdown"] = candidate
            result.pop("score", None)

        # The final integer score is calculated by Python after validation.
        elif candidate is None:
            result.pop("score", None)

        return result

    return data


def parse_json_response(response: str, schema: type[T]) -> T:
    data = _extract_json(response)
    data = _normalize_for_schema(data, schema)

    try:
        return schema.model_validate(data)
    except ValidationError as exc:
        raise ValueError(
            f"LLM output did not match {schema.__name__} after normalization:\n{exc}"
        ) from exc



def run_agent(
    prompt_filename: str,
    schema: type[T],
    instructions: str,
    revision_feedback: str = "",
    output_language: str = "English",
) -> T:
    """
    Execute an agent with bounded validation retries.

    The model must return a JSON data object, never a JSON Schema definition.
    Invalid outputs are fed back to the model for correction.
    """
    prompt_template = load_prompt(prompt_filename)
    required_fields = list(schema.model_fields.keys())
    nested_schema_fields = _describe_schema_fields(schema)

    schema_specific_instructions = ""
    if schema.__name__ == "ArchitectureOutput":
        schema_specific_instructions = """
ARCHITECTURE-SPECIFIC FIRST-PASS QUALITY RULES:

SOURCE REQUIREMENT REVIEW:
- Read every validated source requirement individually before designing.
- Assess functional and non-functional requirements separately.
- Do not silently omit a requirement because it is difficult to design.
- Map a requirement ID only to a component whose described behavior
  genuinely addresses that requirement.
- Do not map a requirement merely because its wording appears in a
  component description.
- Do not create one artificial component per requirement.
- If a requirement cannot yet be addressed by a defensible design,
  leave it unmapped and identify the unresolved design gap honestly.
- Never treat a traceability register as an implementation component.

COMPONENT DESIGN:
- Use coherent service boundaries based on actual responsibilities.
- Explain inputs, processing, outputs, interfaces, dependencies and
  relevant failure behavior in each component's responsibility.
- Select feasible proposed technologies only where the source and
  solution context justify them.
- Explain why the proposed technology fits the responsibility and
  identify meaningful alternatives or dependencies where relevant.
- Distinguish proposed design from confirmed implementation.
- Do not use generic labels such as "AI technology", "secure service",
  or "scalable platform" as a substitute for an actual design.
- Do not invent vendors, client systems, APIs, infrastructure,
  numerical service levels, capacity figures or compliance commitments.
- Identify client-owned policy decisions and unresolved dependencies
  as assumptions rather than presenting them as confirmed facts.

NON-FUNCTIONAL DESIGN:
- Address security, privacy, latency, scalability, observability and
  operational failure handling wherever the source requires them.
- Explain the proposed control or design mechanism, its enforcement
  point and relevant limitations.
- Do not claim a control is deployed, tested or certified unless the
  supplied evidence establishes that fact.

END-TO-END ARCHITECTURE:
- Explain the actual request and data lifecycle from user interaction
  through API access, processing, dependencies and response.
- Explain document ingestion and retrieval when required by the source.
- Explain error handling, monitoring and operational responsibilities.
- Make implementation phases verifiable, with concrete design,
  build, validation and deployment activities.
- Make trade-offs specific to the proposed solution, including
  alternatives and consequences.

FINAL SELF-REVIEW:
Before returning JSON, check every source requirement against the
proposed components. Verify that each mapping is justified by the
component's actual responsibility. Check that all component fields
contain substantive, internally consistent design evidence.
Do not inflate coverage, add placeholder components or fabricate facts.
Return only the required ArchitectureOutput JSON object.
"""
    elif schema.__name__ == "RiskOutput":
        schema_specific_instructions = """
RISK-SPECIFIC VALIDATION RULES:
- Every item in risks is a risk record, not a requirement record.
- Each risk must contain risk_id, category, description, likelihood,
  impact, mitigation, and evidence_or_assumption.
- Use unique sequential risk identifiers: RISK-001, RISK-002, etc.
- FR-xx and NFR-xx values are requirement identifiers. Never use them
  as risk_id values. Reference them only inside evidence or descriptions
  when they genuinely support the risk.
- Do not create one risk for every requirement.
- Do not omit a risk field or replace a missing value with an empty string.
- Do not invent evidence, causes, controls, or confirmed implementation.
- If the source does not establish a cause, label the assessment as an
  assumption in evidence_or_assumption.
- evidence_or_assumption must contain a meaningful non-empty statement.
- For source-backed risks, start with "RFP evidence:" and name the actual source fact.
- For inferred risks, start with "Professional assumption:" and explain the assumption.
- Never use only "assumption", "N/A", or an empty string as evidence.
- likelihood and impact must be exactly high, medium, or low.
- Keep risks concise and distinct; do not pad the list.
"""

    last_error = None
    last_response = None
    max_attempts = 2 if schema.__name__ == "RiskOutput" else 3

    trace_dir = None
    if schema.__name__ == "ReviewOutput":
        trace_stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        trace_dir = Path("outputs/critic_reviewer_trace") / trace_stamp
        try:
            trace_dir.mkdir(parents=True, exist_ok=False)
            print(f"  Critic diagnostics: {trace_dir}")
        except OSError as exc:
            print(f"  Warning: critic diagnostics unavailable: {exc}")
            trace_dir = None

    for attempt in range(1, max_attempts + 1):
        correction = ""
        if last_error:
            if schema.__name__ == "RiskOutput":
                correction = f"""
YOUR PREVIOUS RISK ANALYSIS FAILED SCHEMA VALIDATION.

Correct the validation errors shown below. Return a NEW complete JSON
object matching RiskOutput. Do not return partial risk records.

EVERY risk object MUST contain all seven required fields:
1. risk_id
2. category
3. description
4. likelihood
5. impact
6. mitigation
7. evidence_or_assumption

Rules:
- Do not omit any required field.
- Do not add fields outside the required schema.
- risk_id must be a unique sequential identifier such as RISK-001.
- category must be a concise relevant risk category.
- description must explain the risk event, plausible cause and consequence.
- likelihood must be exactly high, medium, or low.
- impact must be exactly high, medium, or low.
- mitigation must describe a practical response; do not claim an unverified
  control already exists.
- evidence_or_assumption must distinguish source facts from professional
  assumptions.
- Start source-backed statements with "RFP evidence:".
- Start inferred statements with "Professional assumption:".
- Never invent RFP facts, confirmed controls, or implementation evidence.
- Do not add empty strings, null values, or placeholder text to satisfy fields.
- Include only distinct risks supported by the supplied information.

Exact validation errors from the previous response:
{last_error}

Return a NEW complete JSON DATA OBJECT. Validate every risk record against
all seven required fields before responding.
"""
            elif (
                schema.__name__ == "ReviewOutput"
                and "score_breakdown" in last_error.lower()
                and (
                    "none" in last_error.lower()
                    or "null" in last_error.lower()
                    or "valid integer" in last_error.lower()
                    or "int_type" in last_error.lower()
                )
            ):
                correction = f"""
YOUR PREVIOUS CRITIC RESPONSE HAD INVALID SCORE VALUES.

At least one required score_breakdown field was null or was not an integer.
Do not omit any scoring category. Do not use null, strings, booleans,
or default values for numeric scores.

Reassess all six categories independently using the complete evidence:
1. requirements_coverage: integer 0-25
2. evidence_traceability: integer 0-25
3. architecture_quality: integer 0-20
4. risk_analysis_quality: integer 0-15
5. internal_consistency: integer 0-10
6. assumptions_transparency: integer 0-5

Rules:
- Every category must contain an evidence-based integer.
- Award partial credit when the evidence supports it.
- Use zero only when the evidence genuinely supports zero.
- Never invent positive evidence or inflate scores.
- Do not calculate or return a total score.
- Python calculates the total and determines approval.
- Preserve genuine findings.
- Return up to 14 verified structured findings, each with exactly two distinct correction approaches.
- approved must be false.
- evidence_coverage must be Complete, Partial, or Insufficient.

Exact previous validation error:
{last_error}

Return one new, complete JSON data object matching ReviewOutput.
"""

            elif (
                schema.__name__ == "ReviewOutput"
                and (
                    "at most 14" in last_error.lower()
                    or "too_long" in last_error.lower()
                )
            ):
                correction = f"""
YOUR PREVIOUS REVIEW EXCEEDED THE REVIEW OUTPUT LIST LIMIT.

The ReviewOutput schema permits up to 14 structured findings.

Correct the response as follows:
- Reassess the complete supplied evidence.
- Return up to 14 distinct, material, evidence-supported structured findings.
- Prioritize the most consequential verified findings without inventing findings.
- Do not merge unrelated findings merely to reduce the list.
- Do not omit a critical verified finding in favor of a minor one.
- Do not create separate recommendations; include exactly two distinct correction approaches in each finding.
- Tie both correction approaches to the specific evidence-supported finding.
- Do not invent findings, evidence, or positive scores.
- Preserve all six scoring categories and their existing numeric limits.
- Do not calculate or return a total score.
- Keep evidence_coverage within its permitted values.
- Return one complete JSON object matching ReviewOutput.

Exact validation error:
{last_error}

Return a NEW complete JSON DATA OBJECT.
"""
            elif (
                schema.__name__ == "ReviewOutput"
                and "all-zero score breakdown" in last_error.lower()
            ):
                correction = f"""
YOUR PREVIOUS REVIEW FAILED A SEMANTIC SCORING VALIDATION.

The previous response assigned zero to all six scoring categories.
Do not repeat that breakdown without independently reassessing the evidence.

Re-evaluate these six categories separately:
1. requirements_coverage (maximum 25): assess how well the proposed solution
   addresses the actual functional and non-functional requirements.
2. evidence_traceability (maximum 25): assess whether requirement mappings
   and implementation claims are supported by specific supplied evidence.
3. architecture_quality (maximum 20): assess the actual components,
   responsibilities, interfaces, technical detail and operational design.
4. risk_analysis_quality (maximum 15): assess whether identified risks are
   relevant, evidence-grounded and paired with meaningful mitigations.
5. internal_consistency (maximum 10): assess contradictions, incompatible
   decisions and consistency across the supplied solution.
6. assumptions_transparency (maximum 5): assess whether assumptions are
   identified and distinguished from confirmed source facts.

For EACH category:
- Evaluate the evidence relevant to that category independently.
- Award points only where the supplied evidence justifies them.
- Use zero only when the evidence genuinely provides no basis for points
  in that category.
- Do not copy one category's score into another category.
- Do not use zero as a default or as a substitute for evaluating the evidence.
- Do not inflate scores to avoid validation failure.
- Preserve genuine findings and the existing scoring limits.

The six scores must remain integers within their existing category limits.
Do not calculate or return a total score. Python calculates the total.

Previous validation error:
{last_error}

Return a NEW complete JSON DATA OBJECT matching the required schema.
"""
            elif schema.__name__ == "ArchitectureOutput":
                correction = f"""
YOUR PREVIOUS ARCHITECTURE RESPONSE FAILED VALIDATION.

Correct the exact validation errors below. Reassess the complete source
requirements and return a NEW, complete ArchitectureOutput JSON object.

COMPLETE SOURCE REQUIREMENTS AND REVISION FEEDBACK:
{instructions}

REVISION FEEDBACK:
{revision_feedback or "No previous review feedback."}

EXACT VALIDATION ERROR:
{last_error}

ARCHITECTURE QUALITY REQUIREMENTS:
- Provide a substantive solution overview.
- Every component must have a meaningful name, responsibility,
  technology, and rationale.
- Explain what each component actually does in this RFP solution.
- Describe relevant processing, inputs, outputs, interfaces, and
  relationships where appropriate.
- Map only requirement IDs genuinely addressed by that component.
- Distinguish source requirements from proposed design decisions.
- Do not invent requirements, implementation evidence, or confirmed
  deployments.
- Do not create placeholder components or use a traceability register
  as an implementation component.
- Do not add RAG, cloud services, integrations, or other technologies
  unless justified by the supplied requirements.
- Do not replace missing information with generic placeholder text.
- Preserve valid existing design decisions and correct only what needs
  improvement.

Return every required field in the ArchitectureOutput schema.
Return JSON only, without Markdown or commentary.
"""
            else:
                correction = f"""
YOUR PREVIOUS RESPONSE WAS INVALID.
Correct these exact validation errors:
{last_error}

Generate a NEW complete JSON DATA OBJECT.
Do not repeat the previous response.
"""

        prompt = f"""
{prompt_template}

TASK INSTRUCTIONS:
{instructions}

REVIEW FEEDBACK:
{revision_feedback or "No previous review feedback."}

REQUIRED OUTPUT:
Return one actual JSON object containing the result of your analysis.

Required top-level fields:
{json.dumps(required_fields)}

REQUIRED FIELDS AT EVERY NESTED LEVEL:
{nested_schema_fields}

{schema_specific_instructions}

STRICT RULES:
- Generate data, NOT a JSON Schema.
- Never return "$defs", "$schema", "properties", "additionalProperties",
  "definitions", or a schema description.
- Do not copy or reproduce the schema.
- Use the exact field names required by the task.
- Include every required field.
- Use the correct data types.
- Use lowercase enum values where applicable.
- Return JSON only, without Markdown fences or explanations.
- Do not invent evidence or claim that assumptions are confirmed.

{correction}
"""

        # Risk schema failures receive a compact retry. Preserve the complete
        # source evidence and exact validation errors without repeating the
        # lengthy original prompt and nested schema description.
        if schema.__name__ == "RiskOutput" and last_error is not None:
            prompt = f"""
RISK ANALYST — COMPLETE INVALID OUTPUT RECOVERY

The previous risk response failed strict schema validation.
Correct the exact errors below. Return a NEW complete JSON object.

COMPLETE SOURCE AND SOLUTION EVIDENCE:
{instructions}

REVIEW FEEDBACK:
{revision_feedback or "No previous review feedback."}

EXACT VALIDATION ERRORS:
{last_error}

REQUIRED JSON STRUCTURE:
{{
  "risks": [
    {{
      "risk_id": "RISK-001",
      "category": "specific_relevant_category",
      "description": "Risk event, plausible cause, and potential consequence.",
      "likelihood": "high",
      "impact": "medium",
      "mitigation": "Practical preventive, detective, or corrective actions.",
      "evidence_or_assumption": "RFP evidence: ... or Professional assumption: ..."
    }}
  ]
}}

STRICT COMPLETENESS RULES:
- Every risk object must contain all seven fields:
  risk_id, category, description, likelihood, impact, mitigation,
  evidence_or_assumption.
- Do not omit fields, even when correcting only one missing field.
- Do not add fields outside the required schema.
- Use unique sequential risk IDs such as RISK-001 and RISK-002.
- Do not use FR-xx or NFR-xx as risk IDs.
- category must accurately describe the risk; do not force an unrelated category.
- description must explain the risk event, plausible cause, and consequence.
- likelihood and impact must each be exactly high, medium, or low.
- mitigation must be practical and specific to that risk.
- Do not claim that a proposed or unverified control already exists.
- For source facts, begin evidence_or_assumption with "RFP evidence:".
- For professional inferences, begin it with "Professional assumption:".
- Do not invent source facts, causes, incidents, controls, or implementation.
- Do not add empty strings, null values, "N/A", or placeholder values.
- Do not use null, empty strings, "N/A", or placeholder values.
- Include only distinct risks supported by the supplied information.
- Do not create one risk for every requirement.
- If the evidence does not support a material risk, do not invent one.

Before responding, check every risk object against all seven required fields.
Return JSON only. No Markdown fences, commentary, or schema definitions.
"""

        critic_retry_contract = """
NON-NEGOTIABLE INDEPENDENT REVIEW CONTRACT — APPLIES TO EVERY RETRY:

SOURCE AND EVIDENCE:
- The original RFP is authoritative for client requirements.
- Client requirements exist only in REQUIREMENTS.requirements.
- Implementation components exist only in ARCHITECTURE.components.
- Risks exist only in RISKS.risks.
- A traceability register is an index, never an implementation component.
- Verify actual component responsibilities against requirement meaning.
- A requirement ID or component name alone is not implementation evidence.
- Never infer requirement meaning from an ID or heading.
- Never invent requirements, quotations, evidence, components, risks,
  technologies, implementation claims, or positive scores.

REVIEW ACCURACY:
- Do not penalize the solution for capabilities the RFP does not request.
- Distinguish absent evidence from incomplete evidence.
- Distinguish proposed design from deployed or tested implementation.
- A component that exists must not be described as absent.
- Do not turn an unsupported suspicion into a confirmed defect.
- Assess assumptions and unresolved decisions using supplied evidence.
- Do not repeat the same gap under multiple categories.

FINDINGS:
- Return only distinct, verified, source-grounded findings.
- Each finding must identify the actual source record and exact excerpt.
- Explain the observed gap and its practical consequence.
- Provide exactly two distinct, relevant correction approaches.
- Do not invent findings to reach the maximum of 14.
- Use structured findings only; do not create separate issues or recommendations.

EVIDENCE COVERAGE:
- Complete means sufficient traceable evidence exists to assess the solution.
- Partial means relevant evidence exists but important details are incomplete.
- Insufficient means the supplied material does not permit reliable review.

SCORING AND APPROVAL:
- Apply all six existing scoring categories and their unchanged maximums.
- Assess every category independently using actual supplied evidence.
- Award partial credit when supported; do not inflate or suppress scores.
- Do not use zero as a default.
- Do not calculate a total score.
- Python calculates the total and determines approval.
- Return approved=false.
- Preserve the exact ReviewOutput schema and fixed enum values.
"""
        # Null or non-integer critic scores receive a focused retry.
        # The complete source and solution evidence remains in instructions.
        null_score_error = (
            schema.__name__ == "ReviewOutput"
            and last_error is not None
            and "score_breakdown" in last_error.lower()
            and (
                "none" in last_error.lower()
                or "null" in last_error.lower()
                or "valid integer" in last_error.lower()
                or "int_type" in last_error.lower()
            )
        )

        if null_score_error:
            prompt = f"""
{critic_retry_contract}

INDEPENDENT RFP SOLUTION REVIEW — INVALID SCORE RECOVERY

The previous response contained null or invalid numeric score values.
You must independently reassess the evidence and return six valid integers.

COMPLETE SOURCE AND SOLUTION EVIDENCE:
{instructions}

SCORING CATEGORIES AND STRICT LIMITS:
1. requirements_coverage: integer 0-25.
2. evidence_traceability: integer 0-25.
3. architecture_quality: integer 0-20.
4. risk_analysis_quality: integer 0-15.
5. internal_consistency: integer 0-10.
6. assumptions_transparency: integer 0-5.

SCORING RULES:
- Include all six categories exactly once.
- Every score must be an integer within its category limit.
- Never return null, strings, booleans, or missing score values.
- Evaluate each category independently.
- Award only evidence-supported points, including partial credit.
- Do not use zero as a default.
- Do not inflate scores or invent evidence.
- Do not calculate or return a total score.
- Python calculates the total and determines approval.
- Preserve genuine findings.
- Return up to 14 verified structured findings, each with exactly two distinct correction approaches.
- Set approved to false.
- evidence_coverage must be Complete, Partial, or Insufficient.

REQUIRED TOP-LEVEL FIELDS:
{json.dumps(required_fields)}

REQUIRED NESTED FIELDS:
{nested_schema_fields}

PREVIOUS VALIDATION ERROR:
{last_error}

Return one complete JSON data object matching ReviewOutput.
Return JSON only, without Markdown or commentary.
"""

        # A long original critic prompt plus a long correction can overwhelm
        # smaller local models. On all-zero retries, preserve the complete
        # supplied evidence but use a focused scoring prompt.
        if (
            schema.__name__ == "ReviewOutput"
            and last_error
            and "all-zero score breakdown" in last_error.lower()
        ):
            prompt = f"""
{critic_retry_contract}

INDEPENDENT RFP SOLUTION REVIEW — SCORING RETRY

The previous reviewer response assigned zero to all six categories.
Reassess the supplied evidence independently. Do not repeat that result
unless the evidence genuinely provides no basis for any score.

COMPLETE SOURCE AND SOLUTION EVIDENCE:
{instructions}

PREVIOUS REVIEWER RESPONSE — REASSESS, DO NOT COPY:
{last_response if last_response is not None else 'No previous response captured.'}

Identify why the previous scores were unsupported. Reassess each category
from the supplied evidence. Do not copy previous scores or findings.

ASSESS EACH CATEGORY INDEPENDENTLY:
1. requirements_coverage: 0 to 25.
   Compare actual client requirements with the proposed solution.
2. evidence_traceability: 0 to 25.
   Assess specific evidence linking requirements to implementation.
3. architecture_quality: 0 to 20.
   Assess components, responsibilities, interfaces, security and operations.
4. risk_analysis_quality: 0 to 15.
   Assess relevant risks and meaningful mitigations.
5. internal_consistency: 0 to 10.
   Assess contradictions and consistency across the solution.
6. assumptions_transparency: 0 to 5.
   Assess whether assumptions are identified and distinguished from facts.

SCORING INSTRUCTIONS:

EVIDENCE-BASED SCORE CALIBRATION:
For each category, first identify the relevant supplied evidence, then
assign a score that reflects the demonstrated quality. Do not use a
single default score across categories.

Use these qualitative anchors within each category's existing maximum:
- ZERO: no relevant supporting evidence is supplied for that category.
- LIMITED: some relevant evidence exists, but major gaps prevent confidence.
- MODERATE: meaningful evidence exists, but material gaps remain.
- STRONG: detailed, relevant evidence supports most expected aspects.
- EXCELLENT: comprehensive, specific, internally consistent evidence
  supports nearly all expected aspects.

These anchors describe evidence quality, not mandatory numeric bands.
Choose the actual integer score proportionally within the category's
existing limit. Do not assign a positive score merely to avoid zero.
Do not assign zero merely because the solution is proposed rather than
deployed; evaluate the quality of the proposed design evidence.

Before returning JSON, independently check:
1. Did I assess each category against its own definition?
2. Did I distinguish absent evidence from incomplete evidence?
3. Did I award partial credit where actual evidence supports it?
4. Are six zero scores genuinely justified independently?

- Re-evaluate these six categories separately before assigning scores.
- Evaluate all six categories independently.
- Award evidence-supported points, including partial credit where justified.
- Use zero only when the evidence genuinely provides no basis for points
  in that category.
- Do not use zero as a default.
- Do not inflate scores or invent evidence.
- Do not copy one category's score into another.
- Use integers within the exact limits above.
- Python calculates the total score and determines approval.
- Return up to 14 verified structured findings, each with exactly two distinct correction approaches.
- Set approved to false.
- evidence_coverage must be Complete, Partial, or Insufficient.

REQUIRED OUTPUT FIELDS:
{json.dumps(required_fields)}

REQUIRED NESTED FIELDS:
{nested_schema_fields}

PREVIOUS VALIDATION ERROR:
{last_error}

Return one complete JSON data object matching ReviewOutput.
Return JSON only. Do not return a schema, Markdown, or explanation.
"""


            # Keep the complete supplied evidence and vary the reasoning task.
            if attempt == 2:
                prompt += """

RETRY STRATEGY — CATEGORY-BY-CATEGORY EVIDENCE MAPPING
Do not begin by assigning scores. For each of the six categories, locate
specific evidence in the supplied source and solution. Compare actual RFP
requirements with proposed solution content; distinguish source requirements
from solution commitments. Consider proposed design evidence valid even when
not yet deployed. Do not turn missing evidence into a fabricated defect list.
Only report an issue when a specific omission, contradiction, or weakness is
actually supported by the supplied material. Then assign each category's
integer score independently within its stated maximum.
"""
            elif attempt == 3:
                prompt += """

RETRY STRATEGY — INDEPENDENT CROSS-SECTION AUDIT
Perform a fresh audit rather than repeating the previous scoring narrative.
Check the supplied material separately for: (1) requirement-to-solution
coverage, (2) traceable implementation evidence, (3) architecture components
and responsibilities, (4) risks and mitigations, (5) contradictions across
sections, and (6) explicit assumptions versus established facts. For every
category, identify what is present and what is genuinely missing before
scoring. A score of zero requires the absence of any relevant supporting
evidence for that category. Do not create generic issues from category names,
repeat the RFP requirements as solution defects, or invent components,
controls, risks, or implementation details. Return only evidence-grounded
findings and independently calibrated category scores.
"""

        response = None
        language_name = (
            "French" if str(output_language).strip().lower()
            in {"fr", "français", "french"} else "English"
        )
        prompt += f"""

OUTPUT LANGUAGE REQUIREMENT:
Write all human-readable narrative values in {language_name}.
Keep JSON property names, schema keys, fixed enum values, identifiers,
technical names, and required evidence markers unchanged.
Preserve exact quotations from the original RFP in their original language.
Do not translate or alter values required by the JSON schema.
Return valid JSON matching the existing schema.
"""
        _write_agent_trace(
            trace_dir,
            f"reviewer_attempt_{attempt}_prompt.txt",
            prompt,
        )
        try:
            if schema.__name__ == "ReviewOutput":
                # Constrain reviewer generation with its actual Pydantic contract.
                response = generate_response(
                    prompt,
                    response_format=schema.model_json_schema(),
                )
            else:
                response = generate_response(prompt)

            if schema.__name__ == "ReviewOutput" and response is not None:
                _write_agent_trace(
                    trace_dir,
                    f"reviewer_attempt_{attempt}_raw_response.txt",
                    response,
                )

            result = parse_json_response(response, schema)

            if schema.__name__ == "ReviewOutput":
                breakdown = result.score_breakdown.model_dump()
                total = sum(breakdown.values())
                if total <= 0:
                    raise ValueError(
                        "Reviewer returned an all-zero score breakdown. "
                        "Re-evaluate each category using the supplied evidence."
                    )

            _write_agent_trace(
                trace_dir,
                f"reviewer_attempt_{attempt}_outcome.txt",
                f"status=success\nprompt_chars={len(prompt)}\n"
                f"response_chars={len(response or '')}\n",
            )
            return result
        except (ValueError, TypeError, KeyError) as exc:
            last_error = str(exc)
            _write_agent_trace(
                trace_dir,
                f"reviewer_attempt_{attempt}_validation_error.txt",
                last_error,
            )
            _write_agent_trace(
                trace_dir,
                f"reviewer_attempt_{attempt}_outcome.txt",
                f"status=validation_error\nprompt_chars={len(prompt)}\n"
                f"response_chars={len(response or '')}\n",
            )
            if (
                schema.__name__ == "ReviewOutput"
                and "all-zero score breakdown" in last_error.lower()
                and response is not None
            ):
                last_response = response
            print(
                f"  Agent output validation attempt "
                f"{attempt}/{max_attempts} failed: {last_error[:350]}"
            )

    raise RuntimeError(
        f"Agent '{prompt_filename}' failed validation after {max_attempts} attempts. "
        f"Last error: {last_error}"
    )
