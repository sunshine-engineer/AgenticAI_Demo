"""A bounded Groq tool-calling loop with deterministic enforcement."""

from __future__ import annotations

import json
from collections import Counter

from agentic_demo.domain import AgentRun, ChatMessage, ChatModel, ToolCall
from agentic_demo.policy import Approver, ToolPolicy, deny_all_writes
from agentic_demo.tools import ToolRegistry
from agentic_demo.tracing import Trace


DEFAULT_SYSTEM_PROMPT = """You are a local support-demo agent.
Use tools when they provide evidence. Never invent tool results or ticket IDs.
Read-only tools may run automatically. Writes can be rejected by application policy.
If a tool is rejected, explain that human approval was not granted.
Finish with a concise answer that distinguishes simulated evidence from real evidence.
"""


class ToolCallingAgent:
    def __init__(
        self,
        model: ChatModel,
        tools: ToolRegistry,
        *,
        policy: ToolPolicy | None = None,
        max_steps: int = 6,
        max_tool_result_chars: int = 4_000,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        self.model = model
        self.tools = tools
        self.policy = policy or ToolPolicy()
        self.max_steps = max_steps
        self.max_tool_result_chars = max_tool_result_chars
        self.system_prompt = system_prompt

    def run(
        self,
        user_request: str,
        *,
        approver: Approver = deny_all_writes,
        trace: Trace | None = None,
    ) -> AgentRun:
        trace = trace or Trace()
        run = AgentRun(
            messages=[
                ChatMessage("system", self.system_prompt),
                ChatMessage("user", user_request),
            ],
            termination_reason="running",
        )
        signatures: Counter[str] = Counter()
        trace.event("agent_started", max_steps=self.max_steps)

        for step in range(1, self.max_steps + 1):
            run.steps = step
            response = self.model.chat(run.messages, self.tools.as_api_tools())
            run.messages.append(
                ChatMessage("assistant", response.content, tool_calls=response.tool_calls)
            )
            trace.event(
                "model_response",
                step=step,
                tool_call_count=len(response.tool_calls),
                content_chars=len(response.content),
            )

            if not response.tool_calls:
                run.answer = response.content or "The model returned no answer."
                run.termination_reason = "completed"
                trace.event("agent_finished", reason=run.termination_reason, steps=step)
                return run

            for call in response.tool_calls:
                signature = f"{call.name}:{json.dumps(call.arguments, sort_keys=True, default=str)}"
                signatures[signature] += 1
                if signatures[signature] > 2:
                    run.answer = "Stopped because the same tool call repeated without progress."
                    run.termination_reason = "loop_detected"
                    trace.event("agent_finished", reason=run.termination_reason, steps=step)
                    return run

                result = self._authorize_and_execute(call, approver, trace)
                run.tool_results.append(result)
                run.messages.append(
                    ChatMessage(
                        "tool",
                        result.content,
                        tool_name=call.name,
                        tool_call_id=call.call_id,
                    )
                )

        run.answer = "Stopped after reaching the configured step limit."
        run.termination_reason = "step_limit"
        trace.event("agent_finished", reason=run.termination_reason, steps=run.steps)
        return run

    def _authorize_and_execute(
        self,
        call: ToolCall,
        approver: Approver,
        trace: Trace,
    ):
        spec = self.tools.get(call.name)
        if spec is None:
            result = self.tools.execute(call, self.max_tool_result_chars)
            trace.event("tool_rejected", tool=call.name, reason="unknown_tool")
            return result

        decision = self.policy.decide(spec, call, approver)
        trace.event(
            "policy_decision",
            tool=call.name,
            risk=spec.risk,
            allowed=decision.allowed,
            reason=decision.reason,
        )
        if not decision.allowed:
            from agentic_demo.domain import ToolResult

            return ToolResult(
                call.name,
                False,
                "Tool call rejected by application policy or human reviewer.",
                "policy_rejected",
            )
        result = self.tools.execute(call, self.max_tool_result_chars)
        trace.event("tool_finished", tool=call.name, ok=result.ok, error_code=result.error_code)
        return result
