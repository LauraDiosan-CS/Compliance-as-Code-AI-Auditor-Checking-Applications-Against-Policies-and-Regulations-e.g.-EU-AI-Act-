"""LLM layer: every agent talks to a model only through `LLM.structured`.

`structured` asks for one JSON object that follows a pydantic schema, validates it, retries with the
validation error when the reply is malformed and keeps per-agent usage statistics. When it still fails
it raises `LLMError`, and the calling agent switches to its deterministic fallback.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from ..models import LLMUsage

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """The model did not produce a valid reply."""


@dataclass
class ChatResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class ChatBackend(Protocol):
    name: str
    model: str

    def chat(
        self, messages: list[dict], schema: dict | None, *, think: bool, agent: str,
        max_tokens: int | None = None, temperature: float | None = None,
    ) -> ChatResult: ...


_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def extract_json(text: str):
    """Return the first JSON value in a model reply.

    Tolerates a leading reasoning block (`<think>...</think>`), Markdown code fences and prose before
    or after the JSON value.
    """
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[1]
    elif "<think>" in text:
        raise ValueError("the reasoning block was never closed (output budget exhausted?)")
    candidates = [m.group(1) for m in _FENCE_RE.finditer(text)] + [text]
    decoder = json.JSONDecoder()
    for candidate in candidates:
        for match in list(re.finditer(r"[\[{]", candidate))[:25]:
            try:
                return decoder.raw_decode(candidate[match.start():])[0]
            except json.JSONDecodeError:
                continue
    raise ValueError(f"no JSON value found in the reply: {text[:160]!r}")


def inline_schema(schema: dict) -> dict:
    """Resolve `$ref`s and drop titles so that every backend receives one self-contained schema."""
    definitions = schema.get("$defs", {})

    def resolve(node, is_properties=False):
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(definitions[node["$ref"].rsplit("/", 1)[-1]])
            out = {}
            for key, value in node.items():
                if not is_properties and key in ("$defs", "title"):
                    continue
                out[key] = resolve(value, is_properties=(key == "properties" and not is_properties))
            return out
        if isinstance(node, list):
            return [resolve(item) for item in node]
        return node

    return resolve(schema)


def _short(exc: Exception, limit: int = 300) -> str:
    text = str(exc).replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "..."


class LLM:
    def __init__(self, backend: ChatBackend, *, max_retries: int = 1, transcript: str | None = None):
        self.backend = backend
        self.max_retries = max_retries
        self.usage = LLMUsage(backend=backend.name, model=backend.model)
        # Optional JSONL file with every prompt and reply: part of the audit trail, and the way to debug agents.
        self.transcript = transcript

    def _record(self, agent: str, messages: list[dict], reply: ChatResult | None, seconds: float, error: str = "") -> None:
        if not self.transcript:
            return
        entry = {
            "agent": agent, "seconds": round(seconds, 2), "error": error,
            "messages": messages, "reply": reply.text if reply else None,
            "prompt_tokens": reply.prompt_tokens if reply else 0, "completion_tokens": reply.completion_tokens if reply else 0,
        }
        with open(self.transcript, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def structured(
        self, agent: str, system: str, user: str, schema: type[T], *, think: bool = False, max_tokens: int | None = None
    ) -> T:
        json_schema = inline_schema(schema.model_json_schema())
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        last_error = "no attempt made"
        for attempt in range(self.max_retries + 1):
            started = time.perf_counter()
            # A retry at temperature 0 reproduces the same (degenerate) reply; a little randomness escapes it.
            temperature = None if attempt == 0 else 0.4
            try:
                reply = self.backend.chat(messages, json_schema, think=think, agent=agent,
                                          max_tokens=max_tokens, temperature=temperature)
            except Exception as exc:  # network errors, server errors, CUDA OOM ...
                self._account(agent, started, None)
                self.usage.failed_calls += 1
                last_error = f"{type(exc).__name__}: {_short(exc)}"
                self._record(agent, messages, None, time.perf_counter() - started, last_error)
                continue
            self._account(agent, started, reply)
            try:
                parsed = schema.model_validate(extract_json(reply.text))
                self._record(agent, messages, reply, time.perf_counter() - started)
                return parsed
            except (ValueError, ValidationError) as exc:
                self.usage.invalid_replies += 1
                last_error = _short(exc)
                self._record(agent, messages, reply, time.perf_counter() - started, last_error)
                messages = messages[:2] + [
                    {"role": "assistant", "content": reply.text[-1500:]},
                    {
                        "role": "user",
                        "content": f"That reply was invalid ({last_error}). Answer again with only one JSON "
                        "object in the requested format.",
                    },
                ]
        raise LLMError(f"{agent}: no valid reply after {self.max_retries + 1} attempts ({last_error})")

    def note_fallback(self, agent: str) -> None:
        self.usage.fallbacks_by_agent[agent] = self.usage.fallbacks_by_agent.get(agent, 0) + 1

    def _account(self, agent: str, started: float, reply: ChatResult | None) -> None:
        usage = self.usage
        usage.calls += 1
        usage.calls_by_agent[agent] = usage.calls_by_agent.get(agent, 0) + 1
        usage.seconds += time.perf_counter() - started
        if reply is not None:
            usage.prompt_tokens += reply.prompt_tokens
            usage.completion_tokens += reply.completion_tokens
