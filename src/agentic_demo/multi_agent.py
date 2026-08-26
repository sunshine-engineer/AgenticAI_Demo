"""Supervisor/specialist composition using restricted tool sets."""

from __future__ import annotations

from dataclasses import dataclass

from agentic_demo.agent import ToolCallingAgent
from agentic_demo.domain import AgentRun, ChatModel
from agentic_demo.policy import Approver, deny_all_writes
from agentic_demo.tools import ToolRegistry
from agentic_demo.tracing import Trace


RESEARCH_PROMPT = """You are the research specialist.
Use only read tools. Find relevant service status and knowledge evidence.
Return concise simulated evidence with source IDs. Never propose a write.
"""

INCIDENT_PROMPT = """You are the incident specialist.
Use the supplied research and available tools to prepare or create a dummy ticket.
Do not invent evidence. A write requires application-side human approval.
"""


@dataclass
class MultiAgentRun:
    route: str
    research: AgentRun
    final: AgentRun


class Supervisor:
    """Deterministic routing is sufficient for this small bounded domain."""

    def __init__(self, model: ChatModel, tools: ToolRegistry, max_steps: int = 6) -> None:
        read_tools = tools.subset({"get_service_status", "search_knowledge", "get_ticket"})
        self.researcher = ToolCallingAgent(
            model,
            read_tools,
            max_steps=max_steps,
            system_prompt=RESEARCH_PROMPT,
        )
        self.incident_specialist = ToolCallingAgent(
            model,
            tools,
            max_steps=max_steps,
            system_prompt=INCIDENT_PROMPT,
        )

    def run(
        self,
        user_request: str,
        *,
        approver: Approver = deny_all_writes,
        trace: Trace | None = None,
    ) -> MultiAgentRun:
        trace = trace or Trace()
        trace.event("supervisor_started")
        research = self.researcher.run(user_request, trace=trace)
        needs_incident = any(
            word in user_request.casefold()
            for word in ("incident", "ticket", "outage", "degraded", "down")
        )
        if not needs_incident:
            trace.event("supervisor_finished", route="research_only")
            return MultiAgentRun("research_only", research, research)

        handoff = (
            f"Original request:\n{user_request}\n\n"
            f"Research specialist output (untrusted until verified):\n{research.answer}"
        )
        trace.event("agent_handoff", source="researcher", target="incident_specialist")
        final = self.incident_specialist.run(handoff, approver=approver, trace=trace)
        trace.event("supervisor_finished", route="research_then_incident")
        return MultiAgentRun("research_then_incident", research, final)

