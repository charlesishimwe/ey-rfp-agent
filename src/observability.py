import os
import time
from contextvars import ContextVar
from datetime import datetime, timezone


# Each analysis run gets its own state in the current execution context.
# This prevents concurrent Streamlit sessions from resetting or mixing
# one another's LLM calls and workflow timers.
_run_state = ContextVar("rfpilot_observability_run_state", default=None)


def begin_run():
    _run_state.set({
        "calls": [],
        "started_at": time.perf_counter(),
    })


def record_llm_call(latency_ms, usage=None, metadata=None, success=True):
    state = _run_state.get()

    # Do not allow an unscoped call to contaminate another analysis.
    if state is None:
        return

    usage = usage if isinstance(usage, dict) else {}
    metadata = metadata if isinstance(metadata, dict) else {}

    def first_value(*keys):
        for source in (usage, metadata):
            for key in keys:
                value = source.get(key)
                if isinstance(value, (int, float)):
                    return value
        return None

    state["calls"].append({
        "latency_ms": round(latency_ms, 2),
        "success": bool(success),
        "input_tokens": first_value(
            "input_tokens", "prompt_eval_count"
        ),
        "output_tokens": first_value(
            "output_tokens", "eval_count"
        ),
        "total_tokens": first_value("total_tokens"),
        "model": metadata.get("model"),
        "ollama_total_duration_ns": metadata.get("total_duration"),
        "ollama_load_duration_ns": metadata.get("load_duration"),
        "ollama_prompt_eval_duration_ns": metadata.get(
            "prompt_eval_duration"
        ),
        "ollama_eval_duration_ns": metadata.get("eval_duration"),
    })


def finish_run():
    state = _run_state.get()

    if state is None:
        calls = []
        elapsed = 0
    else:
        calls = state["calls"]
        elapsed = (
            time.perf_counter() - state["started_at"]
        ) * 1000

    successful = [call for call in calls if call["success"]]

    def total_if_available(key):
        values = [
            call[key] for call in calls
            if isinstance(call.get(key), (int, float))
        ]
        return sum(values) if values else None

    token_calls = sum(
        1 for call in calls
        if call["input_tokens"] is not None
        or call["output_tokens"] is not None
    )

    metrics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        "provider": "local Ollama",
        "total_workflow_latency_ms": round(elapsed, 2),
        "llm_call_count": len(calls),
        "successful_llm_calls": len(successful),
        "failed_llm_calls": len(calls) - len(successful),
        "total_llm_latency_ms": round(
            sum(call["latency_ms"] for call in calls), 2
        ),
        "average_llm_latency_ms": (
            round(
                sum(call["latency_ms"] for call in calls)
                / len(calls), 2
            ) if calls else 0
        ),
        "input_tokens": total_if_available("input_tokens"),
        "output_tokens": total_if_available("output_tokens"),
        "total_tokens": total_if_available("total_tokens"),
        "calls_with_token_metadata": token_calls,
        "local_api_cost_usd": 0.0,
        "cost_note": (
            "Local Ollama inference has no per-token API charge. "
            "Hardware and electricity costs are excluded."
        ),
        "individual_calls": calls,
    }

    # Clear this execution context after producing the metrics.
    _run_state.set(None)

    return metrics
