"""Deterministic stand-in backend for tests: a handler decides the reply for each agent call."""

from __future__ import annotations

import json
from typing import Callable

from .base import ChatResult

Handler = Callable[[str, list[dict], dict | None], "str | dict"]


class ScriptedBackend:
    name = "scripted"

    def __init__(self, handler: Handler, model: str = "scripted"):
        self.handler = handler
        self.model = model
        self.calls: list[tuple[str, list[dict]]] = []

    def chat(
        self, messages: list[dict], schema: dict | None, *, think: bool, agent: str,
        max_tokens: int | None = None, temperature: float | None = None,
    ) -> ChatResult:
        self.calls.append((agent, messages))
        reply = self.handler(agent, messages, schema)
        return ChatResult(text=reply if isinstance(reply, str) else json.dumps(reply))
