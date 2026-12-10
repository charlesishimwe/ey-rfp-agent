import json
import re
from datetime import datetime, timezone


def _dict(value):
    return value if isinstance(value, dict) else {}


def _list(data, key):
    value = _dict(data).get(key, [])
    return value if isinstance(value, list) else []


def evaluate_analysis(analysis, source_text):
    requirements = _dict(analysis.get("requirements"))
    architecture = _dict(analysis.get("architecture"))
    risks = _dict(analysis.get("risks"))
    review = _dict(analysis.get("review"))

    requirement_items = _list(requirements, "requirements")
    components = _list(architecture, "components")
    risk_items = _list(risks, "risks")

    checks = []

    def add_check(name, passed, detail, applicable=True):
        checks.append({
            "name": name,
            "passed": bool(passed) if applicable else None,
            "applicable": applicable,
            "detail": detail,
        })

    add_check(
        "requirements_extracted",
        len(requirement_items) > 0,
        f"{len(requirement_items)} requirements extracted"
    )

    add_check(
        "architecture_present",
        len(components) > 0,
        f"{len(components)} architecture components identified"
    )

    add_check(
        "risks_identified",
        len(risk_items) > 0,
        f"{len(risk_items)} risks identified"
    )

    review_complete = (
        "approved" in review and "score" in review
    )
    add_check(
        "review_decision_present",
        review_complete,
        "Reviewer decision and score are present"
        if review_complete else "Reviewer decision or score is missing"
    )

    status = analysis.get("final_status")
    approved = review.get("approved")
    status_consistent = (
        (status == "approved" and approved is True)
        or (status == "needs_revision" and approved is False)
    )
    add_check(
        "review_status_consistency",
        status_consistent,
        f"Workflow status={status}; reviewer approved={approved}",
        applicable=review_complete,
    )

    # Extraction coverage must be based on extracted requirement records,
    # not incidental references in architecture or reviewer commentary.
    identifier_pattern = r"\b(?:NFR|FR|TR|BR)-\d+\b"

    source_ids = {
        value.upper()
        for value in re.findall(identifier_pattern, source_text, re.I)
    }

    extracted_ids = set()
    for item in requirement_items:
        if not isinstance(item, dict):
            continue

        raw_id = item.get("requirement_id") or item.get("id")
        if raw_id is None:
            continue

        extracted_ids.update(
            value.upper()
            for value in re.findall(
                identifier_pattern, str(raw_id), re.I
            )
        )

    # Keep scanning the complete output for unsupported/phantom identifiers.
    serialized = json.dumps(analysis, ensure_ascii=False)
    output_ids = {
        value.upper()
        for value in re.findall(identifier_pattern, serialized, re.I)
    }

    grounded_ids = source_ids.intersection(extracted_ids)
    phantom_ids = output_ids - source_ids

    add_check(
        "source_requirement_traceability",
        len(grounded_ids) == len(source_ids),
        (
            f"{len(grounded_ids)} of {len(source_ids)} source IDs "
            "appear in extracted requirement records"
        ),
        applicable=bool(source_ids),
    )

    add_check(
        "no_phantom_requirement_ids",
        len(phantom_ids) == 0,
        (
            "No unsupported requirement IDs found"
            if not phantom_ids
            else f"Unsupported IDs: {sorted(phantom_ids)}"
        ),
        applicable=bool(output_ids),
    )

    applicable = [c for c in checks if c["applicable"]]
    passed = [c for c in applicable if c["passed"] is True]

    score = round(
        100 * len(passed) / len(applicable), 1
    ) if applicable else None

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "deterministic structural and consistency checks",
        "score_percent": score,
        "passed_checks": len(passed),
        "total_applicable_checks": len(applicable),
        "requirements_count": len(requirement_items),
        "architecture_components_count": len(components),
        "risks_count": len(risk_items),
        "source_requirement_ids": sorted(source_ids),
        "extracted_requirement_ids": sorted(extracted_ids),
        "grounded_requirement_ids": sorted(grounded_ids),
        "unsupported_requirement_ids": sorted(phantom_ids),
        "checks": checks,
        "limitations": (
            "This evaluation measures structural completeness and "
            "consistency. It is not a human-verified semantic quality "
            "score or proof that the proposed solution is correct."
        ),
    }
