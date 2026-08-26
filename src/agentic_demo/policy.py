"""Deterministic authorization and human-approval policy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from agentic_demo.domain import ToolCall
from agentic_demo.tools import ToolSpec


@dataclass(frozen=True)
class ApprovalRequest:
    tool_name: str
    risk: str
    arguments: dict[str, object]
    explanation: str


Approver = Callable[[ApprovalRequest], bool]


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    human_reviewed: bool = False


class ToolPolicy:
    """Read tools are automatic; writes and destructive actions need approval."""

    def decide(self, spec: ToolSpec, call: ToolCall, approver: Approver) -> PolicyDecision:
        if spec.risk == "read":
            return PolicyDecision(True, "read_only_tool")
        request = ApprovalRequest(
            tool_name=call.name,
            risk=spec.risk,
            arguments=dict(call.arguments),
            explanation="The proposed tool changes dummy application state.",
        )
        approved = approver(request)
        return PolicyDecision(
            allowed=approved,
            reason="human_approved" if approved else "human_rejected",
            human_reviewed=True,
        )


def deny_all_writes(_: ApprovalRequest) -> bool:
    return False


def terminal_approver(request: ApprovalRequest) -> bool:
    print("\nHuman approval required")
    print(f"Tool: {request.tool_name}")
    print(f"Risk: {request.risk}")
    print(f"Arguments: {request.arguments}")
    print(f"Reason: {request.explanation}")
    answer = input("Approve this exact action? [y/N]: ").strip().casefold()
    return answer in {"y", "yes"}

