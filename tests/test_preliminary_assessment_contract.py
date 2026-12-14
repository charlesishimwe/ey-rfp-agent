import pytest
from pydantic import ValidationError

from src.assessment_contract import PreliminaryAssessment


@pytest.fixture
def valid_assessment():
    return {
        "filename": "sample-rfp.txt",
        "file_type": "TXT",
        "readable": True,
        "pages": None,
        "pages_checked": "Deferred to full analysis",
        "characters": 1200,
        "characters_checked": 1200,
        "signals": {
            "requirements": 4,
            "deadlines": 2,
            "security_privacy": 3,
            "evaluation_criteria": 1,
        },
        "requirements_signals": 4,
        "deadline_signals": 2,
        "security_signals": 3,
        "evaluation_signals": 1,
        "findings": ["TXT file received and text sample screened."],
        "warnings": [],
        "elapsed_seconds": 0.12,
        "status": "ready",
    }


def test_valid_assessment_has_all_four_signal_metrics(valid_assessment):
    result = PreliminaryAssessment.model_validate(valid_assessment)
    assert result.requirements_signals == 4
    assert result.deadline_signals == 2
    assert result.security_signals == 3
    assert result.evaluation_signals == 1


@pytest.mark.parametrize(
    "field",
    [
        "filename",
        "file_type",
        "readable",
        "pages",
        "pages_checked",
        "characters",
        "characters_checked",
        "signals",
        "requirements_signals",
        "deadline_signals",
        "security_signals",
        "evaluation_signals",
        "findings",
        "warnings",
        "elapsed_seconds",
        "status",
    ],
)
def test_missing_required_assessment_field_is_rejected(valid_assessment, field):
    incomplete = dict(valid_assessment)
    incomplete.pop(field)

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(incomplete)


def test_unknown_assessment_field_is_rejected(valid_assessment):
    invalid = {**valid_assessment, "unexpected_metric": 99}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("requirements_signals", -1),
        ("deadline_signals", -1),
        ("security_signals", -1),
        ("evaluation_signals", -1),
        ("characters", -1),
        ("characters_checked", -1),
        ("elapsed_seconds", -0.1),
    ],
)
def test_negative_assessment_metrics_are_rejected(valid_assessment, field, value):
    invalid = {**valid_assessment, field: value}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


def test_valid_assessment_can_be_serialized(valid_assessment):
    result = PreliminaryAssessment.model_validate(valid_assessment).model_dump()

    assert result["deadline_signals"] == 2
    assert result["security_signals"] == 3
    assert result["evaluation_signals"] == 1
    assert result["status"] == "ready"


def test_nested_signal_categories_reject_unknown_keys(valid_assessment):
    invalid = {
        **valid_assessment,
        "signals": {
            **valid_assessment["signals"],
            "unverified_category": 3,
        },
    }

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


def test_nested_signal_categories_reject_missing_keys(valid_assessment):
    invalid_signals = dict(valid_assessment["signals"])
    invalid_signals.pop("deadlines")
    invalid = {**valid_assessment, "signals": invalid_signals}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


def test_nested_signal_categories_reject_negative_values(valid_assessment):
    invalid_signals = {
        **valid_assessment["signals"],
        "deadlines": -1,
    }
    invalid = {**valid_assessment, "signals": invalid_signals}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("requirements_signals", 99),
        ("deadline_signals", 99),
        ("security_signals", 99),
        ("evaluation_signals", 99),
        ("characters_checked", 999),
        ("status", "needs_review"),
    ],
)
def test_inconsistent_assessment_metrics_are_rejected(
    valid_assessment, field, value
):
    invalid = {**valid_assessment, field: value}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


def test_negative_page_count_is_rejected(valid_assessment):
    invalid = {**valid_assessment, "pages": -1}

    with pytest.raises(ValidationError):
        PreliminaryAssessment.model_validate(invalid)


def test_valid_assessment_serializes_nested_signals_as_dictionary(valid_assessment):
    result = PreliminaryAssessment.model_validate(valid_assessment).model_dump()

    assert result["signals"] == valid_assessment["signals"]
    assert isinstance(result["signals"], dict)
