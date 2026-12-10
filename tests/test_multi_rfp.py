import json

from src import multi_rfp


def fake_document(path):
    class Page:
        page_number = 1
        text = f"Source content for {path.name}. FR-01"

    class Document:
        filename = path.name
        document_id = f"hash-{path.stem}"
        file_type = "txt"
        page_count = 1
        character_count = len(Page.text)
        chunks = [object()]
        pages = [Page()]

    return Document()


def fake_workflow(source_text):
    return {
        "requirements": {"requirements": [{"id": "FR-01"}]},
        "architecture": {"components": [{"name": "Test component"}]},
        "risks": {"risks": [{"risk_id": "RISK-001"}]},
        "review": {"score": 80, "approved": False},
        "review_history": [
            {
                "review_number": 1,
                "revision_count": 0,
                "score": 70,
                "approved": False,
                "evidence_coverage": "Partial",
                "score_breakdown": {},
                "issues": ["Missing evidence"],
                "recommendations": ["Add traceability"],
            },
            {
                "review_number": 2,
                "revision_count": 1,
                "score": 80,
                "approved": False,
                "evidence_coverage": "Partial",
                "score_breakdown": {},
                "issues": ["Architecture gap"],
                "recommendations": ["Address architecture gap"],
            },
        ],
        "revision_count": 1,
        "final_status": "needs_revision",
    }


def fake_evaluation(analysis, source_text):
    return {
        "score_percent": 100,
        "passed_checks": 7,
        "total_applicable_checks": 7,
    }


def setup_fakes(monkeypatch):
    monkeypatch.setattr(
        multi_rfp, "load_document", fake_document
    )
    monkeypatch.setattr(
        multi_rfp, "run_rfp_workflow", fake_workflow
    )
    monkeypatch.setattr(
        multi_rfp, "evaluate_analysis", fake_evaluation
    )
    monkeypatch.setattr(multi_rfp, "begin_run", lambda: None)
    monkeypatch.setattr(
        multi_rfp,
        "finish_run",
        lambda: {
            "llm_call_count": 4,
            "total_workflow_latency_ms": 100,
        },
    )


def test_multiple_rfps_get_separate_reports(tmp_path, monkeypatch):
    setup_fakes(monkeypatch)

    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("First RFP")
    second.write_text("Second RFP")

    summary = multi_rfp.run_multi_rfp(
        [first, second],
        tmp_path / "batch",
    )

    assert summary["total_documents"] == 2
    assert summary["completed"] == 2
    assert summary["failed"] == 0
    assert summary["status"] == "completed"
    assert summary["average_reviewer_score"] == 80

    first_report = summary["results"][0]["analysis_file"]
    second_report = summary["results"][1]["analysis_file"]

    assert first_report != second_report
    first_data = json.loads(open(first_report).read())
    second_data = json.loads(open(second_report).read())

    assert first_data["document"]["filename"] == "first.txt"
    assert second_data["document"]["filename"] == "second.txt"
    assert len(first_data["review_history"]) == 2
    assert first_data["review_history"][0]["score"] == 70
    assert first_data["review_history"][1]["score"] == 80
    assert first_data["revision_count"] == 1

    assert (tmp_path / "batch" / "batch_summary.json").exists()


def test_one_failed_rfp_does_not_stop_other_documents(
    tmp_path, monkeypatch
):
    setup_fakes(monkeypatch)

    original_loader = multi_rfp.load_document

    def loader(path):
        if path.name == "bad.txt":
            raise ValueError("Invalid test document")
        return original_loader(path)

    monkeypatch.setattr(multi_rfp, "load_document", loader)

    bad = tmp_path / "bad.txt"
    good = tmp_path / "good.txt"
    bad.write_text("Bad RFP")
    good.write_text("Good RFP")

    summary = multi_rfp.run_multi_rfp(
        [bad, good],
        tmp_path / "batch",
    )

    assert summary["total_documents"] == 2
    assert summary["failed"] == 1
    assert summary["completed"] == 1
    assert summary["status"] == "partial_failure"
    assert summary["results"][0]["result"] == "failed"
    assert summary["results"][1]["result"] == "completed"


def test_empty_batch_is_rejected(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="at least one"):
        multi_rfp.run_multi_rfp([], tmp_path / "batch")


def test_workflow_agent_failure_does_not_stop_next_rfp(
    tmp_path, monkeypatch
):
    setup_fakes(monkeypatch)

    def workflow_with_one_agent_failure(source_text):
        if "bad.txt" in source_text:
            raise RuntimeError("Simulated agent execution failure")
        return fake_workflow(source_text)

    monkeypatch.setattr(
        multi_rfp,
        "run_rfp_workflow",
        workflow_with_one_agent_failure,
    )

    bad = tmp_path / "bad.txt"
    good = tmp_path / "good.txt"
    bad.write_text("Bad RFP")
    good.write_text("Good RFP")

    summary = multi_rfp.run_multi_rfp(
        [bad, good],
        tmp_path / "batch-agent-failure",
    )

    assert summary["total_documents"] == 2
    assert summary["failed"] == 1
    assert summary["completed"] == 1
    assert summary["status"] == "partial_failure"
    assert summary["results"][0]["result"] == "failed"
    assert summary["results"][1]["result"] == "completed"

    batch_summary = (
        tmp_path / "batch-agent-failure" / "batch_summary.json"
    )
    assert batch_summary.exists()

    import json

    persisted = json.loads(batch_summary.read_text())
    assert persisted["total_documents"] == 2
    assert persisted["failed"] == 1
    assert persisted["completed"] == 1


def test_all_failed_batch_has_failed_status(tmp_path, monkeypatch):
    setup_fakes(monkeypatch)

    def failing_loader(path):
        raise ValueError("Controlled ingestion failure")

    monkeypatch.setattr(multi_rfp, "load_document", failing_loader)

    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("First RFP")
    second.write_text("Second RFP")

    summary = multi_rfp.run_multi_rfp(
        [first, second],
        tmp_path / "all-failed-batch",
    )

    assert summary["status"] == "failed"
    assert summary["total_documents"] == 2
    assert summary["completed"] == 0
    assert summary["failed"] == 2
    assert summary["pending"] == 0
