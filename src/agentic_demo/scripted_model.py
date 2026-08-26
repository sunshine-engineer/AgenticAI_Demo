"""Deterministic fake model for offline tests and demonstrations."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from agentic_demo.domain import ChatMessage, ModelResponse


@dataclass
class ScriptedModel:
    responses: list[ModelResponse]
    completions: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._responses = deque(self.responses)
        self._completions = deque(self.completions)

    def chat(self, messages: list[ChatMessage], tools=None) -> ModelResponse:
        if not self._responses:
            raise AssertionError("scripted model has no remaining chat responses")
        return self._responses.popleft()

    def complete(self, prompt: str) -> str:
        if self._completions:
            return self._completions.popleft()
        return "Simulated model summary."
