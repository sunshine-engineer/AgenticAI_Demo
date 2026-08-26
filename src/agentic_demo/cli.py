"""Command-line entry point for the interview demo."""

from __future__ import annotations

import argparse
import json
import sys

from agentic_demo.agent import ToolCallingAgent
from agentic_demo.config import Settings
from agentic_demo.groq_client import GroqChatModel, GroqError
from agentic_demo.memory import ConversationMemory, PreferenceMemory
from agentic_demo.multi_agent import Supervisor
from agentic_demo.policy import ApprovalRequest, deny_all_writes, terminal_approver
from agentic_demo.tools import ToolRegistry
from agentic_demo.workflow import DeterministicSupportWorkflow


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Agentic AI patterns on Groq Cloud")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("model-check", help="Validate the API key and configured model")
    for name in ("workflow", "agent", "multi-agent", "graph"):
        command = sub.add_parser(name)
        command.add_argument("request")
        command.add_argument("--approve", action="store_true", help="Prompt for exact write approval")
    sub.add_parser("mcp", help="Run an in-memory MCP client/server demonstration")
    sub.add_parser("memory", help="Show bounded and governed memory")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = Settings.from_env()
    model = GroqChatModel(settings)
    tools = ToolRegistry.support_demo()
    approver = terminal_approver if getattr(args, "approve", False) else deny_all_writes

    try:
        if args.command == "model-check":
            print(json.dumps(model.check(), indent=2))
        elif args.command == "workflow":
            workflow = DeterministicSupportWorkflow(tools, model)
            print(workflow.render(workflow.run(args.request, approver=approver)))
        elif args.command == "agent":
            run = ToolCallingAgent(
                model,
                tools,
                max_steps=settings.max_agent_steps,
                max_tool_result_chars=settings.max_tool_result_chars,
            ).run(args.request, approver=approver)
            print(json.dumps(_run_view(run), indent=2))
        elif args.command == "multi-agent":
            run = Supervisor(model, tools, settings.max_agent_steps).run(
                args.request, approver=approver
            )
            print(json.dumps({"route": run.route, "research": _run_view(run.research), "final": _run_view(run.final)}, indent=2))
        elif args.command == "graph":
            from agentic_demo.graph_demo import run_graph_demo

            approved = (
                terminal_approver(
                    ApprovalRequest(
                        tool_name="create_ticket",
                        risk="write",
                        arguments={"request": args.request},
                        explanation="Resume the paused LangGraph write node.",
                    )
                )
                if args.approve
                else False
            )
            print(run_graph_demo(args.request, approved))
        elif args.command == "mcp":
            from agentic_demo.mcp_demo import run_mcp_demo

            print(run_mcp_demo())
        elif args.command == "memory":
            short = ConversationMemory(max_messages=2)
            from agentic_demo.domain import ChatMessage

            short.add(ChatMessage("user", "first"))
            short.add(ChatMessage("assistant", "second"))
            short.add(ChatMessage("user", "third replaces first"))
            long = PreferenceMemory()
            long.remember("response_style", "concise", user_confirmed=True)
            print(json.dumps({"short_term": [m.content for m in short.snapshot()], "long_term": long.recall("response_style")}, indent=2))
        return 0
    except (GroqError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _run_view(run) -> dict[str, object]:
    return {
        "answer": run.answer,
        "steps": run.steps,
        "termination_reason": run.termination_reason,
        "tools": [
            {"name": item.tool_name, "ok": item.ok, "error_code": item.error_code}
            for item in run.tool_results
        ],
    }
