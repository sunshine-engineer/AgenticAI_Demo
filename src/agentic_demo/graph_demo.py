"""LangGraph checkpoint and interrupt example with a resumable write gate."""

from __future__ import annotations

import json
from typing import Any, TypedDict

from agentic_demo.domain import ToolCall
from agentic_demo.tools import ToolRegistry


class SupportState(TypedDict, total=False):
    request: str
    evidence: list[str]
    ticket_arguments: dict[str, str]
    ticket_result: str
    outcome: str


def build_graph(tools: ToolRegistry):
    """Build lazily so the base package works without the optional extra."""
    try:
        from langgraph.checkpoint.memory import MemorySaver
        from langgraph.graph import END, START, StateGraph
        from langgraph.types import interrupt
    except ImportError as exc:
        raise RuntimeError('Install the graph extra: python -m pip install -e ".[graph]"') from exc

    def investigate(state: SupportState) -> dict[str, Any]:
        request = state["request"]
        service = next(
            (name for name in ("payments", "authentication", "search") if name in request.casefold()),
            "search",
        )
        status = tools.execute(ToolCall("get_service_status", {"service": service}))
        knowledge = tools.execute(
            ToolCall("search_knowledge", {"query": f"{service} incident severity"})
        )
        return {
            "evidence": [status.content, knowledge.content],
            "ticket_arguments": {
                "title": f"{service.title()} service investigation",
                "severity": "high" if "high" in request.casefold() else "medium",
            },
        }

    def approval_gate(state: SupportState) -> dict[str, Any]:
        decision = interrupt(
            {
                "question": "Approve creation of this dummy ticket?",
                "tool": "create_ticket",
                "arguments": state["ticket_arguments"],
            }
        )
        if decision is not True:
            return {"outcome": "human_rejected"}
        result = tools.execute(ToolCall("create_ticket", state["ticket_arguments"]))
        return {
            "ticket_result": result.content,
            "outcome": "ticket_created" if result.ok else "ticket_failed",
        }

    builder = StateGraph(SupportState)
    builder.add_node("investigate", investigate)
    builder.add_node("approval_gate", approval_gate)
    builder.add_edge(START, "investigate")
    builder.add_edge("investigate", "approval_gate")
    builder.add_edge("approval_gate", END)
    return builder.compile(checkpointer=MemorySaver())


def run_graph_demo(request: str, approved: bool) -> str:
    from langgraph.types import Command

    graph = build_graph(ToolRegistry.support_demo())
    config = {"configurable": {"thread_id": "interview-demo-1"}}
    paused = graph.invoke({"request": request}, config=config)
    resumed = graph.invoke(Command(resume=approved), config=config)
    return json.dumps({"paused": paused, "resumed": resumed}, indent=2, default=str)
