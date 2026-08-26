"""Typed dummy tools and a validating registry.

The tools never access the network, filesystem, shell, or a real ticketing system.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Literal, cast

from agentic_demo.domain import Ticket, ToolCall, ToolResult


Risk = Literal["read", "write", "destructive"]
Severity = Literal["low", "medium", "high", "critical"]
Handler = Callable[..., dict[str, Any] | list[dict[str, Any]]]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    risk: Risk
    handler: Handler

    def as_api_tool(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass
class DummySupportStore:
    service_statuses: dict[str, str] = field(
        default_factory=lambda: {
            "payments": "degraded",
            "authentication": "operational",
            "search": "operational",
        }
    )
    knowledge: tuple[dict[str, str], ...] = (
        {
            "id": "KB-001",
            "title": "Payments degradation runbook",
            "text": "Check provider health, inspect error rate, enable the safe fallback, and page the owner.",
        },
        {
            "id": "KB-002",
            "title": "Incident severity policy",
            "text": "Use high severity for major customer impact; critical requires confirmed widespread outage.",
        },
        {
            "id": "KB-003",
            "title": "Authentication troubleshooting",
            "text": "Verify token issuer, clock skew, signing keys, and recent configuration changes.",
        },
    )
    tickets: dict[str, Ticket] = field(default_factory=dict)
    _next_ticket: int = 1

    def get_service_status(self, service: str) -> dict[str, Any]:
        if service not in self.service_statuses:
            return {"found": False, "service": service}
        return {"found": True, "service": service, "status": self.service_statuses[service]}

    def search_knowledge(self, query: str) -> list[dict[str, Any]]:
        terms = {term.casefold() for term in query.split() if len(term) > 2}
        scored: list[tuple[int, dict[str, str]]] = []
        for item in self.knowledge:
            haystack = f"{item['title']} {item['text']}".casefold()
            score = sum(term in haystack for term in terms)
            if score:
                scored.append((score, item))
        scored.sort(key=lambda row: (-row[0], row[1]["id"]))
        return [{**item, "score": score} for score, item in scored[:3]]

    def create_ticket(self, title: str, severity: str) -> dict[str, Any]:
        ticket_id = f"DEMO-{self._next_ticket:03d}"
        self._next_ticket += 1
        ticket = Ticket(
            ticket_id=ticket_id,
            title=title,
            severity=cast(Severity, severity),
        )
        self.tickets[ticket_id] = ticket
        return {"ticket_id": ticket_id, "title": title, "severity": severity, "status": "open"}

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        ticket = self.tickets.get(ticket_id)
        if not ticket:
            return {"found": False, "ticket_id": ticket_id}
        return {
            "found": True,
            "ticket_id": ticket.ticket_id,
            "title": ticket.title,
            "severity": ticket.severity,
            "status": ticket.status,
        }

    def close_ticket(self, ticket_id: str) -> dict[str, Any]:
        ticket = self.tickets.get(ticket_id)
        if not ticket:
            return {"found": False, "ticket_id": ticket_id}
        closed = Ticket(ticket.ticket_id, ticket.title, ticket.severity, "closed")
        self.tickets[ticket_id] = closed
        return {"found": True, "ticket_id": ticket_id, "status": "closed"}


class ToolRegistry:
    def __init__(self, specs: list[ToolSpec]):
        self._specs = {spec.name: spec for spec in specs}
        if len(self._specs) != len(specs):
            raise ValueError("tool names must be unique")

    @classmethod
    def support_demo(cls, store: DummySupportStore | None = None) -> "ToolRegistry":
        store = store or DummySupportStore()
        no_extra = {"additionalProperties": False}
        return cls(
            [
                ToolSpec(
                    "get_service_status",
                    "Read the dummy status for one known service.",
                    {
                        "type": "object",
                        "properties": {
                            "service": {
                                "type": "string",
                                "enum": ["payments", "authentication", "search"],
                            }
                        },
                        "required": ["service"],
                        **no_extra,
                    },
                    "read",
                    store.get_service_status,
                ),
                ToolSpec(
                    "search_knowledge",
                    "Search the small local support knowledge base.",
                    {
                        "type": "object",
                        "properties": {"query": {"type": "string", "minLength": 2}},
                        "required": ["query"],
                        **no_extra,
                    },
                    "read",
                    store.search_knowledge,
                ),
                ToolSpec(
                    "create_ticket",
                    "Create a dummy ticket. This is a write and requires human approval.",
                    {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "minLength": 5},
                            "severity": {
                                "type": "string",
                                "enum": ["low", "medium", "high", "critical"],
                            },
                        },
                        "required": ["title", "severity"],
                        **no_extra,
                    },
                    "write",
                    store.create_ticket,
                ),
                ToolSpec(
                    "get_ticket",
                    "Read a dummy ticket by ID.",
                    {
                        "type": "object",
                        "properties": {"ticket_id": {"type": "string", "minLength": 5}},
                        "required": ["ticket_id"],
                        **no_extra,
                    },
                    "read",
                    store.get_ticket,
                ),
                ToolSpec(
                    "close_ticket",
                    "Close a dummy ticket. This is destructive and requires human approval.",
                    {
                        "type": "object",
                        "properties": {"ticket_id": {"type": "string", "minLength": 5}},
                        "required": ["ticket_id"],
                        **no_extra,
                    },
                    "destructive",
                    store.close_ticket,
                ),
            ]
        )

    def specs(self) -> list[ToolSpec]:
        return list(self._specs.values())

    def subset(self, names: set[str]) -> "ToolRegistry":
        missing = names - self._specs.keys()
        if missing:
            raise KeyError(f"unknown tools: {sorted(missing)}")
        return ToolRegistry([self._specs[name] for name in sorted(names)])

    def get(self, name: str) -> ToolSpec | None:
        return self._specs.get(name)

    def as_api_tools(self) -> list[dict[str, Any]]:
        return [spec.as_api_tool() for spec in self._specs.values()]

    def execute(self, call: ToolCall, max_chars: int = 4_000) -> ToolResult:
        spec = self._specs.get(call.name)
        if not spec:
            return ToolResult(call.name, False, "Unknown tool", "unknown_tool")
        error = _validate_arguments(spec.parameters, call.arguments)
        if error:
            return ToolResult(call.name, False, error, "invalid_arguments")
        try:
            output = spec.handler(**call.arguments)
            content = json.dumps(output, ensure_ascii=False, default=str)
            if len(content) > max_chars:
                content = content[:max_chars] + "...[truncated]"
            return ToolResult(call.name, True, content)
        except Exception as exc:  # process boundary: expose safe class, not stack/details
            return ToolResult(call.name, False, type(exc).__name__, "tool_error")


def _validate_arguments(schema: dict[str, Any], arguments: dict[str, Any]) -> str | None:
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    missing = required - arguments.keys()
    if missing:
        return f"Missing required arguments: {sorted(missing)}"
    if schema.get("additionalProperties") is False:
        extra = arguments.keys() - properties.keys()
        if extra:
            return f"Unexpected arguments: {sorted(extra)}"
    expected_types = {"string": str, "integer": int, "number": (int, float), "boolean": bool}
    for name, value in arguments.items():
        rule = properties.get(name, {})
        expected = expected_types.get(rule.get("type"))
        if expected and not isinstance(value, expected):
            return f"Argument {name!r} has the wrong type"
        if "enum" in rule and value not in rule["enum"]:
            return f"Argument {name!r} is not an allowed value"
        if isinstance(value, str) and len(value) < rule.get("minLength", 0):
            return f"Argument {name!r} is too short"
    return None
