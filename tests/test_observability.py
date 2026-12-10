from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from src.observability import (
    begin_run,
    finish_run,
    record_llm_call,
)


def test_run_metrics_are_isolated_between_concurrent_threads():
    barrier = Barrier(2)

    def execute_run(input_tokens, output_tokens, model):
        begin_run()

        record_llm_call(
            12.5,
            usage={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
            metadata={"model": model},
            success=True,
        )

        # Both runs are active before either one finishes.
        barrier.wait(timeout=10)

        return finish_run()

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_future = executor.submit(
            execute_run, 101, 11, "model-first"
        )
        second_future = executor.submit(
            execute_run, 202, 22, "model-second"
        )

        first = first_future.result(timeout=20)
        second = second_future.result(timeout=20)

    assert first["llm_call_count"] == 1
    assert first["input_tokens"] == 101
    assert first["output_tokens"] == 11
    assert first["individual_calls"][0]["model"] == "model-first"

    assert second["llm_call_count"] == 1
    assert second["input_tokens"] == 202
    assert second["output_tokens"] == 22
    assert second["individual_calls"][0]["model"] == "model-second"


def test_finish_run_clears_the_completed_run():
    begin_run()
    record_llm_call(
        8,
        usage={"input_tokens": 50, "output_tokens": 5},
        success=True,
    )

    first = finish_run()
    second = finish_run()

    assert first["llm_call_count"] == 1
    assert first["input_tokens"] == 50

    assert second["llm_call_count"] == 0
    assert second["input_tokens"] is None
    assert second["individual_calls"] == []


def test_calls_outside_an_active_run_are_not_attributed():
    record_llm_call(
        99,
        usage={"input_tokens": 999, "output_tokens": 999},
        success=True,
    )

    metrics = finish_run()

    assert metrics["llm_call_count"] == 0
    assert metrics["input_tokens"] is None
    assert metrics["output_tokens"] is None
    assert metrics["individual_calls"] == []


def test_metrics_preserve_success_failure_and_token_totals():
    begin_run()

    record_llm_call(
        10,
        usage={
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": 120,
        },
        metadata={
            "model": "test-model",
            "total_duration": 1_000_000,
            "load_duration": 100_000,
            "prompt_eval_duration": 200_000,
            "eval_duration": 300_000,
        },
        success=True,
    )

    record_llm_call(5, success=False)

    metrics = finish_run()

    assert metrics["llm_call_count"] == 2
    assert metrics["successful_llm_calls"] == 1
    assert metrics["failed_llm_calls"] == 1
    assert metrics["input_tokens"] == 100
    assert metrics["output_tokens"] == 20
    assert metrics["total_tokens"] == 120
    assert metrics["calls_with_token_metadata"] == 1
    assert metrics["individual_calls"][0]["model"] == "test-model"
    assert metrics["individual_calls"][0]["ollama_total_duration_ns"] == 1_000_000
    assert metrics["local_api_cost_usd"] == 0.0
