from __future__ import annotations

import json
import re
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Any

from src.document_ingestion import load_document
from src.workflows.rfp_workflow import run_rfp_workflow
from src.observability import begin_run, finish_run
from src.evaluation import evaluate_analysis


def _write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary.replace(path)


def analyze_one_rfp(input_path: str | Path, output_dir: str | Path) -> dict:
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    document = load_document(input_path)
    source_text = "\n\n".join(
        f"[SOURCE PAGE {page.page_number}]\n{page.text}"
        for page in document.pages
    )

    if not source_text.strip():
        raise ValueError("The document contains no usable source text.")

    begin_run()
    try:
        result = run_rfp_workflow(source_text)
    except Exception:
        finish_run()
        raise

    metrics = finish_run()

    analysis = {
        "project": "RFPilot AI",
        "document": {
            "filename": document.filename,
            "document_id": document.document_id,
            "file_type": document.file_type,
            "page_count": document.page_count,
            "character_count": document.character_count,
            "chunk_count": len(document.chunks),
        },
        "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
        "requirements": result["requirements"],
        "architecture": result["architecture"],
        "risks": result["risks"],
        "review": result["review"],
        "review_history": result.get("review_history", []),
        "revision_count": result["revision_count"],
        "final_status": result["final_status"],
    }

    evaluation = evaluate_analysis(analysis, source_text)
    analysis["evaluation"] = evaluation
    analysis["observability"] = metrics

    analysis_file = output_dir / "analysis.json"
    evaluation_file = output_dir / "evaluation.json"
    metrics_file = output_dir / "observability.json"

    _write_json_atomic(analysis_file, analysis)
    _write_json_atomic(evaluation_file, evaluation)
    _write_json_atomic(metrics_file, metrics)

    review = analysis["review"]

    return {
        "filename": document.filename,
        "document_id": document.document_id,
        "status": analysis["final_status"],
        "reviewer_score": review.get("score"),
        "reviewer_approved": review.get("approved"),
        "structural_score": evaluation.get("score_percent"),
        "requirements": len(
            analysis["requirements"].get("requirements", [])
        ),
        "architecture_components": len(
            analysis["architecture"].get("components", [])
        ),
        "risks": len(analysis["risks"].get("risks", [])),
        "llm_calls": metrics["llm_call_count"],
        "latency_ms": metrics["total_workflow_latency_ms"],
        "result": "completed",
        "error": "",
        "analysis_file": str(analysis_file),
        "evaluation_file": str(evaluation_file),
    }


def run_multi_rfp(
    input_paths: list[str | Path],
    batch_dir: str | Path,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
) -> dict:
    if not input_paths:
        raise ValueError("Upload at least one RFP document.")

    batch_dir = Path(batch_dir)
    batch_dir.mkdir(parents=True, exist_ok=True)
    summary_file = batch_dir / "batch_summary.json"

    paths = [Path(p) for p in input_paths]
    results = []

    def notify(event: dict) -> None:
        if progress_callback is not None:
            try:
                progress_callback(event)
            except Exception:
                # A display callback must never interrupt document analysis.
                pass

    def build_summary(final: bool = False) -> dict:
        completed = [r for r in results if r["result"] == "completed"]
        failed = [r for r in results if r["result"] == "failed"]
        scores = [
            r["reviewer_score"]
            for r in completed
            if isinstance(r["reviewer_score"], (int, float))
        ]
        return {
            "project": "RFPilot AI",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": (
                "running" if not final
                else "partial_failure" if completed and failed
                else "failed" if failed
                else "completed"
            ),
            "total_documents": len(paths),
            "completed": len(completed),
            "failed": len(failed),
            "pending": len(paths) - len(results),
            "average_reviewer_score": (
                round(sum(scores) / len(scores), 2) if scores else None
            ),
            "results": results,
            "score_note": (
                "Reviewer scores are generated by the project's AI reviewer. "
                "Structural evaluation scores are separate deterministic checks."
            ),
        }

    _write_json_atomic(summary_file, build_summary())

    for index, input_path in enumerate(paths, start=1):
        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+", "_", input_path.stem
        )[:50] or "rfp"
        result_dir = batch_dir / f"{index:02d}_{safe_name}"

        notify({
            "index": index,
            "total": len(paths),
            "filename": input_path.name,
            "state": "running",
            "message": f"Analyzing RFP {index} of {len(paths)}",
        })

        try:
            result = analyze_one_rfp(input_path, result_dir)
        except Exception as exc:
            result = {
                "filename": input_path.name,
                "document_id": "",
                "status": "failed",
                "reviewer_score": None,
                "reviewer_approved": None,
                "structural_score": None,
                "requirements": 0,
                "architecture_components": 0,
                "risks": 0,
                "llm_calls": 0,
                "latency_ms": None,
                "result": "failed",
                "error": f"{type(exc).__name__}: {exc}",
                "error_traceback": traceback.format_exc(),
                "analysis_file": "",
                "evaluation_file": "",
            }

        results.append(result)

        # Persist every completed or failed document immediately.
        _write_json_atomic(summary_file, build_summary())

        notify({
            "index": index,
            "total": len(paths),
            "filename": input_path.name,
            "state": result["result"],
            "message": (
                f"Finished RFP {index} of {len(paths)}: "
                f"{result['result']}"
            ),
            "result": result,
        })

    summary = build_summary(final=True)
    _write_json_atomic(summary_file, summary)
    return summary
