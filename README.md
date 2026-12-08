# Agentic AI demostration with Groq

A Python portfolio project demonstrating bounded, inspectable agentic workflows with Groq Cloud. It models simulated support operations: agents inspect dummy service status and propose dummy incident tickets, while deterministic application policy controls what can run.

It demonstrates following concepts practical application: 
- deterministic workflows
- model-directed tool use
- application policy
- human approval
- memory
- supervisor/specialist handoffs
- LangGraph interrupts/checkpoints
- MCP tools/resources/prompts
- tracing
- validation
- loop limits
- offline tests.

**Note** :- This is a demostration for learning purpose only. It intentionally uses simulated data and in-memory state only.

## Architecture

```text
User request --> workflow or tool-calling agent --> typed tool registry --> policy gate --> dummy support store
                                              |                         |
                                              +--> Groq API (optional)  +--> human approval for writes
```

**Note**: Under the hood it doesn't have filesystem for storing data, shell scripts, database access, email access, arbitrary network, or real ticket-system logic.

## Quick start

**Requirement before you start**: Python 3.11 or newer version and Git installed on a windows device. A Groq API key is needed only for commands that make Groq API calls.

```powershell

## Change path to project directory
cd path/to/project

## Download this code at project path
git clone https://github.com/sunshine-engineer/AgenticAI_Demo.git

## Change directory again to move inside the application
cd AgenticAI_Demo

## print default version of python installed and check if requirement is satified
python --version

## If appropriate python version is not availiable
### List down all availiable versions
py -0p

### Install the 3.11 version of python
py install 3.11

## Create a virtual environment at the project root with new python version
py -3.11 -m venv .venv

## Activate the virtual environment
.\.venv\Scripts\Activate.ps1

## Confirm the python version inside the venv
python --version

## Install all the dependencies present in project toml file
python -m pip install -e ".[all,dev]"

## Run the unit test cases offline to ensure everything is ok
python -m unittest discover -s tests -v

## Set up a global variable for GROQ API Key 
$env:GROQ_API_KEY = "paste-your-key-in-this-terminal-only"

## Check the connection, provider name model name etc. by running following command
python -m agentic_demo model-check

### Output Example
'''
{
  "provider": "groq",
  "configured_model": "qwen/qwen3.8-27b",
  "model_available": true
}
'''
 
## Trigger an agentic workflow manually 
python -m agentic_demo workflow "The payments API is down. Find guidance and open a high-severity ticket."

### Output Example
'''
{"timestamp": 1796733828.693056, "trace_id": "6bc369f18f4a40e19f31f833adb198ee", "event": "workflow_started", "approach": "deterministic", "service": "payments"}
{"timestamp": 1796733829.2005825, "trace_id": "6bc369f18f4a40e19f31f833adb198ee", "event": "policy_decision", "tool": "create_ticket", "allowed": false, "reason": "human_rejected"}
{"timestamp": 1796733829.2005825, "trace_id": "6bc369f18f4a40e19f31f833adb198ee", "event": "workflow_finished", "status": "ticket_rejected"}
{
  "service": "payments",
  "severity": "high",
  "status": "ticket_rejected",
  "summary": "This simulated investigation confirms the payments API is in a degraded state, triggering a high-severity ticket based on the incident severity policy. The recommended actions include checking provider health, inspecting error rates, enabling the safe fallback, and paging the service owner. All evidence provided is simulated.",
  "evidence": [
    "{\"found\": true, \"service\": \"payments\", \"status\": \"degraded\"}",
    "[{\"id\": \"KB-002\", \"title\": \"Incident severity policy\", \"text\": \"Use high severity for major customer impact; critical requires confirmed widespread outage.\", \"score\": 2}, {\"id\": \"KB-001\", \"title\": \"Payments degradation runbook\", \"text\": \"Check provider health, inspect error rate, enable the safe fallback, and page the owner.\", \"score\": 1}]"
  ],
  "ticket": null
}
'''

## trigger the workflow manually again with approval
python -m agentic_demo agent "Check payments and create a high-severity ticket if degraded." --approve

### Output Example
'''
{"timestamp": 1796736564.591182, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "agent_started", "max_steps": 6}
{"timestamp": 1796736608.6409104, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "model_response", "step": 1, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796736608.6409104, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "policy_decision", "tool": "get_service_status", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796736608.6409104, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "tool_finished", "tool": "get_service_status", "ok": true, "error_code": null}
{"timestamp": 1796736652.9856517, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "model_response", "step": 2, "tool_call_count": 1, "content_chars": 0}

Human approval required
Tool: create_ticket
Risk: write
Arguments: {'severity': 'high', 'title': 'Payments service degraded'}
Reason: The proposed tool changes dummy application state.
Approve this exact action? [y/N]: y
{"timestamp": 1796736658.0437737, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "policy_decision", "tool": "create_ticket", "risk": "write", "allowed": true, "reason": "human_approved"}
{"timestamp": 1796736658.0437737, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "tool_finished", "tool": "create_ticket", "ok": true, "error_code": null}
{"timestamp": 1796736700.8994944, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "model_response", "step": 3, "tool_call_count": 0, "content_chars": 295}
{"timestamp": 1796736700.8994944, "trace_id": "1099d38de0874628ab4247771ef5cc97", "event": "agent_finished", "reason": "completed", "steps": 3}
{
  "answer": "The payments service is currently **degraded**. I have created a **high\u2011severity** ticket for this issue:\n\n- **Ticket ID:** DEMO-001  \n- **Title:** Payments service degraded  \n- **Severity:** High  \n- **Status:** Open  \n\n*Note: The ticket information is simulated evidence from the demo system.*",
  "steps": 3,
  "termination_reason": "completed",
  "tools": [
    {
      "name": "get_service_status",
      "ok": true,
      "error_code": null
    },
    {
      "name": "create_ticket",
      "ok": true,
      "error_code": null
    }
  ]
}
'''

## Trigger the workflow again with multiple agents to investigate the issue
python -m agentic_demo multi-agent "Investigate the payments outage and prepare a ticket."

### Output Example
'''
{"timestamp": 1796736782.8380349, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "supervisor_started"}
{"timestamp": 1796736782.8380349, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "agent_started", "max_steps": 6}
{"timestamp": 1796736825.5803218, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "model_response", "step": 1, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796736825.5803218, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "policy_decision", "tool": "get_service_status", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796736825.5803218, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "tool_finished", "tool": "get_service_status", "ok": true, "error_code": null}
{"timestamp": 1796736868.2264915, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "model_response", "step": 2, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796736868.2399356, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "policy_decision", "tool": "search_knowledge", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796736868.2399356, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "tool_finished", "tool": "search_knowledge", "ok": true, "error_code": null}
{"timestamp": 1796736911.300309, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "model_response", "step": 3, "tool_call_count": 0, "content_chars": 706}
{"timestamp": 1796736911.300309, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "agent_finished", "reason": "completed", "steps": 3}
{"timestamp": 1796736911.300309, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "agent_handoff", "source": "researcher", "target": "incident_specialist"}
{"timestamp": 1796736911.300309, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "agent_started", "max_steps": 6}
{"timestamp": 1796736954.362809, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "model_response", "step": 1, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796736954.362809, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "policy_decision", "tool": "create_ticket", "risk": "write", "allowed": false, "reason": "human_rejected"}
{"timestamp": 1796736997.5494807, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "model_response", "step": 2, "tool_call_count": 0, "content_chars": 439}
{"timestamp": 1796736997.5494807, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "agent_finished", "reason": "completed", "steps": 2}
{"timestamp": 1796736997.5494807, "trace_id": "88a06c285c9e417dae54366f818101ba", "event": "supervisor_finished", "route": "research_then_incident"}
{
  "route": "research_then_incident",
  "research": {
    "answer": "**Investigation Findings**\n\n| Item | Evidence |\n|------|----------|\n| **Payments service status** | Service is currently **degraded** (source: `get_service_status` response). |\n| **Runbook for payments degradation** | \u201cCheck provider health, inspect error rate, enable the safe fallback, and page the owner.\u201d (source: **KB-001**). |\n| **Severity determination guidance** | High severity is used for major customer impact; critical requires confirmed widespread outage. (source: **KB-002**). |\n\n**Summary**  \nThe payments service is experiencing a degraded state. Follow the steps in the Payments degradation runbook (KB\u2011001) and assess impact against the severity policy (KB\u2011002) to decide ticket priority.",
    "steps": 3,
    "termination_reason": "completed",
    "tools": [
      {
        "name": "get_service_status",
        "ok": true,
        "error_code": null
      },
      {
        "name": "search_knowledge",
        "ok": true,
        "error_code": null
      }
    ]
  },
  "final": {
    "answer": "I\u2019m ready to create a dummy ticket based on the investigation findings.\n\n**Proposed ticket details**\n\n- **Severity:** **high** (the payments service is degraded, which aligns with the \u201chigh\u201d severity level for major customer impact per KB\u2011002)\n- **Title:** *Payments service degraded \u2013 investigation & remediation*\n\nPlease confirm that you\u2019d like me to create this ticket, or let me know if you\u2019d like any changes to the severity or title.",
    "steps": 2,
    "termination_reason": "completed",
    "tools": [
      {
        "name": "create_ticket",
        "ok": false,
        "error_code": "policy_rejected"
      }
    ]
  }
}
'''


## Investigate the issue and create a ticket and provide approval manually when asked using langgraph
python -m agentic_demo graph "Investigate the payments outage and prepare a ticket." --approve

### Output Example
'''

Human approval required
Tool: create_ticket
Risk: write
Arguments: {'request': 'Investigate the payments outage and prepare a ticket.'}
Reason: Resume the paused LangGraph write node.
Approve this exact action? [y/N]: y
{
  "paused": {
    "request": "Investigate the payments outage and prepare a ticket.",
    "evidence": [
      "{\"found\": true, \"service\": \"payments\", \"status\": \"degraded\"}",
      "[{\"id\": \"KB-002\", \"title\": \"Incident severity policy\", \"text\": \"Use high severity for major customer impact; critical requires confirmed widespread outage.\", \"score\": 2}, {\"id\": \"KB-001\", \"title\": \"Payments degradation runbook\", \"text\": \"Check provider health, inspect error rate, enable the safe fallback, and page the owner.\", \"score\": 1}]"
    ],
    "ticket_arguments": {
      "title": "Payments service investigation",
      "severity": "medium"
    },
    "__interrupt__": [
      "Interrupt(value={'question': 'Approve creation of this dummy ticket?', 'tool': 'create_ticket', 'arguments': {'title': 'Payments service investigation', 'severity': 'medium'}}, id='5c9d47b62a921c212aad96c7ab92fba6', response_schema=None)"
    ]
  },
  "resumed": {
    "request": "Investigate the payments outage and prepare a ticket.",
    "evidence": [
      "{\"found\": true, \"service\": \"payments\", \"status\": \"degraded\"}",
      "[{\"id\": \"KB-002\", \"title\": \"Incident severity policy\", \"text\": \"Use high severity for major customer impact; critical requires confirmed widespread outage.\", \"score\": 2}, {\"id\": \"KB-001\", \"title\": \"Payments degradation runbook\", \"text\": \"Check provider health, inspect error rate, enable the safe fallback, and page the owner.\", \"score\": 1}]"
    ],
    "ticket_arguments": {
      "title": "Payments service investigation",
      "severity": "medium"
    },
    "ticket_result": "{\"ticket_id\": \"DEMO-001\", \"title\": \"Payments service investigation\", \"severity\": \"medium\", \"status\": \"open\"}",
    "outcome": "ticket_created"
  }
}
'''

## creating an MCP
python -m agentic_demo mcp

### Output Example
'''
{
  "tools": [
    "get_service_status"
  ],
  "resource_templates": [
    "runbook://{service}"
  ],
  "prompts": [
    "investigate_incident"
  ],
  "tool_result": {
    "found": true,
    "service": "payments",
    "status": "degraded",
    "simulated": true
  }
}
'''

## memory demo
python -m agentic_demo memory

### Output Example
'''
{
  "short_term": [
    "second",
    "third replaces first"
  ],
  "long_term": "concise"
}
'''

## Run Unit tests 
python -m unittest discover -s tests -v
### Output Example
'''
test_agent_executes_read_then_finishes (test_core.CoreTests.test_agent_executes_read_then_finishes) ... {"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "agent_started", "max_steps": 6}
{"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "model_response", "step": 1, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "policy_decision", "tool": "get_service_status", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "tool_finished", "tool": "get_service_status", "ok": true, "error_code": null}
{"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "model_response", "step": 2, "tool_call_count": 0, "content_chars": 43}
{"timestamp": 1796734835.7279599, "trace_id": "9d1f7f29066a47f78ea1764e7c45a38a", "event": "agent_finished", "reason": "completed", "steps": 2}
ok
test_agent_stops_repeated_tool_loop (test_core.CoreTests.test_agent_stops_repeated_tool_loop) ... {"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "agent_started", "max_steps": 5}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "model_response", "step": 1, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "policy_decision", "tool": "get_service_status", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "tool_finished", "tool": "get_service_status", "ok": true, "error_code": null}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "model_response", "step": 2, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "policy_decision", "tool": "get_service_status", "risk": "read", "allowed": true, "reason": "read_only_tool"}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "tool_finished", "tool": "get_service_status", "ok": true, "error_code": null}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "model_response", "step": 3, "tool_call_count": 1, "content_chars": 0}
{"timestamp": 1796734835.7279599, "trace_id": "5912912bb35441c08bdf764cecf079b1", "event": "agent_finished", "reason": "loop_detected", "steps": 3}
ok
test_groq_adapter_parses_json_tool_arguments (test_core.CoreTests.test_groq_adapter_parses_json_tool_arguments) ... ok
test_memory_is_bounded_and_preferences_need_consent (test_core.CoreTests.test_memory_is_bounded_and_preferences_need_consent) ... ok
test_tool_messages_preserve_call_id (test_core.CoreTests.test_tool_messages_preserve_call_id) ... ok
test_tool_schema_rejects_extra_arguments (test_core.CoreTests.test_tool_schema_rejects_extra_arguments) ... ok
test_workflow_denies_write_by_default (test_core.CoreTests.test_workflow_denies_write_by_default) ... {"timestamp": 1796734835.7279599, "trace_id": "37477a231a244132a0a7b40f21f75e64", "event": "workflow_started", "approach": "deterministic", "service": "payments"}
{"timestamp": 1796734835.7279599, "trace_id": "37477a231a244132a0a7b40f21f75e64", "event": "policy_decision", "tool": "create_ticket", "allowed": false, "reason": "human_rejected"}
{"timestamp": 1796734835.7279599, "trace_id": "37477a231a244132a0a7b40f21f75e64", "event": "workflow_finished", "status": "ticket_rejected"}
ok

----------------------------------------------------------------------
Ran 7 tests in 0.002s

OK
'''

## Cleanup the environment once done
### Deactivate the environment 
deactivate

### Cleanup the virtual environment in project root
if (Test-Path .venv) { Remove-Item .venv -Recurse -Force }

## Cleaning up demo folder 
cd ..
if (Test-Path AgenticAI_Demo) { Remove-Item AgenticAI_Demo -Recurse -Force }

```


**Note** :- The default requested model is `qwen/qwen3.8-27b`. Model access and availability vary by Groq account and can change; run `model-check` before a live demo. If it is unavailable, set `GROQ_MODEL` to a currently supported model that meets your tool-use requirements:

```powershell
$env:GROQ_MODEL = "your-available-model-id"
```

## What each command demonstrates

| Command | Main concept | Expected boundary |
|---|---|---|
| `model-check` | Performs network, credentials, configured model, provider availability checks| performs a network call but no tool action |
| `workflow` | fixed control flow with model-assisted summary | writes denied unless exact approval is supplied |
| `agent` | bounded model-directed tool loop | registry, schema, policy, repeat detection, step limit |
| `multi-agent` | supervisor routing to narrow specialists | demonstrates handoff cost; not proof that multi-agent is superior |
| `graph` | LangGraph checkpoint, interrupt, and resume | in-memory checkpoint only; not durable production recovery |
| `mcp` | MCP tool/resource/prompt discovery and invocation | in-process dummy server; no external connector |
| `memory` | bounded conversation state and consented preference memory | not a production memory database |
| `unittest` | deterministic orchestration/policy regression checks | offline; does not evaluate live-model answer quality |

## Verification sequence

1. Run the unit tests before adding an API key; all tests should pass offline.
2. Run `model-check` to verify key, endpoint, and current model availability.
3. Run `workflow` without `--approve` and confirm the write is rejected.
4. Run `agent` on the same request and inspect tool calls and termination reason.
5. Use `--approve`, read the exact proposed dummy arguments, and approve or reject deliberately.
6. Compare traces and explain why policy remains outside the model.


## Troubleshooting

- `ModuleNotFoundError: agentic_demo`: activate the demo virtual environment and run the editable install from this directory.
- `401`: confirm the current terminal has the correct `GROQ_API_KEY`; never print or commit it.
- `404` or model-not-found: run `model-check`, inspect the current Groq model catalog/project permissions, and set `GROQ_MODEL` to an available tool-capable model.
- `429`: stop retrying aggressively; inspect the project rate-limit page and wait for the documented reset window.
- Optional import error: install `.[graph]`, `.[mcp]`, or `.[all]` as indicated.
- Tool loop or step-limit result: inspect the trace and model/tool contract; raising the limit is not automatically the correct fix.

## Production gaps

This is a demonstration only. Production work would still require authenticated identities and RBAC/ABAC, durable state and idempotency records, secret management, approved data handling, concurrency and rate controls, end-to-end deadlines, provider fallback policy, deployment/rollback, broader evaluation and red teaming, audit retention, and incident response.

**References**: [Groq supported models](https://console.groq.com/docs/models), [Groq tool-use support](https://console.groq.com/docs/tool-use/overview).
