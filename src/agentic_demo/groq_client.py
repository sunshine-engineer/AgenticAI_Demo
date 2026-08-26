"""Small Groq adapter using its OpenAI-compatible Chat Completions API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from agentic_demo.config import Settings
from agentic_demo.domain import ChatMessage, ModelResponse, ToolCall


class GroqError(RuntimeError):
    """A safe error raised at the provider boundary."""


@dataclass
class GroqChatModel:
    settings: Settings

    def check(self) -> dict[str, Any]:
        response = self._request("GET", "/models")
        models = response.get("data", [])
        ids = [item.get("id") for item in models if isinstance(item, dict)]
        return {
            "provider": "groq",
            "configured_model": self.settings.groq_model,
            "model_available": self.settings.groq_model in ids,
        }

    def chat(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        payload: dict[str, Any] = {
            "model": self.settings.groq_model,
            "messages": [message.to_api() for message in messages],
            "temperature": 0,
        }
        if tools:
            payload.update({"tools": tools, "tool_choice": "auto"})
        response = self._request("POST", "/chat/completions", payload)
        choices = response.get("choices")
        if not isinstance(choices, list) or not choices:
            raise GroqError("Groq response did not contain a completion choice")
        message = choices[0].get("message")
        if not isinstance(message, dict):
            raise GroqError("Groq response did not contain a message object")

        calls: list[ToolCall] = []
        for raw_call in message.get("tool_calls") or []:
            function = raw_call.get("function") or {}
            name = function.get("name")
            raw_arguments = function.get("arguments") or "{}"
            try:
                arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
            except json.JSONDecodeError as exc:
                raise GroqError("Groq returned invalid JSON tool arguments") from exc
            if not isinstance(name, str) or not isinstance(arguments, dict):
                raise GroqError("Groq returned a malformed tool call")
            calls.append(
                ToolCall(
                    name=name,
                    arguments=arguments,
                    call_id=str(raw_call.get("id") or ""),
                )
            )
        return ModelResponse(content=str(message.get("content") or ""), tool_calls=tuple(calls))

    def complete(self, prompt: str) -> str:
        response = self.chat([ChatMessage("user", prompt)])
        if response.tool_calls:
            raise GroqError("plain completion unexpectedly returned tool calls")
        return response.content

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.settings.groq_api_key:
            raise GroqError("GROQ_API_KEY is not set")
        request = urllib.request.Request(
            f"{self.settings.groq_base_url}{path}",
            data=None if payload is None else json.dumps(payload).encode("utf-8"),
            method=method,
            headers={
                "Authorization": f"Bearer {self.settings.groq_api_key}",
                "Content-Type": "application/json",
                "User-Agent": "agentic-ai-interview-demo/0.1",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.settings.request_timeout_seconds) as response:
                parsed = json.loads(response.read().decode("utf-8"))
                if not isinstance(parsed, dict):
                    raise GroqError("Groq returned a non-object JSON response")
                return parsed
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            if exc.code == 401:
                detail = "authentication failed; check GROQ_API_KEY"
            elif exc.code == 429:
                detail = "free-plan rate limit reached; wait for the indicated reset"
            raise GroqError(f"Groq HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise GroqError("Cannot reach the Groq API; check network access") from exc
