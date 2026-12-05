"""OpenAI-compatible chat completions: OpenAI, Azure OpenAI / Microsoft Foundry, GitHub Models, vLLM, LM Studio.

Credentials come from environment variables (or a local `.env` file loaded by the CLI), never from code:
- openai: OPENAI_API_KEY, optional OPENAI_BASE_URL (default https://api.openai.com/v1)
- azure:  AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, optional AZURE_OPENAI_API_VERSION
"""

from __future__ import annotations

import os

import requests

from .base import ChatResult

_SCHEMA_MODES = ("json_schema", "json_object", "none")


class OpenAICompatBackend:
    def __init__(
        self,
        model: str,
        *,
        azure: bool = False,
        base_url: str | None = None,
        api_key: str | None = None,
        api_version: str | None = None,
        temperature: float = 0.0,
        seed: int | None = 42,
        max_tokens: int = 1536,
        timeout: float = 300.0,
    ):
        self.model = model
        self.temperature = temperature
        self.seed = seed
        self.max_tokens = max_tokens
        self.timeout = timeout
        self._schema_mode = 0
        if azure:
            self.name = "azure"
            endpoint = base_url or os.environ.get("AZURE_OPENAI_ENDPOINT")
            if not endpoint:
                raise ValueError("AZURE_OPENAI_ENDPOINT is not set")
            version = api_version or os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21")
            self.url = f"{endpoint.rstrip('/')}/openai/deployments/{model}/chat/completions?api-version={version}"
            key = api_key or os.environ.get("AZURE_OPENAI_API_KEY")
            self.headers = {"api-key": key} if key else {}
        else:
            self.name = "openai"
            base = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
            self.url = f"{base.rstrip('/')}/chat/completions"
            key = api_key or os.environ.get("OPENAI_API_KEY")
            self.headers = {"Authorization": f"Bearer {key}"} if key else {}

    def _body(self, messages: list[dict], schema: dict | None, max_tokens: int | None, temperature: float | None) -> dict:
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature if temperature is None else temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        if self.seed is not None:
            body["seed"] = self.seed
        mode = _SCHEMA_MODES[self._schema_mode]
        if schema is not None and mode == "json_schema":
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "reply", "schema": schema}}
        elif schema is not None and mode == "json_object":
            body["response_format"] = {"type": "json_object"}
        return body

    def chat(
        self, messages: list[dict], schema: dict | None, *, think: bool, agent: str,
        max_tokens: int | None = None, temperature: float | None = None,
    ) -> ChatResult:
        while True:
            body = self._body(messages, schema, max_tokens, temperature)
            response = requests.post(self.url, json=body, headers=self.headers, timeout=self.timeout)
            # Servers that do not support structured outputs reject response_format: degrade step by step. Other
            # 400s (content filter, context length ...) must not switch structured output off for the whole run.
            if (response.status_code == 400 and "response_format" in body and self._schema_mode < 2
                    and any(word in response.text.lower() for word in ("response_format", "json_schema", "json_object"))):
                self._schema_mode += 1
                continue
            break
        response.raise_for_status()
        data = response.json()
        usage = data.get("usage") or {}
        return ChatResult(
            text=data["choices"][0]["message"].get("content") or "",
            prompt_tokens=usage.get("prompt_tokens") or 0,
            completion_tokens=usage.get("completion_tokens") or 0,
        )
