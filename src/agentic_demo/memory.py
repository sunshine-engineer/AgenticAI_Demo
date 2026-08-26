"""Bounded short-term memory and governed long-term preference storage."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from agentic_demo.domain import ChatMessage


@dataclass
class ConversationMemory:
    max_messages: int = 12
    _messages: deque[ChatMessage] = field(init=False)

    def __post_init__(self) -> None:
        if self.max_messages < 2:
            raise ValueError("max_messages must be at least 2")
        self._messages = deque(maxlen=self.max_messages)

    def add(self, message: ChatMessage) -> None:
        self._messages.append(message)

    def snapshot(self) -> list[ChatMessage]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()


@dataclass
class PreferenceMemory:
    """Only explicit, allowlisted user preferences may be persisted."""

    allowed_keys: frozenset[str] = frozenset({"response_style", "timezone", "language"})
    _values: dict[str, str] = field(default_factory=dict)

    def remember(self, key: str, value: str, *, user_confirmed: bool) -> None:
        if not user_confirmed:
            raise PermissionError("long-term memory requires explicit user confirmation")
        if key not in self.allowed_keys:
            raise ValueError(f"unsupported preference: {key}")
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 100:
            raise ValueError("preference must contain 1-100 characters")
        self._values[key] = cleaned

    def recall(self, key: str) -> str | None:
        return self._values.get(key)

    def forget(self, key: str) -> None:
        self._values.pop(key, None)

    def clear(self) -> None:
        self._values.clear()

