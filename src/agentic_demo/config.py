"""Environment-backed configuration. Secrets are never committed."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "qwen/qwen3.6-27b"
    request_timeout_seconds: float = 60.0
    max_agent_steps: int = 6
    max_tool_result_chars: int = 4_000

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            groq_api_key=os.getenv("GROQ_API_KEY", ""),
            groq_base_url=os.getenv("GROQ_BASE_URL", cls.groq_base_url).rstrip("/"),
            groq_model=os.getenv("GROQ_MODEL", cls.groq_model),
            request_timeout_seconds=float(
                os.getenv("GROQ_TIMEOUT_SECONDS", str(cls.request_timeout_seconds))
            ),
            max_agent_steps=int(os.getenv("AGENT_MAX_STEPS", str(cls.max_agent_steps))),
            max_tool_result_chars=int(
                os.getenv("AGENT_MAX_TOOL_RESULT_CHARS", str(cls.max_tool_result_chars))
            ),
        )
