import json
from typing import TypedDict, Any
import re

from langgraph.graph import StateGraph, START, END

from src.agents.requirements_agent import analyze_requirements
from src.agents.architect_agent import design_solution
from src.agents.risk_agent import analyze_risks
from src.agents.critic_agent import review_solution


class RFPState(TypedDict):
    source_text: str
    requirements: dict[str, Any]
    architecture: dict[str, Any]
    risks: dict[str, Any]
    review: dict[str, Any]
    review_history: list[dict[str, Any]]
    revision_count: int
    final_status: str



def validate_requirements_against_source(
    source_text: str,
    requirements_data: dict
) -> dict:
    """
    Validate generated requirements against numbered source requirements.

    Supports:
      - Colon format: FR-01: The system must ...
      - PDF table format: FR-01 Must The system must ...
      - Wrapped multi-line requirement descriptions.

    Appendix placeholders such as "FR-01 To be completed" are ignored.
    """
    source_requirements = {}
    current_page = 1
    current_id = None
    current_lines = []
    current_priority = None

    def save_current():
        if not current_id or not current_lines:
            return

        statement = re.sub(
            r"\s+",
            " ",
            " ".join(
                part.strip()
                for part in current_lines
                if part.strip()
            ),
        ).strip()

        if not statement:
            return

        if statement.casefold() == "to be completed":
            return

        source_requirements[current_id] = {
            "description": statement,
            "evidence": statement,
            "source_page": current_page,
            "source_priority": current_priority,
        }

    for line in source_text.splitlines():
        page_match = re.match(
            r"^\s*\[SOURCE PAGE (\d+)\]\s*$",
            line,
            re.IGNORECASE,
        )

        if page_match:
            save_current()
            current_id = None
            current_lines = []
            current_priority = None
            current_page = int(page_match.group(1))
            continue

        # Existing colon-delimited source format.
        colon_match = re.match(
            r"^\s*((?:FR|NFR|TR|BR)-\d+)\s*:\s*(.*)$",
            line,
            re.IGNORECASE,
        )

        # Tabular format extracted from the uploaded PDF.
        table_match = re.match(
            r"^\s*((?:FR|NFR|TR|BR)-\d+)\s+"
            r"(Must|Should)\s+(.+?)\s*$",
            line,
            re.IGNORECASE,
        )

        if colon_match or table_match:
            save_current()

            if colon_match:
                current_id = colon_match.group(1).upper()
                statement = colon_match.group(2)
                current_priority = None
            else:
                current_id = table_match.group(1).upper()
                statement = table_match.group(3)
                source_level = table_match.group(2).casefold()
                current_priority = (
                    "high" if source_level == "must" else "medium"
                )

            current_lines = [statement] if statement.strip() else []
            continue

        # Any other numbered requirement row terminates the current row.
        # This also prevents appendix placeholders becoming evidence.
        other_id = re.match(
            r"^\s*((?:FR|NFR|TR|BR)-\d+)\b",
            line,
            re.IGNORECASE,
        )

        if other_id:
            save_current()
            current_id = None
            current_lines = []
            current_priority = None
            continue

        if current_id:
            if not line.strip():
                save_current()
                current_id = None
                current_lines = []
                current_priority = None
            else:
                current_lines.append(line)

    save_current()

    # Preserve original model output if the source contains no
    # explicitly numbered requirements.
    if not source_requirements:
        return requirements_data

    generated_by_id = {}

    for item in requirements_data.get("requirements") or []:
        if not isinstance(item, dict):
            continue

        requirement_id = str(
            item.get("requirement_id", "")
        ).strip().upper()

        if requirement_id:
            generated_by_id[requirement_id] = item

    category_by_prefix = {
        "FR": "functional",
        "NFR": "non_functional",
        "TR": "technical",
        "BR": "business",
    }

    validated = []

    # Only source-confirmed IDs are returned. Missing source IDs are
    # restored from the source text; unsupported generated IDs are removed.
    for requirement_id, evidence in source_requirements.items():
        item = dict(generated_by_id.get(requirement_id, {}))
        prefix = requirement_id.split("-", 1)[0]

        item["requirement_id"] = requirement_id
        item["category"] = category_by_prefix.get(prefix, "technical")
        item["description"] = evidence["description"]
        item["evidence"] = evidence["evidence"]
        item["source_page"] = evidence["source_page"]

        priority = (
            evidence["source_priority"]
            or item.get("priority")
            or "medium"
        )
        priority = str(priority).casefold()

        if priority not in {"high", "medium", "low"}:
            priority = "medium"

        item["priority"] = priority
        validated.append(item)

    valid_ids = set(source_requirements)
    validated_assumptions = []

    for assumption in requirements_data.get("assumptions") or []:
        assumption_text = str(assumption)

        referenced_ids = {
            found.upper()
            for found in re.findall(
                r"\b(?:FR|NFR|TR|BR)-\d+\b",
                assumption_text,
                re.IGNORECASE,
            )
        }

        if referenced_ids and not referenced_ids.issubset(valid_ids):
            continue

        validated_assumptions.append(assumption_text)

    result = dict(requirements_data)
    result["requirements"] = validated
    result["assumptions"] = validated_assumptions
    return result




def ensure_architecture_traceability(architecture: dict, requirements: dict) -> dict:
    """
    Normalize model-generated architecture without inventing mappings.

    Requirement IDs are identifiers, not semantic categories. Only the
    architecture model may associate a component with a requirement.
    Source evidence records what the RFP asks for; it is not proof that
    the proposed capability has already been implemented.
    """
    result = dict(architecture)

    requirement_items = [
        item for item in requirements.get("requirements", [])
        if isinstance(item, dict) and item.get("requirement_id")
    ]

    requirement_by_id = {
        str(item["requirement_id"]).strip().upper(): item
        for item in requirement_items
    }
    valid_ids = set(requirement_by_id)

    raw_components = result.get("components", [])
    if not isinstance(raw_components, list):
        raw_components = []

    components = []
    seen_names = set()

    for original in raw_components:
        if not isinstance(original, dict):
            continue

        component = dict(original)
        name = str(component.get("name") or "Unnamed component").strip()

        # The register is regenerated below from the current requirements.
        if name.lower() == "rfp requirement traceability register":
            continue

        references = component.get("requirement_ids", [])
        if not isinstance(references, (list, tuple, set)):
            references = [references] if references else []

        legacy_references = component.get("requirements_addressed", [])
        if not isinstance(legacy_references, (list, tuple, set)):
            legacy_references = [legacy_references] if legacy_references else []

        normalized_ids = {
            str(value).strip().upper()
            for value in list(references) + list(legacy_references)
            if str(value).strip().upper() in valid_ids
        }

        component.pop("requirements_addressed", None)
        component["name"] = name
        component["responsibility"] = str(
            component.get("responsibility") or ""
        ).strip()
        component["technology"] = str(
            component.get("technology") or ""
        ).strip()
        component["rationale"] = str(
            component.get("rationale") or ""
        ).strip()
        component["requirement_ids"] = sorted(normalized_ids)

        status = str(component.get("decision_status") or "proposed").lower()
        if status not in {"required", "proposed", "pending_confirmation"}:
            status = "proposed"
        component["decision_status"] = status

        evidence = component.get("implementation_evidence", "")
        if isinstance(evidence, (list, tuple)):
            evidence = "; ".join(str(value) for value in evidence)
        component["implementation_evidence"] = str(evidence or "").strip()

        assumptions = component.get("assumptions", [])
        if isinstance(assumptions, str):
            assumptions = [assumptions] if assumptions.strip() else []
        elif not isinstance(assumptions, (list, tuple, set)):
            assumptions = []

        component["assumptions"] = [
            str(value).strip()
            for value in assumptions
            if value is not None and str(value).strip()
        ]

        # Keep source evidence separate from implementation evidence.
        # Do not replace the model's explanation of how a component works.
        source_lines = []
        for requirement_id in component["requirement_ids"]:
            item = requirement_by_id[requirement_id]
            description = str(item.get("description") or "").strip()
            evidence_text = str(item.get("evidence") or "").strip()
            source_text = evidence_text or description
            if source_text:
                source_lines.append(f"{requirement_id}: {source_text}")

        if source_lines:
            component["source_requirement_evidence"] = source_lines
        else:
            component.pop("source_requirement_evidence", None)

        # Complete the schema without fabricating substantive content.
        component.setdefault("implementation_evidence", "")
        components.append(component)
        seen_names.add(name.casefold())

    # Report coverage gaps honestly. This register is not an implementation
    # component and never assigns a requirement to an unrelated component.
    if requirement_by_id:
        mapped_ids = {
            requirement_id
            for component in components
            for requirement_id in component.get("requirement_ids", [])
        }

        register_lines = []
        for requirement_id in sorted(valid_ids):
            item = requirement_by_id[requirement_id]
            description = str(item.get("description") or "").strip()
            status = "Mapped" if requirement_id in mapped_ids else "UNMAPPED"
            register_lines.append(
                f"{requirement_id} [{status}]: {description}"
            )

        components.append({
            "name": "RFP Requirement Traceability Register",
            "responsibility": (
                "Coverage index only. It records source requirements and "
                "whether the proposed architecture explicitly maps them. "
                + " ".join(register_lines)
            ),
            "technology": "Architecture traceability record",
            "rationale": (
                "Makes missing requirement mappings visible without "
                "inventing implementation components."
            ),
            "requirement_ids": [],
            "decision_status": "proposed",
            "implementation_evidence": (
                "Requirement descriptions are taken from the validated "
                "requirements analysis. This register is not implementation proof."
            ),
            "assumptions": [],
        })

    result["components"] = components
    return result

def validate_risk_evidence(source_text: str, risks_data: dict) -> dict:
    """
    Preserve risk analysis without inserting sample-RFP-specific risks,
    descriptions, evidence anchors, categories or mitigation plans.

    The risk agent is responsible for deriving each risk from the actual
    RFP and proposed architecture. This function only normalizes shape.
    """
    result = dict(risks_data)
    raw_risks = result.get("risks", [])

    if not isinstance(raw_risks, list):
        raw_risks = []

    validated_risks = []

    for original in raw_risks:
        if not isinstance(original, dict):
            continue

        risk = dict(original)

        required_fields = (
            "risk_id",
            "category",
            "description",
            "likelihood",
            "impact",
            "mitigation",
            "evidence_or_assumption",
        )
        missing_fields = [
            field for field in required_fields
            if field not in risk or risk[field] is None
            or not str(risk[field]).strip()
        ]
        if missing_fields:
            raise ValueError(
                "Risk record is incomplete; missing or empty fields: "
                + ", ".join(missing_fields)
            )

        for field in required_fields:
            risk[field] = str(risk[field]).strip()

        # No category-specific mitigation is appended here.
        # No source quotation is manufactured or inserted.
        validated_risks.append(risk)

    result["risks"] = validated_risks
    return result

def reconcile_verified_review_findings(
    review_data: dict,
    source_text: str,
    architecture: dict,
    risks: dict,
    requirements: dict | None = None,
) -> dict:
    """
    Remove objectively invalid reviewer findings without inventing approval.

    This deterministic layer rejects phantom source IDs, references to the
    traceability register as an implementation component, explicit
    self-contradictions, unknown risk IDs, and duplicate findings.

    It does not decide whether a proposed component semantically satisfies
    a requirement. That remains the independent reviewer's responsibility.
    """

    import re

    result = dict(review_data)
    register_name = "rfp requirement traceability register"


    def normalized_evidence(value):
        import re
        return re.sub(r"\s+", " ", str(value or "").casefold()).strip()

    def record_text(record):
        if isinstance(record, dict):
            return " ".join(
                str(value)
                for value in record.values()
                if isinstance(value, (str, int, float))
            )
        return str(record or "")

    requirement_records = (
        requirements.get("requirements", [])
        if isinstance(requirements, dict)
        else []
    )
    requirement_by_id = {
        str(item.get("requirement_id", "")).strip().upper(): item
        for item in requirement_records
        if isinstance(item, dict) and item.get("requirement_id")
    }

    component_records = (
        architecture.get("components", [])
        if isinstance(architecture, dict)
        else []
    )
    component_by_name = {
        normalized_evidence(item.get("name")): item
        for item in component_records
        if isinstance(item, dict) and item.get("name")
    }

    risk_records = risks.get("risks", []) if isinstance(risks, dict) else []
    risk_by_id = {
        str(item.get("risk_id", "")).strip().upper(): item
        for item in risk_records
        if isinstance(item, dict) and item.get("risk_id")
    }

    def structured_evidence_is_valid(finding):
        evidence_items = finding.get("source_evidence")
        if not isinstance(evidence_items, list) or not evidence_items:
            return False

        for evidence in evidence_items:
            if not isinstance(evidence, dict):
                return False

            source_type = evidence.get("source_type")
            reference = str(evidence.get("source_reference", "")).strip()
            excerpt = str(evidence.get("evidence_excerpt", "")).strip()

            if not reference or not excerpt:
                return False

            if source_type == "requirement":
                record = requirement_by_id.get(reference.upper())
                if record is None:
                    return False
                authoritative_text = record_text(record)

            elif source_type == "architecture_component":
                if normalized_evidence(reference) == register_name:
                    return False
                record = component_by_name.get(normalized_evidence(reference))
                if record is None:
                    return False
                authoritative_text = record_text(record)

            elif source_type == "risk":
                record = risk_by_id.get(reference.upper())
                if record is None:
                    return False
                authoritative_text = record_text(record)

            elif source_type == "cross_section":
                # Cross-section evidence must still quote supplied material.
                # It is checked against the combined authoritative records.
                if reference.casefold() != "provided_sources":
                    return False
                authoritative_text = " ".join(
                    [source_text]
                    + [record_text(item) for item in requirement_records]
                    + [record_text(item) for item in component_records]
                    + [record_text(item) for item in risk_records]
                )

            else:
                return False

            if normalized_evidence(excerpt) not in normalized_evidence(
                authoritative_text
            ):
                return False

        return True

    findings = result.get("findings")
    if isinstance(findings, list):
        verified_findings = [
            finding
            for finding in findings
            if isinstance(finding, dict)
            and structured_evidence_is_valid(finding)
        ]
        result["rejected_findings_count"] = (
            len(findings) - len(verified_findings)
        )
        result["findings"] = verified_findings
    else:
        result["rejected_findings_count"] = 0

    source_ids = {
        value.upper()
        for value in re.findall(r"\b(?:N?FR)-\d+\b", source_text, re.I)
    }

    actual_risks = risks.get("risks", []) if isinstance(risks, dict) else []
    risk_ids = {
        str(item.get("risk_id", "")).strip().upper()
        for item in actual_risks
        if isinstance(item, dict) and item.get("risk_id")
    }


    def finding_text(item):
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            return " ".join(
                str(value)
                for value in item.values()
                if isinstance(value, (str, int, float))
            )
        return str(item)

    def normalized(value):
        return re.sub(r"\s+", " ", str(value or "").strip().lower())

    def is_invalid(item):
        text = finding_text(item)
        lowered = normalized(text)

        # The register is a coverage index, never an implementation component.
        if register_name in lowered:
            return True

        referenced_requirements = {
            value.upper()
            for value in re.findall(r"\b(?:N?FR)-\d+\b", text, re.I)
        }
        if referenced_requirements and not referenced_requirements.issubset(source_ids):
            return True

        referenced_risks = {
            value.upper()
            for value in re.findall(r"\bRISK-\d+\b", text, re.I)
        }
        if referenced_risks and not referenced_risks.issubset(risk_ids):
            return True

        if isinstance(item, dict):
            gap = normalized(item.get("gap", ""))
            description = normalized(item.get("description", ""))
            consequence = normalized(item.get("consequence", ""))

            # A finding cannot simultaneously claim a gap and explicitly
            # state that the requirement is fully addressed.
            if gap in {"none", "no gap", "null", "n/a"}:
                return True

            combined = f"{description} {consequence}"
            if (
                re.search(r"\bfully addressed\b", combined)
                and not re.search(r"\bnot fully addressed\b", combined)
            ):
                return True

        return False

    def deduplicate(items, *, recommendations=False):
        if not isinstance(items, list):
            items = [items] if items else []

        kept = []
        seen = set()

        for item in items:
            if is_invalid(item):
                continue

            text = finding_text(item)
            requirement_ids = tuple(sorted({
                value.upper()
                for value in re.findall(r"\b(?:N?FR)-\d+\b", text, re.I)
            }))
            risk_refs = tuple(sorted({
                value.upper()
                for value in re.findall(r"\bRISK-\d+\b", text, re.I)
            }))

            if isinstance(item, dict):
                gap = normalized(item.get("gap", ""))
                description = normalized(item.get("description", ""))
            else:
                gap = ""
                description = normalized(text)

            if recommendations:
                key = (requirement_ids, risk_refs, description)
            elif requirement_ids or risk_refs:
                key = (requirement_ids, risk_refs, gap or description)
            else:
                key = (description,)

            if key in seen:
                continue

            seen.add(key)
            kept.append(item)

        return kept

    result["issues"] = deduplicate(result.get("issues", []))
    result["recommendations"] = deduplicate(
        result.get("recommendations", []),
        recommendations=True,
    )

    # The reviewer's score and approval decision are deliberately untouched.
    return result

def get_review_feedback(state: RFPState) -> str:
    """Serialize structured reviewer findings for downstream agents."""

    review = state.get("review", {})

    if not isinstance(review, dict) or not review:
        return ""

    findings = review.get("findings", [])
    if not isinstance(findings, list):
        findings = []

    # Retain compatibility with historical review records.
    payload = {
        "findings": findings,
        "legacy_issues": review.get("issues", []),
        "legacy_recommendations": review.get("recommendations", []),
    }

    return (
        "Structured reviewer findings and linked correction approaches: "
        + json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )
    )


def requirements_node(state: RFPState):
    # The original RFP is the sole source of requirement evidence.
    # Reviewer feedback must never be injected into source extraction.
    result = analyze_requirements(
        state["source_text"],
        ""
    )

    validated = validate_requirements_against_source(
        state["source_text"],
        result.model_dump()
    )

    return {"requirements": validated}


def architecture_node(state: RFPState):
    result = design_solution(
        state["requirements"],
        get_review_feedback(state)
    )

    architecture = ensure_architecture_traceability(
        result.model_dump(),
        state["requirements"],
    )

    # A prior review means this architecture pass is an actual revision.
    # Count revision cycles here, not rejected reviews in critic_node.
    revision_count = state.get("revision_count", 0)
    if state.get("review"):
        revision_count += 1

    return {
        "architecture": architecture,
        "revision_count": revision_count,
    }


def risk_node(state: RFPState):
    # Risk evidence comes from the RFP and validated solution artifacts,
    # never from reviewer prose.
    result = analyze_risks(
        state["source_text"],
        state["requirements"],
        state["architecture"],
        get_review_feedback(state)
    )

    risks = validate_risk_evidence(
        state["source_text"],
        result.model_dump(),
    )

    return {"risks": risks}


def critic_node(state: RFPState):
    result = review_solution(
        state["source_text"],
        state["requirements"],
        state["architecture"],
        state["risks"]
    )

    review_data = reconcile_verified_review_findings(
        result.model_dump(),
        state["source_text"],
        state["architecture"],
        state["risks"],
        requirements=state["requirements"],
    )
    # Recalculate approval after evidence reconciliation.
    score = review_data.get("score")
    approved = (
        isinstance(score, int)
        and not isinstance(score, bool)
        and score >= 85
        and not review_data.get("findings")
        and review_data.get("rejected_findings_count", 0) == 0
        and not review_data.get("issues")
        and review_data.get("evidence_coverage") == "Complete"
    )
    review_data["approved"] = approved
    revision_count = state.get("revision_count", 0)

    # Keep an immutable-in-practice snapshot of every reviewer decision.
    # The current review remains available in "review"; this history makes
    # the full revision process auditable after workflow completion.
    review_history = list(state.get("review_history", []))
    review_history.append({
        "review_number": len(review_history) + 1,
        "revision_count": revision_count,
        "score": review_data.get("score"),
        "approved": approved,
        "evidence_coverage": review_data.get("evidence_coverage"),
        "score_breakdown": review_data.get("score_breakdown", {}),
        "findings": list(review_data.get("findings", [])),
        "rejected_findings_count": review_data.get(
            "rejected_findings_count", 0
        ),
        # Preserve legacy fields for historical compatibility.
        "issues": list(review_data.get("issues", [])),
        "recommendations": list(review_data.get("recommendations", [])),
    })

    return {
        "review": review_data,
        "review_history": review_history,
        "revision_count": revision_count,
        "final_status": (
            "approved"
            if approved
            else "needs_revision"
        )
    }


def route_after_critic(state: RFPState) -> str:
    review = state["review"]

    if review["approved"]:
        return "finish"

    if state["revision_count"] < 2:
        return "revise"

    return "finish"


def build_rfp_graph():
    graph = StateGraph(RFPState)

    graph.add_node("requirements", requirements_node)
    graph.add_node("architecture", architecture_node)
    graph.add_node("risk", risk_node)
    graph.add_node("critic", critic_node)

    graph.add_edge(START, "requirements")
    graph.add_edge("requirements", "architecture")
    graph.add_edge("architecture", "risk")
    graph.add_edge("risk", "critic")

    graph.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "revise": "architecture",
            "finish": END
        }
    )

    return graph.compile()


def classify_rfp_document(source_text: str) -> str:
    """Return accepted, review, or reject using conservative source signals."""
    text = source_text.strip()
    if not text:
        return "reject"

    # Common RFP vocabulary, evaluated against the original extracted text.
    patterns = (
        r"request for proposal",
        r"request for tender",
        r"invitation to tender",
        r"invitation to bid",
        r"statement of work",
        r"scope of work",
        r"terms of reference",
        r"proposal submission",
        r"submission deadline",
        r"evaluation criteria",
        r"mandatory requirements",
        r"vendor response",
        r"procurement",
        r"solicitation",
    )
    hits = sum(bool(re.search(pattern, text, re.I)) for pattern in patterns)

    # Numbered FR/NFR requirements are useful signals, but not sufficient alone.
    requirement_ids = len(re.findall(
        r"(?im)^\s*(?:FR|NFR|REQ|SR)-\d+\s*[:.)-]",
        text
    ))

    if hits >= 2 or (hits >= 1 and requirement_ids >= 1):
        return "accepted"

    # Clearly unrelated form/report/case documents should not enter RFP analysis.
    unrelated = (
        r"collision report",
        r"supplementary statement form",
        r"incident report",
        r"medical record",
        r"bank statement",
        r"invoice",
        r"resume",
        r"curriculum vitae",
        r"police report",
        r"claim form",
    )
    if any(re.search(pattern, text[:12000], re.I) for pattern in unrelated):
        return "reject"

    return "review"


def run_rfp_workflow(source_text: str) -> dict:
    if not source_text.strip():
        raise ValueError("RFP source text cannot be empty.")

    document_status = classify_rfp_document(source_text)
    if document_status == "reject":
        raise ValueError(
            "Unsupported document type: this file does not appear to be an RFP. "
            "Upload a request for proposal, tender, solicitation, or statement "
            "of work containing procurement requirements."
        )
    if document_status == "review":
        raise ValueError(
            "Document type requires review: the source does not contain enough "
            "RFP or procurement signals to safely run the RFP workflow. "
            "Verify that the uploaded file is the original RFP or tender."
        )

    workflow = build_rfp_graph()

    initial_state: RFPState = {
        "source_text": source_text,
        "requirements": {},
        "architecture": {},
        "risks": {},
        "review": {},
        "review_history": [],
        "revision_count": 0,
        "final_status": "processing"
    }

    return workflow.invoke(initial_state)
