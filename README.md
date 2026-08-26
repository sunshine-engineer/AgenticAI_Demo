# Agentic AI Groq Demo

A small, safe support-operations application for learning agentic AI with Groq Cloud. The detailed walkthrough is in [`../Example.md`](../Example.md).

It demonstrates deterministic workflows, model-directed tool use, application policy, human approval, memory, supervisor/specialist handoffs, LangGraph interrupts/checkpoints, MCP tools/resources/prompts, tracing, validation, loop limits, and offline tests.

## Quick start (PowerShell)

Use Python 3.11 or newer. Create a Groq API key in the Groq Console; never paste it into a source file.

```powershell
cd D:\codex_autodoc\QA_Interview_Prep\03_TECHNICAL_ROUND\agentic_ai_groq_demo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[all,dev]"
$env:GROQ_API_KEY = "paste-your-key-in-this-terminal-only"
python -m agentic_demo model-check
python -m agentic_demo workflow "The payments API is down. Find guidance and open a high-severity ticket."
python -m agentic_demo agent "Check payments and create a high-severity ticket if degraded." --approve
python -m agentic_demo multi-agent "Investigate the payments outage and prepare a ticket."
python -m agentic_demo graph "Investigate the payments outage and prepare a ticket." --approve
python -m agentic_demo mcp
python -m agentic_demo memory
python -m unittest discover -s tests -v
```

Default model: `qwen/qwen3.6-27b`. As verified in Groq's model catalog on 2026-08-20, this is a **preview** model, so it is appropriate for this disposable learning demo but may be retired at short notice and should not be treated as a production-stability choice. Run `model-check` before the demo and override it with a currently available tool-capable model when needed:

```powershell
$env:GROQ_MODEL = "openai/gpt-oss-20b"
```

The base application and tests use only Python's standard library. LangGraph and MCP are optional extras. Groq calls send prompts and tool outputs to a hosted service, so this demo intentionally uses dummy data only.

The test command assumes the package was installed by the earlier `pip install -e ".[all,dev]"` command. Running test discovery from the repository root without that install will produce `ModuleNotFoundError: agentic_demo`; that is an import/setup failure, not a failing application test.

## What each command demonstrates

| Command | Main concept | Expected boundary |
|---|---|---|
| `model-check` | credentials, configured model, provider availability | performs a network call but no tool action |
| `workflow` | fixed control flow with model-assisted summary | writes denied unless exact approval is supplied |
| `agent` | bounded model-directed tool loop | registry, schema, policy, repeat detection, step limit |
| `multi-agent` | supervisor routing to narrow specialists | demonstrates handoff cost; not proof that multi-agent is superior |
| `graph` | LangGraph checkpoint, interrupt, and resume | in-memory checkpoint only; not durable production recovery |
| `mcp` | MCP tool/resource/prompt discovery and invocation | in-process dummy server; no external connector |
| `memory` | bounded conversation state and consented preference memory | not a production memory database |
| `unittest` | deterministic orchestration/policy regression checks | offline; does not evaluate live-model answer quality |

The write tools change only an in-memory dummy ticket store. They do not have filesystem, shell, arbitrary network, database, email, or real ticket-system access.

## Verification sequence

1. Run the unit tests before adding an API key; all tests should pass offline.
2. Run `model-check` to verify key, endpoint, and current model availability.
3. Run `workflow` without `--approve` and confirm the write is rejected.
4. Run `agent` on the same request and inspect tool calls and termination reason.
5. Use `--approve`, read the exact proposed dummy arguments, and approve or reject deliberately.
6. Compare traces and explain why policy remains outside the model.

Do not describe a successful model call as a production evaluation. A meaningful live-model evaluation needs a versioned scenario set, expected tool/policy outcomes, repetitions where behavior varies, latency/token measurements, and failure analysis.

## Troubleshooting

- `ModuleNotFoundError: agentic_demo`: activate the demo virtual environment and run the editable install from this directory.
- `401`: confirm the current terminal has the correct `GROQ_API_KEY`; never print or commit it.
- `404` or model-not-found: run `model-check`, inspect the current Groq model catalog/project permissions, and set `GROQ_MODEL` to an available tool-capable model.
- `429`: stop retrying aggressively; inspect the project rate-limit page and wait for the documented reset window.
- Optional import error: install `.[graph]`, `.[mcp]`, or `.[all,dev]` as indicated.
- Tool loop or step-limit result: inspect the trace and model/tool contract; raising the limit is not automatically the correct fix.

## Production gaps

This is a portfolio learning application, not a production service. Production work would still require authenticated identities and RBAC/ABAC, durable state and idempotency records, secret management, approved data handling, concurrency and rate controls, end-to-end deadlines, provider fallback policy, deployment/rollback, broader evaluation and red teaming, audit retention, and incident response.

References: [Groq supported models](https://console.groq.com/docs/models), [Groq tool-use support](https://console.groq.com/docs/tool-use/overview).
