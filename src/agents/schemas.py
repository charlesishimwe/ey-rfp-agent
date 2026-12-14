from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Requirement(BaseModel):
    requirement_id: str
    category: Literal[
        "functional",
        "non_functional",
        "technical",
        "business"
    ]
    description: str
    priority: Literal["high", "medium", "low"]
    evidence: str
    source_page: int = Field(ge=1, strict=True)

    @field_validator(
        "requirement_id",
        "description",
        "evidence",
        mode="before",
    )
    @classmethod
    def reject_blank_requirement_text(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Requirement text fields must not be blank.")
        return value


class RequirementsOutput(BaseModel):
    project_name: str
    objective: str
    requirements: list[Requirement]
    assumptions: list[str]


class ArchitectureComponent(BaseModel):
    name: str
    responsibility: str
    technology: str
    rationale: str
    requirement_ids: list[str] = Field(default_factory=list)
    decision_status: Literal[
        "required",
        "proposed",
        "pending_confirmation"
    ] = "proposed"
    implementation_evidence: str = ""
    assumptions: list[str] = Field(default_factory=list)
    source_requirement_evidence: list[str] = Field(default_factory=list)
    boundaries: list[str] = Field(default_factory=list)
    interfaces: list[str] = Field(default_factory=list)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    data_flow: list[str] = Field(default_factory=list)
    security_controls: list[str] = Field(default_factory=list)
    reliability_and_failure_handling: list[str] = Field(default_factory=list)
    operational_considerations: list[str] = Field(default_factory=list)

    @field_validator(
        "name", "responsibility", "technology", "rationale",
        mode="before",
    )
    @classmethod
    def reject_blank_or_placeholder_architecture_text(cls, value, info):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Architecture component {info.field_name} must contain "
                "substantive text; blank or missing fields are not accepted."
            )
        value = value.strip()
        placeholders = (
            "requires confirmation during solution design",
            "to be selected during technical design",
            "requires validation during solution design",
        )
        if any(marker in value.lower() for marker in placeholders):
            raise ValueError(
                f"Architecture component {info.field_name} contains "
                "generic placeholder text."
            )
        return value


class ArchitectureOutput(BaseModel):
    solution_overview: str
    components: list[ArchitectureComponent]
    implementation_phases: list[str]
    design_tradeoffs: list[str]

    @field_validator("solution_overview", mode="before")
    @classmethod
    def reject_blank_architecture_overview(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Architecture solution_overview must not be blank.")
        if "requires confirmation during design" in value.lower():
            raise ValueError("Architecture overview contains generic placeholder text.")
        return value.strip()


class Risk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_id: str
    category: str
    description: str
    likelihood: Literal["high", "medium", "low"]
    impact: Literal["high", "medium", "low"]
    mitigation: str
    evidence_or_assumption: str

    @field_validator("likelihood", "impact", mode="before")
    @classmethod
    def normalize_risk_enum_text(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("*", mode="before")
    @classmethod
    def reject_blank_risk_text(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Risk text fields must not be blank.")
        return value


class RiskOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risks: list[Risk]


class ReviewScoreBreakdown(BaseModel):
    requirements_coverage: int = Field(ge=0, le=25)
    evidence_traceability: int = Field(ge=0, le=25)
    architecture_quality: int = Field(ge=0, le=20)
    risk_analysis_quality: int = Field(ge=0, le=15)
    internal_consistency: int = Field(ge=0, le=10)
    assumptions_transparency: int = Field(ge=0, le=5)


class ReviewEvidence(BaseModel):
    """A source-grounded evidence reference used by one review finding."""

    model_config = ConfigDict(extra="forbid")

    source_type: Literal[
        "requirement",
        "architecture_component",
        "risk",
        "cross_section",
    ]
    source_reference: str
    evidence_excerpt: str

    @field_validator("source_reference", "evidence_excerpt", mode="before")
    @classmethod
    def reject_blank_evidence_fields(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Evidence references and excerpts must not be blank.")
        return value.strip()


class ReviewFinding(BaseModel):
    """One evidence-grounded review finding with two linked corrections."""

    model_config = ConfigDict(extra="forbid")

    finding_id: str | None = None
    category: Literal[
        "requirements_coverage",
        "evidence_traceability",
        "architecture_quality",
        "risk_analysis_quality",
        "internal_consistency",
        "assumptions_transparency",
    ]
    description: str
    source_evidence: list[ReviewEvidence] = Field(min_length=1)
    evidence_observed: str
    consequence: str
    correction_approaches: list[str] = Field(min_length=2, max_length=2)

    @field_validator(
        "finding_id",
        "description",
        "evidence_observed",
        "consequence",
        mode="before",
    )
    @classmethod
    def reject_blank_finding_text(cls, value):
        if value is None:
            return value
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Finding text fields must not be blank.")
        return value.strip()

    @field_validator("correction_approaches", mode="before")
    @classmethod
    def validate_correction_approaches(cls, value):
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError(
                "Each finding must contain exactly two correction approaches."
            )

        normalized = []
        for approach in value:
            if not isinstance(approach, str) or not approach.strip():
                raise ValueError(
                    "Correction approaches must be nonblank strings."
                )
            normalized.append(approach.strip())

        comparison = [" ".join(item.casefold().split()) for item in normalized]
        if comparison[0] == comparison[1]:
            raise ValueError(
                "The two correction approaches must be distinct."
            )
        return normalized


class ReviewOutput(BaseModel):
    approved: bool
    score: int | None = None
    findings: list[ReviewFinding] = Field(
        default_factory=list,
        max_length=14,
    )
    # Transitional compatibility fields. New reviews should omit these.
    issues: list[str | dict] = Field(default_factory=list, max_length=8)
    recommendations: list[str | dict] = Field(
        default_factory=list,
        max_length=8,
    )
    evidence_coverage: str
    score_breakdown: ReviewScoreBreakdown

    @field_validator("score", mode="before")
    @classmethod
    def validate_score(cls, value):
        if value is None:
            return value
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Score must be an integer or null before finalization.")
        if not 0 <= value <= 100:
            raise ValueError("Score must be between 0 and 100.")
        return value
