from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PreliminarySignals(BaseModel):
    """Exact, validated signal categories used by preliminary screening."""

    model_config = ConfigDict(extra="forbid")

    requirements: int = Field(ge=0)
    deadlines: int = Field(ge=0)
    security_privacy: int = Field(ge=0)
    evaluation_criteria: int = Field(ge=0)


class PreliminaryAssessment(BaseModel):
    """Validated output contract for the fast preliminary RFP screening."""

    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1)
    file_type: str = Field(min_length=1)
    readable: bool
    pages: int | None = Field(ge=0)
    pages_checked: int | str
    characters: int = Field(ge=0)
    characters_checked: int = Field(ge=0)

    signals: PreliminarySignals
    requirements_signals: int = Field(ge=0)
    deadline_signals: int = Field(ge=0)
    security_signals: int = Field(ge=0)
    evaluation_signals: int = Field(ge=0)

    findings: list[str]
    warnings: list[str]
    elapsed_seconds: float = Field(ge=0)
    status: Literal["ready", "needs_review"]

    @model_validator(mode="after")
    def validate_assessment_consistency(self):
        expected_metrics = {
            "requirements_signals": self.signals.requirements,
            "deadline_signals": self.signals.deadlines,
            "security_signals": self.signals.security_privacy,
            "evaluation_signals": self.signals.evaluation_criteria,
        }

        for field, expected in expected_metrics.items():
            if getattr(self, field) != expected:
                raise ValueError(
                    f"{field} must match signals value ({expected})"
                )

        if self.characters != self.characters_checked:
            raise ValueError(
                "characters_checked must match characters"
            )

        expected_status = "ready" if self.readable else "needs_review"
        if self.status != expected_status:
            raise ValueError(
                f"status must be {expected_status!r} when readable={self.readable}"
            )

        if self.pages is not None and self.pages_checked != self.pages:
            raise ValueError(
                "pages_checked must match pages when page count is available"
            )

        return self
