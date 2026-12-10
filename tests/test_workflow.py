from src.workflows.rfp_workflow import route_after_critic


def test_approved_review_finishes():
    state = {
        "review": {"approved": True},
        "revision_count": 0,
    }

    assert route_after_critic(state) == "finish"


def test_unapproved_review_requests_revision():
    state = {
        "review": {"approved": False},
        "revision_count": 0,
    }

    assert route_after_critic(state) == "revise"


def test_revision_limit_finishes_workflow():
    state = {
        "review": {"approved": False},
        "revision_count": 2,
    }

    assert route_after_critic(state) == "finish"