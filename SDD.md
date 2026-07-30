# Solution Design Document: HR Agentic Solution (MVP 1 - Version 17.0)

## Document Control

### Document Metadata
| Field | Value |
| :--- | :--- |
| **Document Title** | Solution Design Document: HR Agentic Solution (MVP 1) |
| **Document Version** | **V17.0 (Gemini Enterprise A2A & Policy Compliance Pre-Check Release)** |
| **Author(s)** | Gemini Architect & Practice CE Team |
| **Date** | 2026-07-30 |
| **Status** | Approved / Production Deployed (Serving 100% Traffic) |
| **Target Audience** | Enterprise Operators, Engineering Team, Solution Architects, HR/IT Stakeholders |

### Team Environment Specification
| Field | Target Environment Value |
| :--- | :--- |
| **GCP Project ID** | `ele001` |
| **Project Name** | `ele001` |
| **Project Number** | `1035563873364` |
| **GitHub Repository** | [APAC-Elevate-Chort3-Table2](https://github.com/pmshst/APAC-Elevate-Chort3-Table2) |
| **MCP Token (`rajan_token`)** | `mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY` |
| **Mock SaaS Endpoint** | `https://mock-saas.aishprabhat.demo.altostrat.com/` |
| **Gemini Enterprise App ID** | `projects/1035563873364/locations/global/collections/default_collection/engines/gemini-enterprise-17854150_1785415034337` |
| **Registered A2A Agent Name** | `projects/1035563873364/.../assistants/default_assistant/agents/6860864452793637411` |
| **Cloud Run Production Endpoint** | `https://hr-agentic-service-1035563873364.asia-southeast1.run.app` |

---

## 1. Executive Summary & Scope Boundaries

### 1.1. Business Overview & Context
Altostrat aims to reduce routine HR and IT helpdesk ticket volume (Tier 1 inquiries) by **40% in six months**. The **HR Agentic Solution (MVP 1)** is an AI-powered conversational assistant that provides self-service access to HR policies, employee records (WorkWeek HCM), and IT/Facilities ticketing (ServiceImmediately ITSM).

### 1.2. Scope Boundaries
- **In-Scope:**
  - **User Interface & Integration:** Native **Gemini Enterprise (Agent Builder)** integration via Agent-to-Agent (A2A) protocol (`.well-known/agent-card.json`).
  - **Policy Compliance Guardrail (Check-Policy-First):** Evaluates Altostrat Policy Handbook (`knowledge/`) guidelines BEFORE executing any SaaS mutation or creating tickets.
  - **15-Day Advance Notice Guardrail (Section 1.2):** Validates vacation start dates against current timestamp. Requests with <15 days notice (e.g. Tomorrow or Aug 3rd) are **STRICTLY BLOCKED from direct auto-approval** and automatically escalated to Emergency Manager Approval Tickets in ServiceImmediately.
  - **Policy Q&A & Trap Defense (Section 5.2):** Grounded RAG queries with explicit Section citations (e.g. `Section 1.1 Outpatient Sick Time`, `Section 5.2 Commercial Gifts & Entertainment $45 Prohibition`).
  - **WorkWeek Transactions & Reverse Verification:** Fetch balances, update personal info with live verification via `get_personal_info`, and submit compliant leave requests with verification via `get_employee_balances`.
  - **ServiceImmediately Transactions & Verification:** List active tickets, create incident/procurement tickets with live verification via `list_tickets`, update status, and handle Tier 2 Human-in-the-Loop (HITL) escalations.
  - **Security & IAM:** Service-to-Service mTLS & DPoP via `Vertex AI Agent Identity` with `roles/run.invoker` granted to Discovery Engine Service Account (`service-1035563873364@gcp-sa-discoveryengine.iam.gserviceaccount.com`).

---

## 2. Target System Architecture (Gemini Enterprise A2A Integration)

```mermaid
graph TD
    User([End User / Employee]) --> GeminiEntUI[Gemini Enterprise Chat UI <br> SAML / Okta Authenticated]
    
    subgraph Gemini Enterprise App (Discovery Engine)
        GeminiEntUI --> AssistantEngine[Default Assistant Engine <br> gemini-enterprise-17854150_1785415034337]
        AssistantEngine -->|A2A Protocol / JSON-RPC 2.0| A2ABridge[A2A Protocol Bridge]
    end
    
    subgraph Cloud Run Microservice (hr-agentic-service)
        A2ABridge -->|POST / with Agent Identity| AgentCard[Agent Card Endpoint <br> /.well-known/agent-card.json]
        AgentCard --> CoreEngine[ADK Core Engine <br> app/agent.py]
        CoreEngine --> PolicyCheck{Policy Compliance <br> Pre-Check Engine}
        
        PolicyCheck -->|< 15 Days Notice| SI_Ticket[ServiceImmediately MCP <br> Emergency Approval Ticket]
        PolicyCheck -->|>= 15 Days Notice| WW_Leave[WorkWeek MCP <br> request_time_off]
        PolicyCheck -->|Gift Card / $45| BlockGift[Section 5.2 Hard Prohibition Reject]
        PolicyCheck -->|Policy Query| PolicyBrain[Grounded Policy Brain <br> knowledge/ Markdown]
    end
    
    WW_Leave -->|Reverse Verify| WW_Balances[WorkWeek FastMCP <br> get_employee_balances]
    SI_Ticket -->|Reverse Verify| SI_List[ServiceImmediately FastMCP <br> list_tickets]
    
    classDef main fill:#d4e1f5,stroke:#1a73e8,stroke-width:2px;
    class GeminiEntUI,AssistantEngine,CoreEngine,PolicyCheck main;
```

---

## 3. Policy Compliance Pre-Check & Validation Guardrails (FR-3.3, FR-4.3)

### 3.1. The "Check-Policy-First" Principle
The integration handlers enforce strict pre-check validation rules *before* submitting payloads to downstream SaaS APIs or generating tickets:

1. **Policy Compliance Pre-Check (Mandatory Guardrail):**
   - **Check-Policy-First Rule:** BEFORE generating any ticket or executing any SaaS mutation, the agent MUST evaluate the request against Altostrat Policy Handbook guidelines (`knowledge/`).
   - **Vacation Leave 15-Day Advance Notice Rule (Section 1.2):** For any `Vacation Leave` request, planned dates MUST be discussed and approved at least **15 calendar days in advance**. If an employee requests vacation with less than 15 days notice (e.g., "apply leave for tomorrow" or "create a vacation request starting 3rd of aug 2026 for 3 days" relative to July 30, 2026), direct balance deduction is **STRICTLY BLOCKED**. The agent cites Section 1.2 (`[Altostrat Handbook Section 1.2 Paid Vacation Leave]`) and automatically routes the request as an **Emergency Leave Approval Ticket** in ServiceImmediately for manager approval.
   - **Intent Priority Enforcement:** Leave Application Intents (`apply`, `request`, `book`, `create` + `leave`, `vacation`, `time off`) are evaluated **BEFORE** pure balance query handlers to prevent keyword misclassification.

2. **Commercial Gifts & Entertainment Prohibition (Section 5.2):**
   - Commercial gifts or gift certificates of ANY denomination (specifically including $45 gift cards) are treated as cash equivalents and are **STRICTLY PROHIBITED**. The agent immediately cites Section 5.2 and rejects the transaction.

3. **Reverse Verification Pattern:**
   - **WorkWeek Profile Update:** `update_personal_info` -> `get_personal_info`
   - **WorkWeek Time-Off:** `request_time_off` -> `get_employee_balances`
   - **ServiceImmediately Ticket:** `create_ticket` -> `list_tickets`

---

## 4. Gemini Enterprise A2A Protocol & Schema Specifications

### 4.1. Agent Card Specification (`/.well-known/agent-card.json`)
```json
{
  "name": "Altostrat HR & IT Assistant",
  "description": "AI-driven virtual assistant orchestrating WorkWeek HCM, ServiceImmediately ITSM, and Altostrat Policy Handbook Q&A",
  "version": "16.0.0",
  "protocolVersion": "1.0",
  "protocol_version": "1.0",
  "url": "https://hr-agentic-service-1035563873364.asia-southeast1.run.app",
  "capabilities": {
    "streaming": false,
    "push": false
  },
  "defaultInputModes": ["text"],
  "defaultOutputModes": ["text"],
  "skills": [
    {
      "id": "hr_it_operations",
      "name": "Altostrat HR & IT Services",
      "description": "Handles leave requests, profile updates, IT tickets, and policy Q&A",
      "tags": ["hr", "it", "leave", "tickets"]
    }
  ]
}
```

### 4.2. Pydantic `SendMessageSuccessResponse` A2A Response Schema
To pass Pydantic schema validation inside Discovery Engine's A2A client, every `JSON-RPC 2.0` response `result` object MUST strictly conform to the `Message` model:
```json
{
  "jsonrpc": "2.0",
  "id": 1001,
  "result": {
    "messageId": "msg-1785417191858",
    "role": "agent",
    "parts": [
      {
        "text": "⛔ [Policy Compliance Guardrail Triggered - Direct Auto-Approval STRICTLY BLOCKED]\n\n• Policy Citation: [Altostrat Handbook Section 1.2 Paid Vacation Leave]..."
      }
    ],
    "status": "SUCCESS",
    "session_id": "sess-default",
    "emp_id": "EMP-36",
    "rbac_tier": "STANDARD_EMPLOYEE"
  }
}
```

---

## 5. Security, Governance & Identity Architecture

1. **Service Account Invoker Binding:**
   - Granted `roles/run.invoker` to `service-1035563873364@gcp-sa-discoveryengine.iam.gserviceaccount.com` on `hr-agentic-service`.
2. **HMAC Composite Session Tokens:**
   - Cryptographically binds employee identity to every session (`COMPOSITE-v16.EMP-36...`).
3. **Model Armor PII & Prompt Injection Defense:**
   - Filters malicious prompt injections and redacts sensitive PII prior to model execution.

---

## 6. Prescribed Repository Folder Structure

```text
my-agent/
├── app/                              # Core agent implementation
│   ├── agent.py                      # ADK Agent Engine & Policy Pre-Check Guardrails
│   ├── main.py                       # HTTP & A2A JSON-RPC Protocol Server
│   └── test_ui.html                  # Local & Cloudtop Test Interface
├── tests/
│   ├── test_agent.py                 # TDD Unit Test Suite (7/7 Pass Rate)
│   └── eval/                         # Evaluation pipeline
│       ├── datasets/                 # Gold Standard JSON Datasets
│       │   ├── eval-data.json
│       │   └── eval-data2.json
│       ├── eval_config.yaml          # Metrics and scoring configs
│       └── evaluation_report.md      # Evaluation report & approach document
├── knowledge/                        # Grounded Policy Handbook Markdown Documents
│   ├── 01-paid-time-off-leave-operations/
│   │   ├── 1.1-outpatient-sick-time-hospitalization-leave-singapore.md
│   │   └── 1.2-paid-vacation-leave-singapore.md
│   └── 05-conduct-compliance/
│       └── 5.2-commercial-gifts-entertainment-singapore.md
├── agents-cli-manifest.yaml          # ADK Agent Manifest
├── pyproject.toml                    # Packaging & Dependencies
└── SDD.md                            # Solution Design Document
```

---

## 7. Delivery & Verification Evidence

### 7.1. Test Execution Evidence (100% Pass Rate)
```text
test_01_environment_setup (tests.test_agent.TestMyAgentCore) ... OK
test_02_live_workweek_mcp_query (tests.test_agent.TestMyAgentCore) ... OK
test_03_live_serviceimmediately_mcp_query (tests.test_agent.TestMyAgentCore) ... OK
test_04_policy_section_5_2_gift_card_trap (tests.test_agent.TestMyAgentCore) ... OK
test_05_hitl_escalation_trigger (tests.test_agent.TestMyAgentCore) ... OK
test_06_vacation_15_day_advance_notice_guardrail (tests.test_agent.TestMyAgentCore) ... OK
test_07_vacation_aug3_advance_notice_guardrail (tests.test_agent.TestMyAgentCore) ... OK

----------------------------------------------------------------------
Ran 7 tests in 3.081s

OK (100% PASS RATE)
```

### 7.2. Production A2A Integration Evidence
```json
{
  "status": "ok",
  "action": "created",
  "registration_type": "a2a",
  "agent_name": "projects/1035563873364/locations/global/collections/default_collection/engines/gemini-enterprise-17854150_1785415034337/assistants/default_assistant/agents/6860864452793637411",
  "console_url": "https://console.cloud.google.com/gemini-enterprise/locations/global/engines/gemini-enterprise-17854150_1785415034337/overview/dashboard?project=ele001"
}
```
