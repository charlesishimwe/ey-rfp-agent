from src.workflows.rfp_workflow import get_review_feedback


def test_review_feedback_separates_issues_and_recommendations_with_newline():
    state = {
        "review": {
            "issues": [{"issue": "Correct FR-05 escalation mapping."}],
            "recommendations": [
                {"recommendation": "Add a human escalation design."}
            ],
        }
    }

    feedback = get_review_feedback(state)

    assert "Reviewer issues:" in feedback
    assert "Reviewer recommendations:" in feedback
    assert "\nReviewer recommendations:" in feedback
    assert "\\nReviewer recommendations:" not in feedback
    assert "FR-05" in feedback
    assert "human escalation design" in feedback


def test_empty_review_returns_empty_feedback():
    assert get_review_feedback({"review": {}}) == ""
