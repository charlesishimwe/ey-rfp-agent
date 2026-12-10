from types import SimpleNamespace

import pytest

import src.llm_service as service


def test_successful_response_is_recorded_as_success(monkeypatch):
    calls = []

    monkeypatch.setattr(
        service,
        "get_llm",
        lambda: SimpleNamespace(
            invoke=lambda prompt: SimpleNamespace(
                content='{"status": "ok"}',
                usage_metadata={"input_tokens": 10},
                response_metadata={"model": "test-model"},
            )
        ),
    )
    monkeypatch.setattr(
        service,
        "record_llm_call",
        lambda *args, **kwargs: calls.append(kwargs),
    )

    result = service.generate_response("Return JSON.")

    assert result == '{"status": "ok"}'
    assert len(calls) == 1
    assert calls[0]["success"] is True
    assert calls[0]["usage"]["input_tokens"] == 10


def test_empty_response_is_recorded_as_failure(monkeypatch):
    calls = []

    monkeypatch.setattr(
        service,
        "get_llm",
        lambda: SimpleNamespace(
            invoke=lambda prompt: SimpleNamespace(content="   ")
        ),
    )
    monkeypatch.setattr(
        service,
        "record_llm_call",
        lambda *args, **kwargs: calls.append(kwargs),
    )

    with pytest.raises(ValueError, match="empty response"):
        service.generate_response("Return JSON.")

    assert len(calls) == 1
    assert calls[0]["success"] is False


def test_invoke_exception_is_recorded_as_failure(monkeypatch):
    calls = []

    def fail(prompt):
        raise RuntimeError("Ollama unavailable")

    monkeypatch.setattr(
        service,
        "get_llm",
        lambda: SimpleNamespace(invoke=fail),
    )
    monkeypatch.setattr(
        service,
        "record_llm_call",
        lambda *args, **kwargs: calls.append(kwargs),
    )

    with pytest.raises(RuntimeError, match="Ollama unavailable"):
        service.generate_response("Return JSON.")

    assert len(calls) == 1
    assert calls[0]["success"] is False



def test_get_llm_uses_separate_ollama_timeouts(monkeypatch):
    captured = {}

    class FakeChatOllama:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(service, "ChatOllama", FakeChatOllama)
    monkeypatch.setattr(service, "OLLAMA_CONNECT_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr(service, "OLLAMA_READ_TIMEOUT_SECONDS", 120.0)
    monkeypatch.setattr(service, "OLLAMA_WRITE_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr(service, "OLLAMA_POOL_TIMEOUT_SECONDS", 10.0)

    service.get_llm()

    timeout = captured["client_kwargs"]["timeout"]
    assert isinstance(timeout, service.httpx.Timeout)
    assert timeout.connect == 10.0
    assert timeout.read == 120.0
    assert timeout.write == 10.0
    assert timeout.pool == 10.0
