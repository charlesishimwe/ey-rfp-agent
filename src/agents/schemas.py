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
    source_page: int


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
    implementation_evidence: str = (
        "Not explicitly established by the source RFP; validate during design."
    )
    assumptions: list[str] = Field(default_factory=list)
    source_requirement_evidence: list[str] = Field(default_factory=list)


class ArchitectureOutput(BaseModel):
    solution_overview: str
    components: list[ArchitectureComponent]
    implementation_phases: list[str]
    design_tradeoffs: list[str]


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


class ReviewOutput(BaseModel):
    approved: bool
    score: int | None = None
    issues: list[str | dict] = Field(max_length=8)
    recommendations: list[str | dict] = Field(max_length=8)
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
