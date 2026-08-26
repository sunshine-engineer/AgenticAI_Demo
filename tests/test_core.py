import json
import unittest

from agentic_demo.agent import ToolCallingAgent
from agentic_demo.domain import ChatMessage, ModelResponse, ToolCall
from agentic_demo.config import Settings
from agentic_demo.groq_client import GroqChatModel
from agentic_demo.memory import ConversationMemory, PreferenceMemory
from agentic_demo.scripted_model import ScriptedModel
from agentic_demo.tools import ToolRegistry
from agentic_demo.workflow import DeterministicSupportWorkflow


class CoreTests(unittest.TestCase):
    def test_tool_schema_rejects_extra_arguments(self):
        result = ToolRegistry.support_demo().execute(
            ToolCall("get_service_status", {"service": "payments", "secret": "x"})
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.error_code, "invalid_arguments")

    def test_workflow_denies_write_by_default(self):
        result = DeterministicSupportWorkflow(ToolRegistry.support_demo()).run(
            "Open a high severity payments incident"
        )
        self.assertEqual(result.status, "ticket_rejected")
        self.assertIsNone(result.ticket)

    def test_agent_executes_read_then_finishes(self):
        model = ScriptedModel([
            ModelResponse(tool_calls=(ToolCall("get_service_status", {"service": "payments"}, "call-1"),)),
            ModelResponse(content="Payments is degraded in the simulated data."),
        ])
        run = ToolCallingAgent(model, ToolRegistry.support_demo()).run("Check payments")
        self.assertEqual(run.termination_reason, "completed")
        self.assertTrue(run.tool_results[0].ok)
        self.assertEqual(run.messages[-2].tool_call_id, "call-1")

    def test_agent_stops_repeated_tool_loop(self):
        repeated = ModelResponse(
            tool_calls=(ToolCall("get_service_status", {"service": "payments"}, "call-x"),)
        )
        run = ToolCallingAgent(
            ScriptedModel([repeated, repeated, repeated]),
            ToolRegistry.support_demo(),
            max_steps=5,
        ).run("Loop")
        self.assertEqual(run.termination_reason, "loop_detected")

    def test_memory_is_bounded_and_preferences_need_consent(self):
        memory = ConversationMemory(max_messages=2)
        for value in ("one", "two", "three"):
            memory.add(ChatMessage("user", value))
        self.assertEqual([message.content for message in memory.snapshot()], ["two", "three"])
        with self.assertRaises(PermissionError):
            PreferenceMemory().remember("language", "English", user_confirmed=False)

    def test_tool_messages_preserve_call_id(self):
        call = ToolCall("get_service_status", {"service": "payments"}, "call-7")
        assistant = ChatMessage("assistant", "", tool_calls=(call,)).to_api()
        tool = ChatMessage("tool", json.dumps({"status": "degraded"}), tool_call_id="call-7").to_api()
        self.assertEqual(assistant["tool_calls"][0]["id"], "call-7")
        arguments = json.loads(assistant["tool_calls"][0]["function"]["arguments"])
        self.assertEqual(arguments["service"], "payments")
        self.assertEqual(tool["tool_call_id"], "call-7")

    def test_groq_adapter_parses_json_tool_arguments(self):
        model = GroqChatModel(Settings(groq_api_key="test-only"))
        model._request = lambda method, path, payload=None: {  # type: ignore[method-assign]
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call-9",
                                "function": {
                                    "name": "get_service_status",
                                    "arguments": '{"service":"payments"}',
                                },
                            }
                        ],
                    }
                }
            ]
        }
        response = model.chat([ChatMessage("user", "Check payments")])
        self.assertEqual(response.tool_calls[0].call_id, "call-9")
        self.assertEqual(response.tool_calls[0].arguments, {"service": "payments"})


if __name__ == "__main__":
    unittest.main()
