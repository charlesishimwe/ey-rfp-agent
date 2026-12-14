import os
import time

import httpx
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

from src.observability import record_llm_call

load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "30m")
OLLAMA_CONNECT_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_CONNECT_TIMEOUT_SECONDS", "10")
)
OLLAMA_READ_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_READ_TIMEOUT_SECONDS", "120")
)
OLLAMA_WRITE_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_WRITE_TIMEOUT_SECONDS", "10")
)
OLLAMA_POOL_TIMEOUT_SECONDS = float(
    os.getenv("OLLAMA_POOL_TIMEOUT_SECONDS", "10")
)

_TIMEOUT_SETTINGS = {
    "connect": OLLAMA_CONNECT_TIMEOUT_SECONDS,
    "read": OLLAMA_READ_TIMEOUT_SECONDS,
    "write": OLLAMA_WRITE_TIMEOUT_SECONDS,
    "pool": OLLAMA_POOL_TIMEOUT_SECONDS,
}
if any(value <= 0 for value in _TIMEOUT_SETTINGS.values()):
    raise ValueError("All Ollama timeout settings must be positive.")


def _build_ollama_timeout() -> httpx.Timeout:
    return httpx.Timeout(
        connect=OLLAMA_CONNECT_TIMEOUT_SECONDS,
        read=OLLAMA_READ_TIMEOUT_SECONDS,
        write=OLLAMA_WRITE_TIMEOUT_SECONDS,
        pool=OLLAMA_POOL_TIMEOUT_SECONDS,
    )


def get_llm(response_format: str | dict = "json") -> ChatOllama:
    """Build the local model client with JSON or a supplied JSON Schema."""

    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=LLM_TEMPERATURE,
        num_predict=LLM_MAX_TOKENS,
        num_ctx=OLLAMA_NUM_CTX,
        keep_alive=OLLAMA_KEEP_ALIVE,
        format=response_format,
        client_kwargs={"timeout": _build_ollama_timeout()},
    )


def generate_response(
    prompt: str,
    response_format: str | dict = "json",
) -> str:
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    started = time.perf_counter()

    recorded = False

    try:
        # Preserve the existing default call path for all ordinary JSON agents.
        # Schema dictionaries are used only when a caller explicitly supplies one.
        if isinstance(response_format, dict):
            response = get_llm(response_format=response_format).invoke(prompt)
        else:
            response = get_llm().invoke(prompt)
        latency_ms = (time.perf_counter() - started) * 1000

        content = response.content

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                "The local LLM returned an empty response."
            )

        usage = getattr(response, "usage_metadata", None) or {}
        metadata = getattr(response, "response_metadata", None) or {}

        record_llm_call(
            latency_ms,
            usage=usage,
            metadata=metadata,
            success=True,
        )
        recorded = True

        return content.strip()

    except Exception:
        if not recorded:
            latency_ms = (time.perf_counter() - started) * 1000
            record_llm_call(
                latency_ms,
                success=False,
            )
        raise
