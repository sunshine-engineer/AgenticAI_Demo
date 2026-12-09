
# Practical use case explained

Suppose an online store, during a sale multiple customer start reporting that they are unable to checkout the items even after submitting a payment. In this scenario the support team needs to check the service health and decide how to respond whether they need to open an incident ticket.


| What happens | What your demo shows | How it helps in real life |
|---|---|---|
| **Support receives reports of failed payments** | An operator asks, “Check payments and create a high-severity ticket if payments degraded.” | The operator can start an investigation from one request. |
| **The team checks whether the issue is widespread** | `get_service_status` returns `degraded` from the simulated store. | A real status tool could pull payment success rates, timeout rates, and the scope of affected traffic. That helps the team distinguish a service incident from individual declines. |
| **The team looks up what to check next** | `search_knowledge` can retrieve the payments runbook and severity guidance. | The operator gets the team’s documented checks, such as inspecting error rates and checking payment provider health. |
| **Someone decides whether to escalate** | The agent proposes a ticket. Python prompts a human to approve the title and severity before creating it. | The on-call team gets an incident record with a human-reviewed priority. A real ticket could include the affected traffic, when the errors began, and links to the relevant dashboards. |
| **The team reviews what happened** | A trace ID connects the tool calls, approval decision, and execution result. | An engineer can see which evidence was gathered and whether the proposed action actually ran. |


The practical value is in reducing the manual work between the first support report and a reviewed incident ticket. In a real integration, the agent could collect the first round of evidence across monitoring and runbook systems while the on-call engineer focuses on diagnosis.


## Practical demonstration

### Investigate the incident using agents

Customers are reporting checkout failures. Let's check whether payments are degraded and looking up the response procedure

```python
python -m agentic_demo agent "Use get_service_status to check payments, then use search_knowledge to find the payments runbook. Summarize the findings."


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

```

This output confirms that payments are degraded and we should generate an high-severity ticket as per the company policy.
The recomended actions for the operator are : 
1. Checking provider health charts in applications like zabbix.
2. Inspecting error rates how many percent of payments are failing.
3. Enabling safe fallback to another provider or service.
4. Following up with senior managers and owners.

It did not generate the ticket only checked the incident and guidance manual.


### Investigate the incident using agents with --approve argument

```python
$request = "Use get_service_status to check payments. If payments is degraded, use create_ticket to propose a high-severity ticket titled 'Payments checkout degradation'."

python -m agentic_demo agent $request --approve

#At Approve this exact action? [y/N]:, enter n >> to not create a ticket
#                                   :, enter y >> to create the ticket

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
```