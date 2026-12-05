"""Ollama backend (local laptop or Kaggle), with JSON-schema constrained decoding."""

from __future__ import annotations

import os
import re

import requests

from .base import ChatResult

_POSITION_PREFIX = re.compile(r'"\d{2}_([A-Za-z_][A-Za-z0-9_]*)"(\s*:)')


def _in_schema_order(node):
    """Ollama generates the properties of a schema in alphabetical order, whatever their order in the schema: the
    judge would write its citations before its verdict, the investigator its action before its thought. Prefixing
    every property name with its position ("00_status", "01_citations", ...) makes the alphabetical order the
    schema order; `_strip_positions` removes the prefixes from the reply."""
    if isinstance(node, list):
        return [_in_schema_order(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {key: _in_schema_order(value) for key, value in node.items() if key not in ("properties", "required")}
    if isinstance(node.get("properties"), dict):
        names = {name: f"{index:02d}_{name}" for index, name in enumerate(node["properties"])}
        out["properties"] = {names[name]: _in_schema_order(value) for name, value in node["properties"].items()}
        if "required" in node:
            out["required"] = [names.get(name, name) for name in node["required"]]
    elif "required" in node:
        out["required"] = node["required"]
    return out


def _strip_positions(text: str) -> str:
    return _POSITION_PREFIX.sub(r'"\1"\2', text)


def _default_host() -> str:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").strip()
    if not host.startswith(("http://", "https://")):
        host = "http://" + host
    # OLLAMA_HOST is also the server's bind address; 0.0.0.0 is not a valid destination for a client.
    return host.replace("://0.0.0.0", "://127.0.0.1").rstrip("/")


class OllamaBackend:
    name = "ollama"

    def __init__(
        self,
        model: str,
        *,
        host: str | None = None,
        num_ctx: int | None = None,
        num_predict: int = 1536,
        temperature: float = 0.0,
        seed: int = 42,
        timeout: float = 600.0,
    ):
        self.model = model
        self.host = (host or _default_host()).rstrip("/")
        # Fixed for the whole run: changing num_ctx between calls makes Ollama reload the model.
        num_ctx = num_ctx or int(os.environ.get("OLLAMA_NUM_CTX", "6144"))
        self.options = {"temperature": temperature, "seed": seed, "num_ctx": num_ctx, "num_predict": num_predict}
        self.timeout = timeout
        self._think_supported = True

    def chat(
        self, messages: list[dict], schema: dict | None, *, think: bool, agent: str,
        max_tokens: int | None = None, temperature: float | None = None,
    ) -> ChatResult:
        options = dict(self.options)
        if max_tokens:
            options["num_predict"] = max_tokens  # per request: does not reload the model
        if temperature is not None:
            options["temperature"] = temperature
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": "30m",
            "options": options,
        }
        if schema is not None:
            payload["format"] = _in_schema_order(schema)
        if self._think_supported:
            payload["think"] = think
        response = requests.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
        if response.status_code == 400 and "think" in response.text.lower() and "think" in payload:
            # Models without a reasoning mode reject the `think` flag altogether.
            self._think_supported = False
            payload.pop("think")
            response = requests.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        text = (data.get("message") or {}).get("content", "")
        return ChatResult(
            text=_strip_positions(text) if schema is not None else text,
            prompt_tokens=data.get("prompt_eval_count") or 0,
            completion_tokens=data.get("eval_count") or 0,
        )
