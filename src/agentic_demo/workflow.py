"""A deterministic alternative to an agent for a known support process."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from agentic_demo.domain import ChatModel, ToolCall, ToolResult
from agentic_demo.policy import Approver, ToolPolicy, deny_all_writes
from agentic_demo.tools import ToolRegistry
from agentic_demo.tracing import Trace


@dataclass
class WorkflowResult:
    request: str
    service: str
    severity: str
    evidence: list[ToolResult] = field(default_factory=list)
    ticket: ToolResult | None = None
    summary: str = ""
    status: str = "completed_without_action"


class DeterministicSupportWorkflow:
    """Fixed steps are preferable when the business process is known."""

    def __init__(
        self,
        tools: ToolRegistry,
        model: ChatModel | None = None,
        policy: ToolPolicy | None = None,
    ) -> None:
        self.tools = tools
        self.model = model
        self.policy = policy or ToolPolicy()

    def run(
        self,
        request: str,
        approver: Approver = deny_all_writes,
        trace: Trace | None = None,
    ) -> WorkflowResult:
        trace = trace or Trace()
        service = _identify_service(request)
        severity = _identify_severity(request)
        result = WorkflowResult(request=request, service=service, severity=severity)
        trace.event("workflow_started", approach="deterministic", service=service)

        status_call = ToolCall("get_service_status", {"service": service})
        knowledge_call = ToolCall("search_knowledge", {"query": f"{service} incident severity"})
        result.evidence.extend([self.tools.execute(status_call), self.tools.execute(knowledge_call)])

        summary_prompt = (
            "Summarize this dummy support investigation in no more than three sentences. "
            "State that evidence is simulated.\n"
            f"Request: {request}\nEvidence: {[item.content for item in result.evidence]}"
        )
        result.summary = (
            self.model.complete(summary_prompt)
            if self.model
            else f"Simulated {service} investigation completed with severity {severity}."
        )

        wants_ticket = any(word in request.casefold() for word in ("ticket", "incident", "open"))
        if wants_ticket:
            call = ToolCall(
                "create_ticket",
                {"title": f"{service.title()} service investigation", "severity": severity},
            )
            spec = self.tools.get(call.name)
            assert spec is not None
            decision = self.policy.decide(spec, call, approver)
            trace.event(
                "policy_decision",
                tool=call.name,
                allowed=decision.allowed,
                reason=decision.reason,
            )
            if decision.allowed:
                result.ticket = self.tools.execute(call)
                result.status = "ticket_created" if result.ticket.ok else "ticket_failed"
            else:
                result.status = "ticket_rejected"

        trace.event("workflow_finished", status=result.status)
        return result

    @staticmethod
    def render(result: WorkflowResult) -> str:
        return json.dumps(
            {
                "service": result.service,
                "severity": result.severity,
                "status": result.status,
                "summary": result.summary,
                "evidence": [item.content for item in result.evidence],
                "ticket": result.ticket.content if result.ticket else None,
            },
            indent=2,
            ensure_ascii=False,
        )


def _identify_service(request: str) -> str:
    lowered = request.casefold()
    for service in ("payments", "authentication", "search"):
        if service in lowered:
            return service
    return "search"


def _identify_severity(request: str) -> str:
    lowered = request.casefold()
    for severity in ("critical", "high", "medium", "low"):
        if severity in lowered:
            return severity
    return "medium"
