"""Factory for LLM backends from a short spec string."""

from __future__ import annotations

from .base import LLM, ChatResult, LLMError, extract_json, inline_schema

__all__ = ["LLM", "ChatResult", "LLMError", "create_llm", "extract_json", "inline_schema"]


def create_llm(spec: str | None, *, max_retries: int = 1, transcript: str | None = None) -> LLM | None:
    """Build an LLM from a spec.

    - ``none`` / ``offline``: no model; every agent uses its deterministic fallback
    - ``ollama:<model>``: e.g. ``ollama:qwen3:4b-instruct``
    - ``openai:<model>``: any OpenAI-compatible endpoint (OPENAI_BASE_URL, OPENAI_API_KEY)
    - ``azure:<deployment>``: Azure OpenAI / Microsoft Foundry (AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY)
    - ``hf:<model id>``: Hugging Face transformers on a local GPU (pip install "compliance-auditor[hf]")
    """
    if not spec or spec.strip().lower() in ("none", "offline", "off"):
        return None
    backend_name, _, model = spec.strip().partition(":")
    backend_name = backend_name.lower()
    if not model:
        raise ValueError(f"LLM spec {spec!r} has no model name; expected e.g. 'ollama:qwen3:4b-instruct'")
    if backend_name == "ollama":
        from .ollama import OllamaBackend

        backend = OllamaBackend(model)
    elif backend_name in ("openai", "azure"):
        from .openai_compat import OpenAICompatBackend

        backend = OpenAICompatBackend(model, azure=backend_name == "azure")
    elif backend_name == "hf":
        from .hf_local import HFBackend

        backend = HFBackend(model)
    else:
        raise ValueError(f"unknown LLM backend {backend_name!r} (use none, ollama, openai, azure or hf)")
    return LLM(backend, max_retries=max_retries, transcript=transcript)
