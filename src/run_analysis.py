import json
from pathlib import Path
from datetime import datetime, timezone

from src.document_ingestion import load_document
from src.workflows.rfp_workflow import run_rfp_workflow
from src.observability import begin_run, finish_run
from src.evaluation import evaluate_analysis


def main():
    input_file = Path("inputs/sample_rfp.txt")

    print("\n====================================")
    print("       RFPILOT AI")
    print("  MULTI-AGENT RFP ANALYSIS")
    print("====================================")

    print("\n[1/2] Loading RFP document...")

    document = load_document(input_file)

    source_text = "\n\n".join(
        f"[SOURCE PAGE {page.page_number}]\n{page.text}"
        for page in document.pages
    )

    print(f"Document: {document.filename}")
    print(f"Characters: {document.character_count}")
    print(f"Chunks: {len(document.chunks)}")

    print("\n[2/2] Executing multi-agent workflow...")
    print("Agent 1: Requirements Analyst")
    print("Agent 2: Solution Architect")
    print("Agent 3: Risk Analyst")
    print("Agent 4: Critic / Reviewer")

    begin_run()

    try:
        result = run_rfp_workflow(source_text)
    except Exception:
        metrics = finish_run()
        Path("outputs").mkdir(exist_ok=True)
        Path("outputs/latest_observability.json").write_text(
            json.dumps(metrics, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        raise

    metrics = finish_run()

    output = {
        "project": "RFPilot AI",
        "document": {
            "filename": document.filename,
            "document_id": document.document_id,
            "page_count": document.page_count,
        },
        "analysis_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "requirements": result["requirements"],
        "architecture": result["architecture"],
        "risks": result["risks"],
        "review": result["review"],
        "review_history": result.get("review_history", []),
        "revision_count": result["revision_count"],
        "final_status": result["final_status"],
    }

    evaluation = evaluate_analysis(output, source_text)

    output["evaluation"] = evaluation
    output["observability"] = metrics

    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "latest_analysis.json"
    evaluation_file = output_dir / "latest_evaluation.json"
    metrics_file = output_dir / "latest_observability.json"

    output_file.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    evaluation_file.write_text(
        json.dumps(evaluation, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    metrics_file.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n====================================")
    print("          ANALYSIS RESULT")
    print("====================================")
    print("Status:", result["final_status"])
    print("Reviewer score:", result["review"]["score"])
    print("Revisions:", result["revision_count"])
    print("Requirements:", len(result["requirements"]["requirements"]))
    print("Risks:", len(result["risks"]["risks"]))

    print("\n========== EVALUATION ==========")
    print("Structural score:", evaluation["score_percent"], "%")
    print(
        "Checks passed:",
        evaluation["passed_checks"],
        "/",
        evaluation["total_applicable_checks"],
    )

    print("\n========== OBSERVABILITY ==========")
    print("LLM calls:", metrics["llm_call_count"])
    print("Successful calls:", metrics["successful_llm_calls"])
    print("Failed calls:", metrics["failed_llm_calls"])
    print("Workflow latency:", metrics["total_workflow_latency_ms"], "ms")
    print("Input tokens:", metrics["input_tokens"])
    print("Output tokens:", metrics["output_tokens"])
    print("Local API cost: $0.00")

    print("\n========== OUTPUT FILES ==========")
    print("Analysis:", output_file)
    print("Evaluation:", evaluation_file)
    print("Observability:", metrics_file)
    print("\nAnalysis complete.")


if __name__ == "__main__":
    main()
