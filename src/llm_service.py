import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:3b"
)

LLM_TEMPERATURE = float(
    os.getenv("LLM_TEMPERATURE", "0")
)

LLM_MAX_TOKENS = int(
    os.getenv("LLM_MAX_TOKENS", "1024")
)


def get_llm() -> ChatOllama:
    """Initialize the local Ollama language model."""

    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=LLM_TEMPERATURE,
        num_predict=LLM_MAX_TOKENS,
    )


def generate_response(prompt: str) -> str:
    """Generate a response using the local language model."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    llm = get_llm()
    response = llm.invoke(prompt)

    return response.content
