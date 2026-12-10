from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PreliminaryAssessment(BaseModel):
    """Validated output contract for the fast preliminary RFP screening."""

    model_config = ConfigDict(extra="forbid")

    filename: str
    file_type: str
    readable: bool
    pages: int | None
    pages_checked: int | str
    characters: int = Field(ge=0)
    characters_checked: int = Field(ge=0)

    signals: dict[str, int]
    requirements_signals: int = Field(ge=0)
    deadline_signals: int = Field(ge=0)
    security_signals: int = Field(ge=0)
    evaluation_signals: int = Field(ge=0)

    findings: list[str]
    warnings: list[str]
    elapsed_seconds: float = Field(ge=0)
    status: Literal["ready", "needs_review"]
